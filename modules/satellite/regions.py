"""Region & crop calendar configuration loader backed by config/regions.json."""

from __future__ import annotations

import calendar
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from shared.config import PROJECT_ROOT

REGIONS_CONFIG_PATH: Path = PROJECT_ROOT / "config" / "regions.json"


@dataclass(frozen=True)
class HeatStressConfig:
    tmax_threshold_c: float
    months: tuple[int, ...]


@dataclass(frozen=True)
class YieldCsvConfig:
    path: Path
    district_col: str
    season_col: str
    area_col: str | None
    production_col: str | None
    yield_col: str
    yield_to_t_ha_factor: float
    excluded_districts: tuple[str, ...]
    require_non_null_columns: tuple[str, ...]
    district_aliases: dict[str, str]
    boundary_mismatch_flagged_districts: tuple[str, ...] = ()


@dataclass(frozen=True)
class RegionConfig:
    """Validated region + crop calendar configuration loaded from config/regions.json."""

    region_id: str
    display_name_en: str
    display_name_ur: str
    crop: str
    country: str
    country_iso3: str
    admin_level: int
    admin1_name: str | None
    sowing_month: int
    harvest_month: int
    crosses_calendar_year: bool
    season_window_months: tuple[int, ...]
    heat_stress: HeatStressConfig
    satellite_settings: dict[str, Any]
    yield_csv: YieldCsvConfig


def _validate_month(m: int, field_name: str) -> int:
    val = int(m)
    if not 1 <= val <= 12:
        raise ValueError(f"{field_name} must be between 1 and 12, got {m}.")
    return val


def load_regions_config(config_path: Path = REGIONS_CONFIG_PATH) -> dict[str, RegionConfig]:
    """Load and validate all region entries from config/regions.json."""
    if not config_path.is_file():
        raise FileNotFoundError(f"Region configuration file not found: {config_path}")

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    regions_raw = raw.get("regions")
    if not isinstance(regions_raw, dict) or not regions_raw:
        raise ValueError(f"'regions' mapping is missing or empty in {config_path}")

    parsed: dict[str, RegionConfig] = {}
    for region_id, entry in regions_raw.items():
        sow_m = _validate_month(entry["sowing_month"], f"{region_id}.sowing_month")
        harv_m = _validate_month(entry["harvest_month"], f"{region_id}.harvest_month")
        win_months = tuple(
            _validate_month(m, f"{region_id}.season_window_months")
            for m in entry["season_window_months"]
        )
        if not win_months:
            raise ValueError(f"{region_id}.season_window_months cannot be empty.")

        hs_raw = entry["heat_stress"]
        hs_months = tuple(
            _validate_month(m, f"{region_id}.heat_stress.months")
            for m in hs_raw["months"]
        )
        heat_cfg = HeatStressConfig(
            tmax_threshold_c=float(hs_raw["tmax_threshold_c"]),
            months=hs_months,
        )

        y_raw = entry["yield_csv"]
        cols = y_raw["columns"]
        raw_path = Path(y_raw["path"])
        resolved_yield_path = raw_path if raw_path.is_absolute() else (PROJECT_ROOT / raw_path)

        yield_cfg = YieldCsvConfig(
            path=resolved_yield_path,
            district_col=str(cols["district"]),
            season_col=str(cols["season"]),
            area_col=cols.get("area"),
            production_col=cols.get("production"),
            yield_col=str(cols["yield"]),
            yield_to_t_ha_factor=float(y_raw.get("yield_to_t_ha_factor", 1.0)),
            excluded_districts=tuple(str(x) for x in y_raw.get("excluded_districts", [])),
            require_non_null_columns=tuple(
                str(x) for x in y_raw.get("require_non_null_columns", [])
            ),
            district_aliases={
                str(k): str(v) for k, v in (y_raw.get("district_aliases") or {}).items()
            },
            boundary_mismatch_flagged_districts=tuple(
                str(x) for x in y_raw.get("boundary_mismatch_flagged_districts", [])
            ),
        )

        disp = entry.get("display_name") or {}
        parsed[region_id] = RegionConfig(
            region_id=str(entry.get("region_id", region_id)),
            display_name_en=str(disp.get("en", region_id)),
            display_name_ur=str(disp.get("ur", region_id)),
            crop=str(entry["crop"]),
            country=str(entry["country"]),
            country_iso3=str(entry["country_iso3"]),
            admin_level=int(entry["admin_level"]),
            admin1_name=entry.get("admin1_name"),
            sowing_month=sow_m,
            harvest_month=harv_m,
            crosses_calendar_year=bool(entry["crosses_calendar_year"]),
            season_window_months=win_months,
            heat_stress=heat_cfg,
            satellite_settings=dict(entry.get("satellite") or {}),
            yield_csv=yield_cfg,
        )
    return parsed


def get_region_config(
    region_id: str, config_path: Path = REGIONS_CONFIG_PATH
) -> RegionConfig:
    """Return a single validated RegionConfig by region_id."""
    regions = load_regions_config(config_path)
    if region_id not in regions:
        raise ValueError(
            f"Unknown region_id '{region_id}'. Available: {sorted(regions.keys())}"
        )
    return regions[region_id]


def list_region_ids(config_path: Path = REGIONS_CONFIG_PATH) -> list[str]:
    """List all configured region IDs from config/regions.json."""
    return sorted(load_regions_config(config_path).keys())


def parse_season_start_year(season_label: str) -> int:
    """Extract the starting calendar year from a season string like '2000-01' or '2023'."""
    text = str(season_label).strip()
    return int(text.split("-")[0])


def compute_season_date_bounds(region: RegionConfig, season_label: str) -> tuple[date, date]:
    """Compute inclusive (start_date, end_date) for a season from config/regions.json."""
    start_year = parse_season_start_year(season_label)
    end_year = start_year + 1 if region.crosses_calendar_year else start_year
    start_dt = date(start_year, region.sowing_month, 1)
    last_day = calendar.monthrange(end_year, region.harvest_month)[1]
    end_dt = date(end_year, region.harvest_month, last_day)
    return start_dt, end_dt
