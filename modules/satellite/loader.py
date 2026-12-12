"""Region-independent satellite CSV validator and district-name mapper."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import pandas as pd

from modules.satellite.regions import (
    REGIONS_CONFIG_PATH,
    RegionConfig,
    get_region_config,
)
from shared.config import DATA_DIR

RAW_SATELLITE_DIR: Path = DATA_DIR / "raw" / "satellite"

REQUIRED_NDVI_COLUMNS: tuple[str, ...] = (
    "region_id",
    "district",
    "season",
    "date",
    "ndvi_mean",
    "valid_pixel_fraction",
)
REQUIRED_WEATHER_COLUMNS: tuple[str, ...] = (
    "region_id",
    "district",
    "season",
    "year",
    "month",
    "rain_mm",
    "tmean_c",
    "tmax_c",
)


class SatelliteDataNotFoundError(FileNotFoundError):
    """Raised when exported Earth Engine satellite CSVs are missing."""


class SatelliteSchemaError(ValueError):
    """Raised when satellite CSV columns or value ranges fail validation."""


def _normalize_district_key(name: str) -> str:
    """Normalize whitespace, casing, and punctuation for exact non-fuzzy matching."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", str(name).strip().lower())
    return " ".join(cleaned.split())


def _is_duplicate_export_file(path: Path) -> bool:
    """Return True for re-export duplicate filenames like 'foo(1).csv' or 'foo (1).csv'."""
    return bool(re.search(r"\(\d+\)$", path.stem.strip()))


def _discover_csv_files(region_id: str, satellite_root: Path, prefix: str) -> list[Path]:
    """Find merged <prefix>.csv or per-season <prefix>_*.csv files, excluding '(1)' duplicates."""
    candidates_dirs = [satellite_root / region_id, satellite_root]
    found: list[Path] = []
    for d in candidates_dirs:
        if not d.is_dir():
            continue
        exact_single = d / f"{prefix}.csv"
        batch_files = sorted(
            p
            for p in d.glob(f"{prefix}*.csv")
            if p.is_file() and p.stat().st_size > 0 and not _is_duplicate_export_file(p)
        )
        if (
            exact_single.is_file()
            and exact_single.stat().st_size > 0
            and exact_single not in batch_files
        ):
            batch_files.insert(0, exact_single)
        if batch_files:
            found = batch_files
            break
    return found


def compare_duplicate_export_files(
    region_id: str,
    satellite_root: Path = RAW_SATELLITE_DIR,
    prefix: str = "ndvi_timeseries",
) -> dict[str, Any]:
    """Compare duplicate '(1)' export CSVs against originals on (district, date) keys."""
    target_dir = satellite_root / region_id
    if not target_dir.is_dir():
        target_dir = satellite_root
    if not target_dir.is_dir():
        return {"pair_count": 0, "pairs": []}

    dup_files = sorted(
        p for p in target_dir.glob(f"{prefix}*.csv") if p.is_file() and _is_duplicate_export_file(p)
    )
    pairs: list[dict[str, Any]] = []
    overall_max_ndvi_diff = 0.0
    overall_max_frac_diff = 0.0
    total_missing_in_orig = 0
    total_missing_in_dup = 0
    unpaired_duplicates: list[str] = []

    for dup_path in dup_files:
        orig_stem = re.sub(r"\s*\(\d+\)$", "", dup_path.stem.strip())
        orig_path = dup_path.with_name(f"{orig_stem}{dup_path.suffix}")
        if not orig_path.is_file():
            unpaired_duplicates.append(dup_path.name)
            continue

        df_o = pd.read_csv(orig_path, encoding="utf-8-sig")
        df_d = pd.read_csv(dup_path, encoding="utf-8-sig")
        for frame in (df_o, df_d):
            frame["district"] = frame["district"].astype(str).str.strip()
            frame["date"] = frame["date"].astype(str).str.strip()
            frame["ndvi_mean"] = pd.to_numeric(frame["ndvi_mean"], errors="coerce")
            frame["valid_pixel_fraction"] = pd.to_numeric(
                frame["valid_pixel_fraction"], errors="coerce"
            )

        merged = pd.merge(
            df_o[["district", "date", "ndvi_mean", "valid_pixel_fraction"]],
            df_d[["district", "date", "ndvi_mean", "valid_pixel_fraction"]],
            on=["district", "date"],
            how="outer",
            suffixes=("_orig", "_dup"),
            indicator=True,
        )
        miss_orig = int((merged["_merge"] == "right_only").sum())
        miss_dup = int((merged["_merge"] == "left_only").sum())
        both = merged.loc[merged["_merge"] == "both"]

        ndvi_diff = (both["ndvi_mean_orig"] - both["ndvi_mean_dup"]).abs().dropna()
        frac_diff = (
            (both["valid_pixel_fraction_orig"] - both["valid_pixel_fraction_dup"]).abs().dropna()
        )
        max_ndvi = float(ndvi_diff.max()) if not ndvi_diff.empty else 0.0
        max_frac = float(frac_diff.max()) if not frac_diff.empty else 0.0

        overall_max_ndvi_diff = max(overall_max_ndvi_diff, max_ndvi)
        overall_max_frac_diff = max(overall_max_frac_diff, max_frac)
        total_missing_in_orig += miss_orig
        total_missing_in_dup += miss_dup

        pairs.append(
            {
                "original_file": orig_path.name,
                "duplicate_file": dup_path.name,
                "matched_keys": int(len(both)),
                "missing_in_original": miss_orig,
                "missing_in_duplicate": miss_dup,
                "max_abs_diff_ndvi_mean": max_ndvi,
                "max_abs_diff_valid_pixel_fraction": max_frac,
            }
        )

    return {
        "pair_count": len(pairs),
        "unpaired_duplicates": unpaired_duplicates,
        "total_missing_in_original": total_missing_in_orig,
        "total_missing_in_duplicate": total_missing_in_dup,
        "overall_max_abs_diff_ndvi_mean": overall_max_ndvi_diff,
        "overall_max_abs_diff_valid_pixel_fraction": overall_max_frac_diff,
        "pairs": pairs,
    }


def _load_and_validate_ndvi(files: list[Path], region_id: str) -> pd.DataFrame:
    frames = [pd.read_csv(f, encoding="utf-8-sig") for f in files]
    df = pd.concat(frames, ignore_index=True)
    missing_cols = [c for c in REQUIRED_NDVI_COLUMNS if c not in df.columns]
    if missing_cols:
        raise SatelliteSchemaError(
            f"NDVI CSV(s) missing required columns {missing_cols}. "
            f"Expected: {list(REQUIRED_NDVI_COLUMNS)}"
        )

    df["region_id"] = df["region_id"].astype(str).str.strip()
    df["district"] = df["district"].astype(str).str.strip()
    df["season"] = df["season"].astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["ndvi_mean"] = pd.to_numeric(df["ndvi_mean"], errors="coerce")
    df["valid_pixel_fraction"] = pd.to_numeric(df["valid_pixel_fraction"], errors="coerce")

    if df["date"].isna().any():
        raise SatelliteSchemaError("NDVI CSV contains invalid or unparseable 'date' values.")

    wrong_regions = sorted(set(df["region_id"]) - {region_id})
    if wrong_regions:
        raise SatelliteSchemaError(
            f"NDVI CSV contains unexpected region_id values {wrong_regions}; expected '{region_id}'."
        )

    non_null_ndvi = df["ndvi_mean"].dropna()
    if ((non_null_ndvi < -1.0) | (non_null_ndvi > 1.0)).any():
        raise SatelliteSchemaError(
            "NDVI CSV has 'ndvi_mean' values outside [-1.0, 1.0] (check MODIS 0.0001 scaling)."
        )

    non_null_frac = df["valid_pixel_fraction"].dropna()
    if ((non_null_frac < 0.0) | (non_null_frac > 1.0)).any():
        raise SatelliteSchemaError(
            "NDVI CSV has 'valid_pixel_fraction' values outside [0.0, 1.0]."
        )

    return df


def _load_and_validate_weather(files: list[Path], region_id: str) -> pd.DataFrame:
    frames = [pd.read_csv(f, encoding="utf-8-sig") for f in files]
    df = pd.concat(frames, ignore_index=True)
    missing_cols = [c for c in REQUIRED_WEATHER_COLUMNS if c not in df.columns]
    if missing_cols:
        raise SatelliteSchemaError(
            f"Weather CSV(s) missing required columns {missing_cols}. "
            f"Expected: {list(REQUIRED_WEATHER_COLUMNS)}"
        )

    df["region_id"] = df["region_id"].astype(str).str.strip()
    df["district"] = df["district"].astype(str).str.strip()
    df["season"] = df["season"].astype(str).str.strip()
    for col in ("year", "month", "rain_mm", "tmean_c", "tmax_c"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    wrong_regions = sorted(set(df["region_id"]) - {region_id})
    if wrong_regions:
        raise SatelliteSchemaError(
            f"Weather CSV contains unexpected region_id values {wrong_regions}; expected '{region_id}'."
        )

    if df["month"].isna().any() or ((df["month"] < 1) | (df["month"] > 12)).any():
        raise SatelliteSchemaError("Weather CSV contains 'month' values outside 1..12.")

    non_null_rain = df["rain_mm"].dropna()
    if (non_null_rain < 0.0).any():
        raise SatelliteSchemaError("Weather CSV contains negative 'rain_mm' values.")

    # Catch forgotten Kelvin-to-Celsius conversion (> 100 C is physically Kelvin)
    non_null_tmax = df["tmax_c"].dropna()
    if (non_null_tmax > 80.0).any():
        raise SatelliteSchemaError(
            "Weather CSV contains 'tmax_c' > 80 C — check Kelvin-to-Celsius (-273.15) conversion."
        )

    return df


def _load_clean_yield_df(region: RegionConfig, yield_csv_override: Path | None = None) -> tuple[pd.DataFrame, dict[str, int]]:
    y_cfg = region.yield_csv
    y_path = yield_csv_override or y_cfg.path
    if not y_path.is_file():
        raise FileNotFoundError(
            f"Yield CSV for region '{region.region_id}' not found at '{y_path}'."
        )

    df = pd.read_csv(y_path, encoding="utf-8-sig")
    required = [y_cfg.district_col, y_cfg.season_col, y_cfg.yield_col]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Yield CSV missing configured columns: {missing}")

    raw_rows = len(df)
    df[y_cfg.district_col] = df[y_cfg.district_col].astype(str).str.strip()
    df[y_cfg.season_col] = df[y_cfg.season_col].astype(str).str.strip()

    excluded_lower = {d.strip().lower() for d in y_cfg.excluded_districts}
    keep_territory = ~df[y_cfg.district_col].str.lower().isin(excluded_lower)
    excluded_territory_rows = int((~keep_territory).sum())
    df = df.loc[keep_territory].copy()

    # Keep earlier exclusion of newer districts/rows lacking real Area/Production records
    non_null_cols = list(y_cfg.require_non_null_columns) + [y_cfg.yield_col]
    valid_mask = pd.Series(True, index=df.index)
    for col in non_null_cols:
        if col in df.columns:
            num = pd.to_numeric(df[col], errors="coerce")
            valid_mask &= num.notna() & (num > 0)
    excluded_incomplete_rows = int((~valid_mask).sum())
    df = df.loc[valid_mask].copy()

    df["__district"] = df[y_cfg.district_col]
    df["__season"] = df[y_cfg.season_col]
    df["__yield_t_ha"] = pd.to_numeric(df[y_cfg.yield_col], errors="coerce") * y_cfg.yield_to_t_ha_factor

    counts = {
        "raw_rows": raw_rows,
        "excluded_territory_rows": excluded_territory_rows,
        "excluded_incomplete_rows": excluded_incomplete_rows,
        "clean_rows": len(df),
    }
    return df, counts


def build_district_mapping(
    yield_districts: list[str],
    boundary_districts: list[str],
    explicit_aliases: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Map boundary district names to yield CSV district names without fuzzy guessing."""
    aliases = explicit_aliases or {}
    yield_set = sorted(set(yield_districts))
    boundary_set = sorted(set(boundary_districts))

    yield_by_norm: dict[str, str] = {}
    for yd in yield_set:
        norm = _normalize_district_key(yd)
        yield_by_norm.setdefault(norm, yd)

    alias_by_norm = {_normalize_district_key(k): v for k, v in aliases.items()}

    boundary_to_yield: dict[str, str] = {}
    matched_yield: set[str] = set()
    unmatched_boundary: list[str] = []

    for bd in boundary_set:
        if bd in yield_set:
            boundary_to_yield[bd] = bd
            matched_yield.add(bd)
            continue
        bd_norm = _normalize_district_key(bd)
        if bd_norm in alias_by_norm and alias_by_norm[bd_norm] in yield_set:
            target = alias_by_norm[bd_norm]
            boundary_to_yield[bd] = target
            matched_yield.add(target)
            continue
        if bd in aliases and aliases[bd] in yield_set:
            target = aliases[bd]
            boundary_to_yield[bd] = target
            matched_yield.add(target)
            continue
        if bd_norm in yield_by_norm:
            target = yield_by_norm[bd_norm]
            boundary_to_yield[bd] = target
            matched_yield.add(target)
            continue
        unmatched_boundary.append(bd)

    unmatched_yield = sorted(set(yield_set) - matched_yield)
    return {
        "boundary_to_yield": boundary_to_yield,
        "matched_count": len(boundary_to_yield),
        "unmatched_boundary_districts": sorted(unmatched_boundary),
        "unmatched_yield_districts": unmatched_yield,
    }


def load_satellite_region_data(
    region_id: str,
    satellite_root: Path = RAW_SATELLITE_DIR,
    config_path: Path = REGIONS_CONFIG_PATH,
    yield_csv_override: Path | None = None,
    verbose: bool = True,
) -> dict[str, Any]:
    """Load and validate real Earth Engine CSVs for a region, reporting gaps and mismatches.

    Never generates synthetic satellite data. Raises SatelliteDataNotFoundError with
    actionable export instructions if NDVI or weather CSVs are missing.
    """
    region = get_region_config(region_id, config_path=config_path)

    ndvi_files = _discover_csv_files(region.region_id, satellite_root, "ndvi_timeseries")
    weather_files = _discover_csv_files(region.region_id, satellite_root, "weather_monthly")

    missing_parts: list[str] = []
    if not ndvi_files:
        missing_parts.append("ndvi_timeseries*.csv")
    if not weather_files:
        missing_parts.append("weather_monthly*.csv")

    if missing_parts:
        target_dir = satellite_root / region.region_id
        raise SatelliteDataNotFoundError(
            f"Missing real satellite CSV file(s) {missing_parts} for region '{region.region_id}'.\n"
            f"Expected location: '{target_dir}' (or '{satellite_root}').\n"
            "No synthetic satellite data will be generated.\n"
            "To export these files from Google Earth Engine, follow 'docs/earth_engine/README_earth_engine.md' "
            "using 'docs/earth_engine/export_features.js' and place the downloaded CSVs into the folder above."
        )

    ndvi_df = _load_and_validate_ndvi(ndvi_files, region.region_id)
    weather_df = _load_and_validate_weather(weather_files, region.region_id)
    yield_df, yield_counts = _load_clean_yield_df(region, yield_csv_override=yield_csv_override)

    # Filter out explicitly excluded territories from satellite tables too (e.g. Islamabad)
    excluded_lower = {d.strip().lower() for d in region.yield_csv.excluded_districts}
    ndvi_df = ndvi_df.loc[~ndvi_df["district"].str.lower().isin(excluded_lower)].copy()
    weather_df = weather_df.loc[~weather_df["district"].str.lower().isin(excluded_lower)].copy()

    # Season coverage check against configured yield seasons
    expected_seasons = sorted(yield_df["__season"].unique().tolist())
    ndvi_seasons = set(ndvi_df["season"].unique())
    weather_seasons = set(weather_df["season"].unique())

    missing_ndvi_seasons = [s for s in expected_seasons if s not in ndvi_seasons]
    missing_weather_seasons = [s for s in expected_seasons if s not in weather_seasons]

    # Check missing calendar months inside each present weather season against config/regions.json
    expected_months = set(region.season_window_months)
    missing_weather_months: dict[str, list[int]] = {}
    for season_lbl, grp in weather_df.groupby("season"):
        present_months = {int(m) for m in grp["month"].dropna().unique()}
        absent = sorted(expected_months - present_months)
        if absent:
            missing_weather_months[str(season_lbl)] = absent

    # District-name mapping table (without guessing)
    boundary_districts = sorted(
        set(ndvi_df["district"].unique()) | set(weather_df["district"].unique())
    )
    yield_districts = sorted(yield_df["__district"].unique())
    mapping_report = build_district_mapping(
        yield_districts=yield_districts,
        boundary_districts=boundary_districts,
        explicit_aliases=region.yield_csv.district_aliases,
    )

    if verbose:
        if mapping_report["unmatched_yield_districts"]:
            print(
                f"[UNMATCHED YIELD DISTRICTS - {region.region_id}] "
                "Add explicit entries to yield_csv.district_aliases in config/regions.json:"
            )
            for d in mapping_report["unmatched_yield_districts"]:
                print(f"  - Yield district missing in satellite boundaries: {d}")
        if mapping_report["unmatched_boundary_districts"]:
            print(
                f"[UNMATCHED BOUNDARY DISTRICTS - {region.region_id}] "
                "Boundary names not found in yield CSV:"
            )
            for d in mapping_report["unmatched_boundary_districts"]:
                print(f"  - Boundary district missing in yield CSV: {d}")

    ndvi_missing = {col: int(ndvi_df[col].isna().sum()) for col in REQUIRED_NDVI_COLUMNS}
    weather_missing = {col: int(weather_df[col].isna().sum()) for col in REQUIRED_WEATHER_COLUMNS}
    total_ndvi_rows = len(ndvi_df)
    low_frac_lt50 = (
        float((ndvi_df["valid_pixel_fraction"].fillna(0.0) < 0.50).mean())
        if total_ndvi_rows > 0
        else 0.0
    )
    low_frac_lt25 = (
        float((ndvi_df["valid_pixel_fraction"].fillna(0.0) < 0.25).mean())
        if total_ndvi_rows > 0
        else 0.0
    )
    zero_frac = (
        float((ndvi_df["valid_pixel_fraction"].fillna(0.0) == 0.0).mean())
        if total_ndvi_rows > 0
        else 0.0
    )
    dup_check = compare_duplicate_export_files(
        region_id=region.region_id, satellite_root=satellite_root, prefix="ndvi_timeseries"
    )

    return {
        "region": region,
        "is_synthetic": False,
        "ndvi_files": [str(p) for p in ndvi_files],
        "weather_files": [str(p) for p in weather_files],
        "ndvi_df": ndvi_df,
        "weather_df": weather_df,
        "yield_df": yield_df,
        "yield_counts": yield_counts,
        "expected_seasons": expected_seasons,
        "ndvi_seasons": sorted(ndvi_seasons),
        "weather_seasons": sorted(weather_seasons),
        "missing_ndvi_seasons": missing_ndvi_seasons,
        "missing_weather_seasons": missing_weather_seasons,
        "missing_weather_months": missing_weather_months,
        "district_mapping": mapping_report,
        "data_quality": {
            "ndvi_missing_values": ndvi_missing,
            "weather_missing_values": weather_missing,
            "low_valid_pixel_fraction_lt_0_50": round(low_frac_lt50, 4),
            "low_valid_pixel_fraction_lt_0_25": round(low_frac_lt25, 4),
            "zero_valid_pixel_fraction_share": round(zero_frac, 4),
            "duplicate_export_check": dup_check,
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate exported Earth Engine satellite CSVs against config/regions.json."
    )
    parser.add_argument(
        "--region",
        type=str,
        default="punjab_pakistan_wheat",
        help="Region ID defined in config/regions.json.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    report = load_satellite_region_data(region_id=args.region, verbose=True)
    print(f"\nRegion: {report['region'].region_id} (crop={report['region'].crop})")
    print(f"NDVI rows: {len(report['ndvi_df'])} from {len(report['ndvi_files'])} file(s)")
    print(f"Weather rows: {len(report['weather_df'])} from {len(report['weather_files'])} file(s)")
    print(f"Yield rows (after exclusions): {report['yield_counts']}")
    print(f"Matched districts: {report['district_mapping']['matched_count']}")
    print(f"Missing NDVI seasons: {report['missing_ndvi_seasons']}")
    print(f"Missing Weather seasons: {report['missing_weather_seasons']}")
    print(f"Missing Weather months: {report['missing_weather_months']}")
    dq = report["data_quality"]
    print(f"NDVI missing values: {dq['ndvi_missing_values']}")
    print(f"Weather missing values: {dq['weather_missing_values']}")
    print(
        f"Low valid_pixel_fraction share: <0.50={dq['low_valid_pixel_fraction_lt_0_50']:.2%}, "
        f"<0.25={dq['low_valid_pixel_fraction_lt_0_25']:.2%}, "
        f"==0.0={dq['zero_valid_pixel_fraction_share']:.2%}"
    )
    dup = dq["duplicate_export_check"]
    print(
        f"Duplicate '(1)' export comparison: pairs={dup['pair_count']}, "
        f"missing_in_orig={dup['total_missing_in_original']}, "
        f"missing_in_dup={dup['total_missing_in_duplicate']}, "
        f"max_abs_diff_ndvi={dup['overall_max_abs_diff_ndvi_mean']}, "
        f"max_abs_diff_valid_frac={dup['overall_max_abs_diff_valid_pixel_fraction']}"
    )
