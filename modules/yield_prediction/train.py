"""Time-based delta-target training, validation tuning (2017-2019), and test evaluation (2020-2024)."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from modules.yield_prediction.synthetic_data import generate_synthetic_yield_csv
from shared.config import (
    DEFAULT_CROP,
    RAW_YIELD_DIR,
    SAMPLE_YIELD_CSV,
    TONNES_PER_HA_TO_MAUNDS_PER_ACRE,
    YIELD_DISTRICT_STATS_PATH,
    YIELD_METADATA_PATH,
    YIELD_MODEL_PATH,
)
from shared.data_resolver import DatasetSource, resolve_yield_dataset_path
from shared.i18n import t

ACRES_PER_HECTARE: float = 2.47105
YEAR_ORIGIN: int = 2000

FEATURE_COLUMNS: tuple[str, ...] = (
    "district",
    "year_trend",
    "area_thousand_acres",
    "area_change_pct",
    "lag1_yield_t_ha",
    "lag2_yield_t_ha",
    "rolling3_yield_t_ha",
    "district_mean_yield_t_ha",
)
CATEGORICAL_FEATURES: list[str] = ["district"]
NUMERIC_FEATURES: list[str] = [
    "year_trend",
    "area_thousand_acres",
    "area_change_pct",
    "lag1_yield_t_ha",
    "lag2_yield_t_ha",
    "rolling3_yield_t_ha",
    "district_mean_yield_t_ha",
]


def parse_year_start(year_label: str) -> int:
    """Parse '2000-01' or '2024' into integer starting year (2000, 2024)."""
    text = str(year_label).strip()
    return int(text.split("-")[0])


def load_and_prepare_yield_dataframe(
    csv_path: Path,
    exclude_districts: tuple[str, ...] = ("Islamabad",),
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load district yield CSV, convert units, and build strictly causal delta features.

    Target: ``delta_yield_t_ha = yield_t_ha - lag1_yield_t_ha``.
    Excludes specified non-Punjab territories (e.g. Islamabad) and rows with
    missing/non-positive Area or Production.
    """
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    required = {
        "District",
        "Year",
        "Area('000 acres)",
        "Production('000 tonns)",
        "Yield(tonnes_per_acre)",
    }
    missing_cols = required - set(df.columns)
    if missing_cols:
        raise ValueError(f"Yield CSV missing required columns: {sorted(missing_cols)}")

    raw_rows = len(df)
    df = df.rename(
        columns={
            "District": "district",
            "Year": "year_label",
            "Area('000 acres)": "area_thousand_acres",
            "Production('000 tonns)": "production_thousand_tonnes",
            "Yield(tonnes_per_acre)": "yield_t_per_acre",
        }
    )
    df["district"] = df["district"].astype(str).str.strip()
    df["year_label"] = df["year_label"].astype(str).str.strip()
    df["year_start"] = df["year_label"].apply(parse_year_start)
    df["year_trend"] = df["year_start"] - YEAR_ORIGIN

    excluded_set = {d.strip().lower() for d in exclude_districts}
    territory_mask = ~df["district"].str.lower().isin(excluded_set)
    excluded_territory_rows = int((~territory_mask).sum())
    df = df.loc[territory_mask].copy()

    for col in ("area_thousand_acres", "production_thousand_tonnes", "yield_t_per_acre"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    valid_mask = (
        df["area_thousand_acres"].notna()
        & df["production_thousand_tonnes"].notna()
        & df["yield_t_per_acre"].notna()
        & (df["area_thousand_acres"] > 0)
        & (df["production_thousand_tonnes"] > 0)
        & (df["yield_t_per_acre"] > 0)
    )
    excluded_rows = int((~valid_mask).sum())
    df = df.loc[valid_mask].copy()

    # Verified unit conversion: tonnes/acre * 2.47105 acres/ha = tonnes/hectare
    df["yield_t_ha"] = df["yield_t_per_acre"] * ACRES_PER_HECTARE
    df = df.sort_values(["district", "year_start"]).reset_index(drop=True)

    # Strictly causal prior-year features (zero target leakage)
    grp_y = df.groupby("district")["yield_t_ha"]
    grp_a = df.groupby("district")["area_thousand_acres"]

    df["lag1_yield_t_ha"] = grp_y.shift(1)
    df["lag2_yield_t_ha"] = grp_y.shift(2)
    df["rolling3_yield_t_ha"] = grp_y.transform(
        lambda s: s.shift(1).rolling(window=3, min_periods=1).mean()
    )
    df["district_mean_yield_t_ha"] = grp_y.transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    prev_area = grp_a.shift(1)
    df["area_change_pct"] = np.where(
        prev_area > 0, (df["area_thousand_acres"] - prev_area) / prev_area, np.nan
    )
    df["delta_yield_t_ha"] = df["yield_t_ha"] - df["lag1_yield_t_ha"]

    before_lag_drop = len(df)
    df = df.dropna(
        subset=[
            "lag1_yield_t_ha",
            "lag2_yield_t_ha",
            "rolling3_yield_t_ha",
            "district_mean_yield_t_ha",
            "area_change_pct",
            "delta_yield_t_ha",
        ]
    ).reset_index(drop=True)
    lag_rows_dropped = before_lag_drop - len(df)

    stats = {
        "raw_rows": raw_rows,
        "excluded_districts": list(exclude_districts),
        "excluded_territory_rows": excluded_territory_rows,
        "excluded_missing_or_invalid_rows": excluded_rows,
        "initial_rows_dropped_for_lag2": lag_rows_dropped,
        "modeling_rows": len(df),
        "district_count": int(df["district"].nunique()),
        "year_min": int(df["year_start"].min()),
        "year_max": int(df["year_start"].max()),
    }
    return df, stats


def _build_preprocessor(scale_numeric: bool = False) -> ColumnTransformer:
    num_transformer: Any = StandardScaler() if scale_numeric else "passthrough"
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
            ("num", num_transformer, NUMERIC_FEATURES),
        ]
    )


def _eval_regression(y_true_t_ha: np.ndarray, y_pred_t_ha: np.ndarray) -> dict[str, float]:
    rmse_t = float(math.sqrt(mean_squared_error(y_true_t_ha, y_pred_t_ha)))
    mae_t = float(mean_absolute_error(y_true_t_ha, y_pred_t_ha))
    r2 = float(r2_score(y_true_t_ha, y_pred_t_ha))
    return {
        "rmse_t_ha": round(rmse_t, 4),
        "mae_t_ha": round(mae_t, 4),
        "rmse_maunds_acre": round(rmse_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 4),
        "mae_maunds_acre": round(mae_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 4),
        "r2": round(r2, 4),
    }


def resolve_or_prepare_yield_dataset(
    raw_dir: Path = RAW_YIELD_DIR,
    sample_csv: Path = SAMPLE_YIELD_CSV,
    seed: int = 42,
) -> DatasetSource:
    """Prefer real CSV in data/raw/yield_data/; fall back to synthetic CSV only if missing."""
    source = resolve_yield_dataset_path(raw_dir=raw_dir, sample_csv=sample_csv)
    if not source.is_synthetic:
        print(f"[INFO] Real yield dataset found: {source.description_en}")
        return source

    print(
        "[NOTICE] No real yield CSV found in "
        f"'{raw_dir}'. Falling back to SYNTHETIC sample CSV at '{sample_csv}'."
    )
    if not source.exists:
        generate_synthetic_yield_csv(output_path=sample_csv, seed=seed)
        source = resolve_yield_dataset_path(raw_dir=raw_dir, sample_csv=sample_csv)
    return source


def _make_candidate_grid(seed: int) -> dict[str, list[tuple[dict[str, Any], Pipeline]]]:
    """Hyperparameter candidates tuned strictly on the pre-2020 validation block."""
    rf_cands = [
        (
            {"n_estimators": n_est, "max_depth": depth, "min_samples_leaf": leaf},
            Pipeline(
                [
                    ("prep", _build_preprocessor(scale_numeric=False)),
                    (
                        "reg",
                        RandomForestRegressor(
                            n_estimators=n_est,
                            max_depth=depth,
                            min_samples_leaf=leaf,
                            random_state=seed,
                            n_jobs=-1,
                        ),
                    ),
                ]
            ),
        )
        for n_est, depth, leaf in (
            (200, 5, 4),
            (250, 8, 3),
            (250, 10, 2),
        )
    ]
    xgb_cands = [
        (
            {"n_estimators": n_est, "max_depth": depth, "learning_rate": lr, "reg_lambda": lam},
            Pipeline(
                [
                    ("prep", _build_preprocessor(scale_numeric=False)),
                    (
                        "reg",
                        XGBRegressor(
                            n_estimators=n_est,
                            max_depth=depth,
                            learning_rate=lr,
                            subsample=0.85,
                            colsample_bytree=0.85,
                            reg_lambda=lam,
                            random_state=seed,
                            n_jobs=1,
                        ),
                    ),
                ]
            ),
        )
        for n_est, depth, lr, lam in (
            (120, 3, 0.03, 5.0),
            (180, 3, 0.05, 2.0),
            (250, 4, 0.05, 1.0),
        )
    ]
    ridge_cands = [
        (
            {"alpha": alpha},
            Pipeline(
                [
                    ("prep", _build_preprocessor(scale_numeric=True)),
                    ("reg", Ridge(alpha=alpha)),
                ]
            ),
        )
        for alpha in (1.0, 10.0, 50.0, 150.0)
    ]
    return {
        "random_forest_delta": rf_cands,
        "xgboost_delta": xgb_cands,
        "ridge_delta": ridge_cands,
    }


def _build_pipeline_from_params(family: str, params: dict[str, Any], seed: int) -> Pipeline:
    if family == "random_forest_delta":
        return Pipeline(
            [
                ("prep", _build_preprocessor(scale_numeric=False)),
                ("reg", RandomForestRegressor(**params, random_state=seed, n_jobs=-1)),
            ]
        )
    if family == "xgboost_delta":
        return Pipeline(
            [
                ("prep", _build_preprocessor(scale_numeric=False)),
                (
                    "reg",
                    XGBRegressor(
                        **params,
                        subsample=0.85,
                        colsample_bytree=0.85,
                        random_state=seed,
                        n_jobs=1,
                    ),
                ),
            ]
        )
    if family == "ridge_delta":
        return Pipeline(
            [
                ("prep", _build_preprocessor(scale_numeric=True)),
                ("reg", Ridge(**params)),
            ]
        )
    raise ValueError(f"Unknown model family: {family}")


def train_yield_model(
    raw_dir: Path = RAW_YIELD_DIR,
    sample_csv: Path = SAMPLE_YIELD_CSV,
    model_path: Path = YIELD_MODEL_PATH,
    metadata_path: Path = YIELD_METADATA_PATH,
    district_stats_path: Path = YIELD_DISTRICT_STATS_PATH,
    test_years: int = 5,
    val_years: int = 3,
    exclude_districts: tuple[str, ...] = ("Islamabad",),
    crop: str = DEFAULT_CROP,
    seed: int = 42,
) -> dict[str, Any]:
    """Tune delta-target models on pre-test validation block (2017-2019), evaluate once on test (2020-2024)."""
    source = resolve_or_prepare_yield_dataset(raw_dir=raw_dir, sample_csv=sample_csv, seed=seed)
    df, prep_stats = load_and_prepare_yield_dataframe(
        source.path, exclude_districts=exclude_districts
    )

    unique_years = sorted(df["year_start"].unique().tolist())
    if len(unique_years) <= test_years + val_years:
        raise ValueError(
            f"Need > {test_years + val_years} years for train/val/test split, found {len(unique_years)}."
        )

    test_cutoff = unique_years[-test_years]
    val_cutoff = unique_years[-(test_years + val_years)]

    sub_train_df = df[df["year_start"] < val_cutoff].copy()
    val_df = df[(df["year_start"] >= val_cutoff) & (df["year_start"] < test_cutoff)].copy()
    full_train_df = df[df["year_start"] < test_cutoff].copy()
    test_df = df[df["year_start"] >= test_cutoff].copy()

    # 1) Tune hyperparameters strictly on sub_train -> val (never touching test_df)
    X_sub = sub_train_df[list(FEATURE_COLUMNS)]
    y_sub_delta = sub_train_df["delta_yield_t_ha"].to_numpy()
    X_val = val_df[list(FEATURE_COLUMNS)]
    y_val_abs = val_df["yield_t_ha"].to_numpy()
    val_lag1 = val_df["lag1_yield_t_ha"].to_numpy()

    best_per_family: dict[str, dict[str, Any]] = {}
    for family, cand_list in _make_candidate_grid(seed).items():
        best_val_rmse = float("inf")
        best_cfg: dict[str, Any] = {}
        best_val_metrics: dict[str, float] = {}
        for params, pipe in cand_list:
            pipe.fit(X_sub, y_sub_delta)
            pred_abs = val_lag1 + pipe.predict(X_val)
            m = _eval_regression(y_val_abs, pred_abs)
            if m["rmse_t_ha"] < best_val_rmse:
                best_val_rmse = m["rmse_t_ha"]
                best_cfg = params
                best_val_metrics = m
        best_per_family[family] = {
            "params": best_cfg,
            "val_metrics": best_val_metrics,
        }

    # Select winning ML family strictly by validation RMSE (no peeking at test set)
    selected_ml_name = min(
        best_per_family, key=lambda f: best_per_family[f]["val_metrics"]["rmse_t_ha"]
    )

    # 2) Refit the tuned RF, XGBoost, and Ridge models on full pre-test training block, evaluate ONCE on test
    X_train_full = full_train_df[list(FEATURE_COLUMNS)]
    y_train_full_delta = full_train_df["delta_yield_t_ha"].to_numpy()
    X_test = test_df[list(FEATURE_COLUMNS)]
    y_test_abs = test_df["yield_t_ha"].to_numpy()
    test_lag1 = test_df["lag1_yield_t_ha"].to_numpy()

    baselines: dict[str, dict[str, float]] = {
        "previous_year_district_yield": _eval_regression(y_test_abs, test_lag1),
        "historical_mean_up_to_prior_year": _eval_regression(
            y_test_abs, test_df["district_mean_yield_t_ha"].to_numpy()
        ),
    }

    test_comparison: dict[str, dict[str, float]] = {}
    fitted_full: dict[str, Pipeline] = {}
    for family, info in best_per_family.items():
        pipe = _build_pipeline_from_params(family, info["params"], seed=seed)
        pipe.fit(X_train_full, y_train_full_delta)
        test_preds_abs = test_lag1 + pipe.predict(X_test)
        test_comparison[family] = _eval_regression(y_test_abs, test_preds_abs)
        fitted_full[family] = pipe

    best_model = fitted_full[selected_ml_name]
    beats_prev_year_baseline = (
        test_comparison[selected_ml_name]["rmse_t_ha"]
        < baselines["previous_year_district_yield"]["rmse_t_ha"]
    )

    # 3) Save district reference stats from all observed years for runtime prediction
    district_stats: dict[str, dict[str, Any]] = {}
    for district, grp in df.groupby("district"):
        grp_sorted = grp.sort_values("year_start")
        latest = grp_sorted.iloc[-1]
        prev = grp_sorted.iloc[-2] if len(grp_sorted) >= 2 else latest
        last3_mean = float(grp_sorted["yield_t_ha"].tail(3).mean())
        all_mean = float(grp_sorted["yield_t_ha"].mean())
        prev_area = float(prev["area_thousand_acres"])
        latest_area = float(latest["area_thousand_acres"])
        area_chg = (latest_area - prev_area) / prev_area if prev_area > 0 else 0.0
        district_stats[str(district)] = {
            "latest_year_label": str(latest["year_label"]),
            "latest_year_start": int(latest["year_start"]),
            "latest_area_thousand_acres": round(latest_area, 2),
            "prev_area_thousand_acres": round(prev_area, 2),
            "latest_area_change_pct": round(area_chg, 4),
            "latest_yield_t_ha": round(float(latest["yield_t_ha"]), 4),
            "lag2_yield_t_ha": round(float(prev["yield_t_ha"]), 4),
            "rolling3_yield_t_ha": round(last3_mean, 4),
            "district_mean_yield_t_ha": round(all_mean, 4),
        }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "pipeline": best_model,
            "model_name": selected_ml_name,
            "target_mode": "delta",
            "crop": crop,
            "feature_columns": list(FEATURE_COLUMNS),
            "is_synthetic": source.is_synthetic,
            "source_type": source.source_type,
        },
        model_path,
    )

    district_stats_path.parent.mkdir(parents=True, exist_ok=True)
    district_stats_path.write_text(json.dumps(district_stats, indent=2), encoding="utf-8")

    # Feature importance / coefficient summary from selected model
    prep = best_model.named_steps["prep"]
    reg = best_model.named_steps["reg"]
    feat_names = list(prep.get_feature_names_out())
    weights = getattr(reg, "feature_importances_", None)
    if weights is None and hasattr(reg, "coef_"):
        weights = np.abs(reg.coef_)
    top_features: list[dict[str, float | str]] = []
    if weights is not None:
        pairs = sorted(zip(feat_names, weights), key=lambda x: x[1], reverse=True)[:10]
        top_features = [{"feature": str(f), "importance": round(float(v), 4)} for f, v in pairs]

    metadata: dict[str, Any] = {
        "module": "yield_prediction",
        "crop": crop,
        "target_mode": "delta (yield - lag1, reconstructed via lag1 + pred_delta)",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "is_synthetic": source.is_synthetic,
        "source_type": source.source_type,
        "dataset_path": str(source.path),
        "dataset_description_en": source.description_en,
        "dataset_description_ur": source.description_ur,
        "synthetic_warning_en": t("synthetic_data_warning", "en") if source.is_synthetic else None,
        "synthetic_warning_ur": t("synthetic_data_warning", "ur") if source.is_synthetic else None,
        "unit_conversion": "Yield(tonnes_per_acre) * 2.47105 = tonnes/ha; tonnes/ha * 10.1171 = maunds/acre",
        "preprocessing": prep_stats,
        "time_split": {
            "sub_train_years": f"{int(sub_train_df['year_start'].min())}–{int(sub_train_df['year_start'].max())}",
            "val_tuning_years": f"{int(val_df['year_start'].min())}–{int(val_df['year_start'].max())}",
            "full_train_years": f"{int(full_train_df['year_start'].min())}–{int(full_train_df['year_start'].max())}",
            "test_years": f"{int(test_df['year_start'].min())}–{int(test_df['year_start'].max())}",
            "sub_train_rows": len(sub_train_df),
            "val_rows": len(val_df),
            "train_rows": len(full_train_df),
            "test_rows": len(test_df),
            "val_cutoff_year_start": int(val_cutoff),
            "test_cutoff_year_start": int(test_cutoff),
        },
        "validation_tuning": best_per_family,
        "baselines": baselines,
        "model_comparison": test_comparison,
        "best_model": selected_ml_name,
        "best_metrics": test_comparison[selected_ml_name],
        "beats_previous_year_baseline": beats_prev_year_baseline,
        "top_features": top_features,
        "districts": sorted(district_stats.keys()),
        "artifacts": {
            "model_path": str(model_path),
            "district_stats_path": str(district_stats_path),
        },
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Tune and compare delta-target RF, XGBoost, and Ridge.")
    parser.add_argument("--test-years", type=int, default=5, help="Latest N years reserved for test split.")
    parser.add_argument("--val-years", type=int, default=3, help="Last N pre-test years used for tuning.")
    parser.add_argument("--crop", type=str, default=DEFAULT_CROP, help="Crop parameter (default: wheat).")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    summary = train_yield_model(test_years=args.test_years, val_years=args.val_years, crop=args.crop)
    print("\n=== Delta-Target Yield Training Summary ===")
    print(f"Data source : {summary['source_type'].upper()} (is_synthetic={summary['is_synthetic']})")
    print(f"Preprocessing: {summary['preprocessing']}")
    ts = summary["time_split"]
    print(
        f"Splits      : sub_train={ts['sub_train_years']} ({ts['sub_train_rows']}), "
        f"val={ts['val_tuning_years']} ({ts['val_rows']}), "
        f"full_train={ts['full_train_years']} ({ts['train_rows']}), "
        f"test={ts['test_years']} ({ts['test_rows']})"
    )
    print("Validation tuning winner per family (2017–2019):")
    for fam, info in summary["validation_tuning"].items():
        vm = info["val_metrics"]
        print(f"  - {fam:22s}: RMSE={vm['rmse_t_ha']:.4f} t/ha, R2={vm['r2']:.4f}, params={info['params']}")
    print("Held-out test comparison (2020–2024):")
    for b_name, m in {**summary["baselines"], **summary["model_comparison"]}.items():
        print(
            f"  - {b_name:32s}: "
            f"RMSE={m['rmse_t_ha']:.4f} t/ha ({m['rmse_maunds_acre']:.2f} md/ac), "
            f"MAE={m['mae_t_ha']:.4f} t/ha ({m['mae_maunds_acre']:.2f} md/ac), "
            f"R2={m['r2']:.4f}"
        )
    print(
        f"Selected ML model (by val RMSE): {summary['best_model']} | "
        f"Beats previous-year baseline on test: {summary['beats_previous_year_baseline']}"
    )
