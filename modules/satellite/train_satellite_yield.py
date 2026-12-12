"""Lead-time satellite yield training, validation tuning (2017-2019), and test evaluation (2020-2024)."""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

import shared.config  # noqa: F401 - configures local .cache
from modules.satellite.features import build_satellite_feature_table
from modules.satellite.loader import RAW_SATELLITE_DIR, load_satellite_region_data
from modules.satellite.regions import REGIONS_CONFIG_PATH
from shared.config import MODELS_DIR, TONNES_PER_HA_TO_MAUNDS_PER_ACRE

SATELLITE_YIELD_MODEL_PATH: Path = MODELS_DIR / "yield_satellite_model.joblib"
SATELLITE_YIELD_METADATA_PATH: Path = MODELS_DIR / "yield_satellite_metadata.json"
SATELLITE_FEATURE_IMPORTANCE_PNG: Path = MODELS_DIR / "yield_satellite_feature_importance.png"


def _build_preprocessor(numeric_cols: list[str], scale_numeric: bool) -> ColumnTransformer:
    num_tx: Any = StandardScaler() if scale_numeric else "passthrough"
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["district"]),
            ("num", num_tx, numeric_cols),
        ]
    )


def _eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    rmse_t = float(math.sqrt(mean_squared_error(y_true, y_pred)))
    mae_t = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    return {
        "rmse_t_ha": round(rmse_t, 4),
        "mae_t_ha": round(mae_t, 4),
        "rmse_maunds_acre": round(rmse_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 4),
        "mae_maunds_acre": round(mae_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 4),
        "r2": round(r2, 4),
    }


def _candidate_configs(seed: int) -> dict[str, list[tuple[dict[str, Any], bool]]]:
    """Return hyperparameter candidates per family: (params, scale_numeric)."""
    return {
        "ridge": [({"alpha": a}, True) for a in (1.0, 10.0, 50.0, 150.0, 300.0)],
        "random_forest": [
            ({"n_estimators": n, "max_depth": d, "min_samples_leaf": l}, False)
            for n, d, l in ((200, 5, 4), (250, 8, 3), (250, 10, 2))
        ],
        "xgboost": [
            ({"n_estimators": n, "max_depth": d, "learning_rate": lr, "reg_lambda": lam}, False)
            for n, d, lr, lam in (
                (120, 3, 0.03, 5.0),
                (180, 3, 0.05, 2.0),
                (250, 4, 0.05, 1.0),
            )
        ],
    }


def _make_pipeline(
    family: str,
    params: dict[str, Any],
    numeric_cols: list[str],
    scale_numeric: bool,
    seed: int,
) -> Pipeline:
    prep = _build_preprocessor(numeric_cols, scale_numeric=scale_numeric)
    if family == "ridge":
        reg: Any = Ridge(**params)
    elif family == "random_forest":
        reg = RandomForestRegressor(**params, random_state=seed, n_jobs=-1)
    elif family == "xgboost":
        reg = XGBRegressor(
            **params,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=seed,
            n_jobs=1,
        )
    else:
        raise ValueError(f"Unknown family: {family}")
    return Pipeline([("prep", prep), ("reg", reg)])


def _tune_and_evaluate_feature_set(
    df: pd.DataFrame,
    numeric_cols: list[str],
    val_cutoff: int,
    test_cutoff: int,
    flagged_districts: set[str],
    seed: int,
) -> dict[str, Any]:
    """Tune Ridge, RF, XGBoost strictly on val (2017-2019), then evaluate once on test (2020-2024)."""
    feature_cols = ["district"] + numeric_cols
    sub_train = df[df["year_start"] < val_cutoff].copy()
    val_df = df[(df["year_start"] >= val_cutoff) & (df["year_start"] < test_cutoff)].copy()
    full_train = df[df["year_start"] < test_cutoff].copy()
    test_df = df[df["year_start"] >= test_cutoff].copy()

    X_sub = sub_train[feature_cols]
    y_sub = sub_train["delta_yield_t_ha"].to_numpy()
    X_val = val_df[feature_cols]
    y_val_abs = val_df["yield_t_ha"].to_numpy()
    val_lag1 = val_df["lag1_yield_t_ha"].to_numpy()

    X_train_full = full_train[feature_cols]
    y_train_full = full_train["delta_yield_t_ha"].to_numpy()
    X_test = test_df[feature_cols]
    y_test_abs = test_df["yield_t_ha"].to_numpy()
    test_lag1 = test_df["lag1_yield_t_ha"].to_numpy()

    clean32_mask = ~test_df["district"].isin(flagged_districts).to_numpy()

    tuned_summary: dict[str, dict[str, Any]] = {}
    test_metrics_34: dict[str, dict[str, float]] = {}
    test_metrics_32: dict[str, dict[str, float]] = {}
    fitted_models: dict[str, Pipeline] = {}

    for family, cands in _candidate_configs(seed).items():
        best_val_rmse = float("inf")
        best_params: dict[str, Any] = {}
        best_scale = False
        best_val_m: dict[str, float] = {}

        for params, scale_num in cands:
            pipe = _make_pipeline(family, params, numeric_cols, scale_num, seed)
            pipe.fit(X_sub, y_sub)
            val_preds = val_lag1 + pipe.predict(X_val)
            m = _eval_metrics(y_val_abs, val_preds)
            if m["rmse_t_ha"] < best_val_rmse:
                best_val_rmse = m["rmse_t_ha"]
                best_params = params
                best_scale = scale_num
                best_val_m = m

        tuned_summary[family] = {
            "params": best_params,
            "scale_numeric": best_scale,
            "val_metrics": best_val_m,
        }

        final_pipe = _make_pipeline(family, best_params, numeric_cols, best_scale, seed)
        final_pipe.fit(X_train_full, y_train_full)
        test_preds = test_lag1 + final_pipe.predict(X_test)
        test_metrics_34[family] = _eval_metrics(y_test_abs, test_preds)
        if clean32_mask.any():
            test_metrics_32[family] = _eval_metrics(
                y_test_abs[clean32_mask], test_preds[clean32_mask]
            )
        fitted_models[family] = final_pipe

    best_family = min(
        tuned_summary, key=lambda f: tuned_summary[f]["val_metrics"]["rmse_t_ha"]
    )
    return {
        "feature_cols": feature_cols,
        "numeric_cols": numeric_cols,
        "tuning": tuned_summary,
        "best_family_by_val": best_family,
        "best_val_metrics": tuned_summary[best_family]["val_metrics"],
        "test_metrics_34": test_metrics_34,
        "test_metrics_32": test_metrics_32,
        "fitted_models": fitted_models,
        "best_pipeline": fitted_models[best_family],
        "split_counts": {
            "sub_train": len(sub_train),
            "val": len(val_df),
            "full_train": len(full_train),
            "test_34": len(test_df),
            "test_32": int(clean32_mask.sum()),
        },
    }


def _extract_feature_importance(pipe: Pipeline, top_k: int = 12) -> list[dict[str, float | str]]:
    prep = pipe.named_steps["prep"]
    reg = pipe.named_steps["reg"]
    names = list(prep.get_feature_names_out())
    weights = getattr(reg, "feature_importances_", None)
    if weights is None and hasattr(reg, "coef_"):
        weights = np.abs(reg.coef_)
    if weights is None:
        return []
    pairs = sorted(zip(names, weights), key=lambda x: x[1], reverse=True)[:top_k]
    return [
        {"feature": str(n).replace("num__", "").replace("cat__", ""), "importance": round(float(v), 4)}
        for n, v in pairs
    ]


def save_feature_importance_chart(
    importance_rows: list[dict[str, float | str]],
    output_path: Path,
    title: str,
) -> Path:
    """Save clean horizontal bar chart of top satellite + agronomic feature importances."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(reversed(importance_rows))
    labels = [str(r["feature"]) for r in rows]
    vals = [float(r["importance"]) for r in rows]
    colors = ["#C9A227" if i < len(rows) - 3 else "#1F5130" for i in range(len(rows))]

    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    ax.barh(labels, vals, color=colors)
    ax.set_title(title, fontsize=11, pad=10, color="#1E2A22")
    ax.set_xlabel("Relative Importance / |Standardized Coefficient|", fontsize=9.5)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    fig.patch.set_facecolor("#FAF7F0")
    ax.set_facecolor("#FFFFFF")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    return output_path


def train_satellite_yield_models(
    region_id: str = "punjab_pakistan_wheat",
    satellite_root: Path = RAW_SATELLITE_DIR,
    config_path: Path = REGIONS_CONFIG_PATH,
    yield_csv_override: Path | None = None,
    model_path: Path = SATELLITE_YIELD_MODEL_PATH,
    metadata_path: Path = SATELLITE_YIELD_METADATA_PATH,
    importance_chart_path: Path = SATELLITE_FEATURE_IMPORTANCE_PNG,
    val_years: int = 3,
    test_years: int = 5,
    seed: int = 42,
) -> dict[str, Any]:
    """Train & compare lead-time satellite yield models, select by validation, and save."""
    loaded = load_satellite_region_data(
        region_id=region_id,
        satellite_root=satellite_root,
        config_path=config_path,
        yield_csv_override=yield_csv_override,
        verbose=True,
    )
    region = loaded["region"]
    boundary_to_yield = loaded["district_mapping"]["boundary_to_yield"]
    if not boundary_to_yield:
        raise ValueError(
            f"No districts matched for region '{region_id}'. "
            "Check yield_csv.district_aliases in config/regions.json."
        )

    flagged_districts = set(region.yield_csv.boundary_mismatch_flagged_districts)
    max_months = len(region.season_window_months)
    lead_cutoffs: list[tuple[str, int]] = [
        (f"lead_m{k}", k) for k in range(1, min(5, max_months))
    ]
    lead_cutoffs.append(("lead_full", max_months))

    lead_results: dict[str, Any] = {}
    lead_models_bundle: dict[str, Any] = {}
    non_sat_reference: dict[str, Any] | None = None
    baselines_34: dict[str, dict[str, float]] = {}
    baselines_32: dict[str, dict[str, float]] = {}

    for lead_name, k_months in lead_cutoffs:
        feat_df, feat_info = build_satellite_feature_table(
            ndvi_df=loaded["ndvi_df"],
            weather_df=loaded["weather_df"],
            yield_df=loaded["yield_df"],
            region=region,
            boundary_to_yield=boundary_to_yield,
            cutoff_month_count=k_months,
        )

        unique_years = sorted(feat_df["year_start"].unique().tolist())
        if len(unique_years) <= val_years + test_years:
            raise ValueError(
                f"Need > {val_years + test_years} seasons, found {len(unique_years)}."
            )
        test_cutoff = unique_years[-test_years]
        val_cutoff = unique_years[-(test_years + val_years)]

        # Compute baselines & non-satellite ML model ONCE on the exact same 34/32-district test set
        if non_sat_reference is None:
            test_df = feat_df[feat_df["year_start"] >= test_cutoff]
            y_test_abs = test_df["yield_t_ha"].to_numpy()
            lag1_test = test_df["lag1_yield_t_ha"].to_numpy()
            hmean_test = test_df["district_mean_yield_t_ha"].to_numpy()
            clean32_mask = ~test_df["district"].isin(flagged_districts).to_numpy()

            baselines_34 = {
                "previous_year_district_yield": _eval_metrics(y_test_abs, lag1_test),
                "historical_mean_up_to_prior_year": _eval_metrics(y_test_abs, hmean_test),
            }
            if clean32_mask.any():
                baselines_32 = {
                    "previous_year_district_yield": _eval_metrics(
                        y_test_abs[clean32_mask], lag1_test[clean32_mask]
                    ),
                    "historical_mean_up_to_prior_year": _eval_metrics(
                        y_test_abs[clean32_mask], hmean_test[clean32_mask]
                    ),
                }

            non_sat_reference = _tune_and_evaluate_feature_set(
                df=feat_df,
                numeric_cols=feat_info["non_satellite_numeric_columns"],
                val_cutoff=val_cutoff,
                test_cutoff=test_cutoff,
                flagged_districts=flagged_districts,
                seed=seed,
            )

        sat_numeric_cols = (
            feat_info["non_satellite_numeric_columns"]
            + feat_info["satellite_feature_columns"]
        )
        sat_eval = _tune_and_evaluate_feature_set(
            df=feat_df,
            numeric_cols=sat_numeric_cols,
            val_cutoff=val_cutoff,
            test_cutoff=test_cutoff,
            flagged_districts=flagged_districts,
            seed=seed,
        )

        val_rmse = sat_eval["best_val_metrics"]["rmse_t_ha"]
        lead_models_bundle[lead_name] = {
            "cutoff_month_count": k_months,
            "active_months": feat_info["active_months"],
            "pipeline": sat_eval["best_pipeline"],
            "model_family": sat_eval["best_family_by_val"],
            "feature_cols": sat_eval["feature_cols"],
            "val_metrics": sat_eval["best_val_metrics"],
            "interval_90_halfwidth_t_ha": round(1.645 * val_rmse, 4),
            "interval_68_halfwidth_t_ha": round(val_rmse, 4),
            "latest_features_by_district": (
                feat_df.sort_values("year_start")
                .groupby("district")
                .tail(1)
                .set_index("district")[sat_eval["feature_cols"][1:]]
                .to_dict(orient="index")
            ),
        }

        lead_results[lead_name] = {
            "cutoff_month_count": k_months,
            "active_months": feat_info["active_months"],
            "interpolated_ndvi_total": feat_info["interpolated_ndvi_total"],
            "interpolated_ndvi_per_season": feat_info["interpolated_ndvi_per_season"],
            "split_counts": sat_eval["split_counts"],
            "validation_tuning": sat_eval["tuning"],
            "selected_family_by_val": sat_eval["best_family_by_val"],
            "selected_val_metrics": sat_eval["best_val_metrics"],
            "test_metrics_34_districts": sat_eval["test_metrics_34"],
            "test_metrics_32_no_jhang_sheikhupura": sat_eval["test_metrics_32"],
            "feature_importance": _extract_feature_importance(sat_eval["best_pipeline"]),
        }

    # Select overall best satellite lead-time model strictly by validation RMSE
    best_lead_name = min(
        lead_results, key=lambda ln: lead_results[ln]["selected_val_metrics"]["rmse_t_ha"]
    )
    best_lead_info = lead_results[best_lead_name]
    best_family = best_lead_info["selected_family_by_val"]

    # Check if any satellite model beat both non-satellite ML and previous-year baseline on test
    non_sat_best_fam = non_sat_reference["best_family_by_val"]
    non_sat_test_34 = non_sat_reference["test_metrics_34"][non_sat_best_fam]
    sat_selected_test_34 = best_lead_info["test_metrics_34_districts"][best_family]

    save_feature_importance_chart(
        best_lead_info["feature_importance"],
        importance_chart_path,
        title=f"Top Yield Features ({best_lead_name}: {best_family}, {region.crop})",
    )

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "region_id": region.region_id,
            "crop": region.crop,
            "is_synthetic": False,
            "target_mode": "delta",
            "best_lead_name": best_lead_name,
            "lead_models": lead_models_bundle,
            "supported_districts": sorted(set(boundary_to_yield.values())),
            "boundary_mismatch_flagged_districts": sorted(flagged_districts),
            "excluded_districts": list(region.yield_csv.excluded_districts)
            + loaded["district_mapping"]["unmatched_yield_districts"],
        },
        model_path,
    )

    metadata: dict[str, Any] = {
        "module": "satellite_yield_prediction",
        "region_id": region.region_id,
        "crop": region.crop,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "is_synthetic": False,
        "data_sources": {
            "ndvi": "MODIS/061/MOD13Q1 (250 m, SummaryQA <= 1, masked to ESA/WorldCover/v200 cropland class 40)",
            "rainfall": "UCSB-CHG/CHIRPS/DAILY (monthly sum, mm)",
            "temperature": "ECMWF/ERA5_LAND/MONTHLY_AGGR (tmean_c, tmax_c converted from Kelvin)",
            "yield_csv": str(region.yield_csv.path),
            "boundaries": "FAO/GAUL/2015/level2 (34 Punjab districts matched)",
            "duplicate_1_files_used": False,
        },
        "seasons_used": {
            "raw_seasons": loaded["expected_seasons"],
            "modeling_start_year": int(feat_df["year_start"].min()),
            "modeling_end_year": int(feat_df["year_start"].max()),
            "val_years": f"{val_cutoff}–{test_cutoff - 1}",
            "test_years": f"{test_cutoff}–{int(feat_df['year_start'].max())}",
        },
        "districts": {
            "matched_count": len(set(boundary_to_yield.values())),
            "matched_districts": sorted(set(boundary_to_yield.values())),
            "excluded_no_satellite": loaded["district_mapping"]["unmatched_yield_districts"],
            "excluded_territory": list(region.yield_csv.excluded_districts),
            "boundary_mismatch_flagged_districts": sorted(flagged_districts),
            "boundary_mismatch_note": (
                "Chiniot (carved out of Jhang in 2009) and Nankana Sahib (carved out of Sheikhupura in 2005) "
                "are absent from the 2015 boundary polygons, so Jhang and Sheikhupura polygons still include "
                "those areas while post-2005/2009 yield records reflect the smaller split districts."
            ),
        },
        "baselines_34_districts": baselines_34,
        "baselines_32_no_jhang_sheikhupura": baselines_32,
        "non_satellite_ml_34_districts": {
            "selected_family_by_val": non_sat_best_fam,
            "val_metrics": non_sat_reference["best_val_metrics"],
            "test_metrics_34": non_sat_reference["test_metrics_34"],
            "test_metrics_32": non_sat_reference["test_metrics_32"],
        },
        "lead_time_results": lead_results,
        "best_overall_by_val": {
            "lead_time": best_lead_name,
            "model_family": best_family,
            "val_metrics": best_lead_info["selected_val_metrics"],
            "test_metrics_34": sat_selected_test_34,
            "test_metrics_32": best_lead_info["test_metrics_32_no_jhang_sheikhupura"][best_family],
            "beats_non_satellite_ml_on_test_34": sat_selected_test_34["rmse_t_ha"] < non_sat_test_34["rmse_t_ha"],
            "beats_previous_year_baseline_on_test_34": sat_selected_test_34["rmse_t_ha"] < baselines_34["previous_year_district_yield"]["rmse_t_ha"],
        },
        "limitations": [
            "District-level aggregate yields only (no field-level ground truth).",
            "Coarse 250 m MODIS pixel resolution mixed across crop calendars.",
            "Cloud/fog masking causes occasional zero-valid-pixel dates (24 NaNs interpolated within season).",
            "Covers 34 of 36 Punjab districts (Chiniot and Nankana Sahib lack polygons and fall back to non-satellite model).",
            "Jhang and Sheikhupura 2015 polygons still span pre-split Chiniot and Nankana Sahib areas.",
            "Only 5 chronological test seasons (2020-21 to 2024-25).",
            "Validated only for the pilot region (punjab_pakistan_wheat).",
        ],
        "artifacts": {
            "model_path": str(model_path),
            "feature_importance_chart": str(importance_chart_path),
        },
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train lead-time satellite yield models.")
    parser.add_argument("--region", type=str, default="punjab_pakistan_wheat")
    args = parser.parse_args()
    summary = train_satellite_yield_models(region_id=args.region)

    print("\n=== Non-Satellite Reference (34 districts, 2020-2024 test) ===")
    for b_name, m in summary["baselines_34_districts"].items():
        print(f"  {b_name:34s}: RMSE={m['rmse_t_ha']:.4f} ({m['rmse_maunds_acre']:.2f} md/ac), MAE={m['mae_t_ha']:.4f}, R2={m['r2']:.4f}")
    ns = summary["non_satellite_ml_34_districts"]
    ns_fam = ns["selected_family_by_val"]
    ns_m = ns["test_metrics_34"][ns_fam]
    print(f"  non_sat_ml ({ns_fam:10s}, val-sel) : RMSE={ns_m['rmse_t_ha']:.4f} ({ns_m['rmse_maunds_acre']:.2f} md/ac), MAE={ns_m['mae_t_ha']:.4f}, R2={ns_m['r2']:.4f}")

    print("\n=== Satellite Lead-Time Results (34 districts, 2020-2024 test) ===")
    for lname, linfo in summary["lead_time_results"].items():
        print(f"\n[{lname}] months={linfo['active_months']} | selected_by_val={linfo['selected_family_by_val']} (val_RMSE={linfo['selected_val_metrics']['rmse_t_ha']:.4f})")
        for fam, m34 in linfo["test_metrics_34_districts"].items():
            m32 = linfo["test_metrics_32_no_jhang_sheikhupura"][fam]
            print(
                f"  34d {fam:14s}: RMSE={m34['rmse_t_ha']:.4f} t/ha ({m34['rmse_maunds_acre']:.2f} md/ac), "
                f"MAE={m34['mae_t_ha']:.4f} t/ha ({m34['mae_maunds_acre']:.2f} md/ac), R2={m34['r2']:.4f} | "
                f"32d RMSE={m32['rmse_t_ha']:.4f}, R2={m32['r2']:.4f}"
            )
    print("\nBest overall by validation:", summary["best_overall_by_val"])
