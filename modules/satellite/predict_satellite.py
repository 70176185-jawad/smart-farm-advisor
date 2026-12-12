"""Satellite yield inference with predicted ranges and automatic non-satellite fallback."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from modules.satellite.train_satellite_yield import (
    SATELLITE_YIELD_METADATA_PATH,
    SATELLITE_YIELD_MODEL_PATH,
)
from modules.yield_prediction.predict import (
    HIGH_SEVERITY_DISEASES,
    MODERATE_SEVERITY_DISEASES,
    predict_yield as predict_non_satellite_yield,
)
from shared.config import (
    DEFAULT_CROP,
    TONNES_PER_HA_TO_MAUNDS_PER_ACRE,
    YIELD_METADATA_PATH,
)
from shared.i18n import normalize_lang, t


@lru_cache(maxsize=2)
def _load_satellite_bundle(model_path_str: str) -> dict[str, Any]:
    path = Path(model_path_str)
    if not path.is_file():
        raise FileNotFoundError(f"Satellite yield model not found at {path}.")
    return joblib.load(path)


def clear_satellite_yield_cache() -> None:
    """Clear cached satellite yield model bundle."""
    _load_satellite_bundle.cache_clear()


def _apply_stress_feedback(
    base_yield_t_ha: float,
    detected_disease: str | None,
    disease_confidence: float | None,
    water_stress_level: str | None,
    code: str,
) -> tuple[float, list[dict[str, Any]]]:
    adjustments: list[dict[str, Any]] = []
    combined_multiplier = 1.0

    if detected_disease and detected_disease not in ("Healthy", "Uncertain"):
        if detected_disease in HIGH_SEVERITY_DISEASES:
            pct_loss = 0.18
        elif detected_disease in MODERATE_SEVERITY_DISEASES:
            pct_loss = 0.12
        else:
            pct_loss = 0.08
        if disease_confidence is not None and 0.60 <= disease_confidence < 0.80:
            pct_loss *= 0.85
        combined_multiplier *= 1.0 - pct_loss
        adjustments.append(
            {
                "factor": "disease",
                "detail": detected_disease,
                "pct_change": -round(pct_loss * 100, 1),
                "message": (
                    f"Detected {detected_disease} reduces projected yield by ~{pct_loss * 100:.1f}%."
                    if code == "en"
                    else f"تشخیص شدہ بیماری ({detected_disease}) کی وجہ سے متوقع پیداوار میں ~{pct_loss * 100:.1f}% کمی شامل کی گئی ہے۔"
                ),
            }
        )

    stress_norm = (water_stress_level or "none").strip().lower()
    if stress_norm in ("moderate", "high", "severe"):
        stress_loss = {"moderate": 0.08, "high": 0.15, "severe": 0.22}[stress_norm]
        combined_multiplier *= 1.0 - stress_loss
        adjustments.append(
            {
                "factor": "water_stress",
                "detail": stress_norm,
                "pct_change": -round(stress_loss * 100, 1),
                "message": (
                    f"{stress_norm.title()} water stress reduces projected yield by ~{stress_loss * 100:.1f}%."
                    if code == "en"
                    else f"پانی کے دباؤ ({stress_norm}) کی وجہ سے متوقع پیداوار میں ~{stress_loss * 100:.1f}% کمی شامل کی گئی ہے۔"
                ),
            }
        )

    return max(0.25, base_yield_t_ha * combined_multiplier), adjustments


def predict_yield_satellite_or_fallback(
    district: str,
    lead_time: str = "auto",
    area_thousand_acres: float | None = None,
    year_start: int = 2025,
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    disease_confidence: float | None = None,
    water_stress_level: str | None = None,
    lang: str = "en",
    sat_model_path: Path = SATELLITE_YIELD_MODEL_PATH,
    sat_metadata_path: Path = SATELLITE_YIELD_METADATA_PATH,
) -> dict[str, Any]:
    """Predict yield using satellite+weather model when district is covered, else fallback."""
    code = normalize_lang(lang)
    use_fallback = not sat_model_path.is_file()
    bundle: dict[str, Any] | None = None
    canonical_district = district.strip()

    if not use_fallback:
        bundle = _load_satellite_bundle(str(sat_model_path.resolve()))
        supported = {d.lower(): d for d in bundle.get("supported_districts", [])}
        if canonical_district.lower() in supported:
            canonical_district = supported[canonical_district.lower()]
        else:
            use_fallback = True

    if use_fallback or bundle is None:
        res = predict_non_satellite_yield(
            district=district,
            area_thousand_acres=area_thousand_acres,
            year_start=year_start,
            crop=crop,
            detected_disease=detected_disease,
            disease_confidence=disease_confidence,
            water_stress_level=water_stress_level,
            lang=code,
        )
        non_sat_meta = (
            json.loads(YIELD_METADATA_PATH.read_text(encoding="utf-8"))
            if YIELD_METADATA_PATH.is_file()
            else {}
        )
        val_rmse = (
            non_sat_meta.get("validation_tuning", {})
            .get(str(res.get("model_used")), {})
            .get("val_metrics", {})
            .get("rmse_t_ha", 0.25)
        )
        half_w = round(1.645 * float(val_rmse), 3)
        adj_t = float(res["adjusted_yield_t_ha"])
        res["prediction_mode"] = "non_satellite_fallback"
        res["lead_time"] = "none"
        res["fallback_reason"] = (
            f"{canonical_district} is not present in the satellite boundary polygons; using the non-satellite model."
            if code == "en"
            else f"{canonical_district} کی سیٹلائٹ حد بندی دستیاب نہیں ہے؛ اس لیے غیر سیٹلائٹ ضلعی ماڈل استعمال کیا گیا ہے۔"
        )
        res["boundary_mismatch_warning"] = None
        res["yield_range_t_ha"] = [round(max(0.2, adj_t - half_w), 3), round(adj_t + half_w, 3)]
        res["yield_range_maunds_acre"] = [
            round(res["yield_range_t_ha"][0] * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
            round(res["yield_range_t_ha"][1] * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
        ]
        res["satellite_features_summary"] = None
        return res

    chosen_lead = bundle["best_lead_name"] if lead_time == "auto" else lead_time
    lead_models = bundle["lead_models"]
    if chosen_lead not in lead_models:
        raise ValueError(f"Unknown lead_time '{chosen_lead}'. Options: {list(lead_models.keys())}")

    lm = lead_models[chosen_lead]
    latest_map = lm["latest_features_by_district"]
    feat_row = dict(latest_map[canonical_district])

    old_area = float(feat_row["area_thousand_acres"])
    if area_thousand_acres is not None and old_area > 0:
        feat_row["area_thousand_acres"] = float(area_thousand_acres)
        feat_row["area_change_pct"] = (float(area_thousand_acres) - old_area) / old_area
    feat_row["year_trend"] = int(year_start) - 2000
    feat_row["district"] = canonical_district

    row_df = pd.DataFrame([feat_row])[lm["feature_cols"]]
    pred_delta = float(lm["pipeline"].predict(row_df)[0])
    lag1_val = float(feat_row["lag1_yield_t_ha"])
    base_yield_t_ha = max(0.3, lag1_val + pred_delta)

    adjusted_t_ha, adjustments = _apply_stress_feedback(
        base_yield_t_ha=base_yield_t_ha,
        detected_disease=detected_disease,
        disease_confidence=disease_confidence,
        water_stress_level=water_stress_level,
        code=code,
    )

    half_w = float(lm["interval_90_halfwidth_t_ha"])
    low_t = round(max(0.2, adjusted_t_ha - half_w), 3)
    high_t = round(adjusted_t_ha + half_w, 3)

    flagged = set(bundle.get("boundary_mismatch_flagged_districts", []))
    boundary_warn = None
    if canonical_district in flagged:
        boundary_warn = (
            f"Boundary note: The 2015 satellite polygon for {canonical_district} still covers pre-split areas (Chiniot/Nankana Sahib), which may differ from post-2005/2009 yield records."
            if code == "en"
            else f"حد بندی کی اطلاع: {canonical_district} کا 2015 کا سیٹلائٹ نقشہ پرانی حدود پر مشتمل ہے، جو نئے اضلاع بننے کے بعد کے ریکارڈ سے مختلف ہو سکتا ہے۔"
        )

    sat_meta = (
        json.loads(sat_metadata_path.read_text(encoding="utf-8"))
        if sat_metadata_path.is_file()
        else {}
    )
    test_m = (
        sat_meta.get("lead_time_results", {})
        .get(chosen_lead, {})
        .get("test_metrics_34_districts", {})
        .get(lm["model_family"])
    )

    return {
        "crop": crop,
        "district": canonical_district,
        "year_start": int(year_start),
        "prediction_mode": "satellite",
        "lead_time": chosen_lead,
        "active_months": lm["active_months"],
        "inputs_used": {
            "area_thousand_acres": round(float(feat_row["area_thousand_acres"]), 2),
            "lag1_yield_t_ha": round(lag1_val, 4),
            "rolling3_yield_t_ha": round(float(feat_row["rolling3_yield_t_ha"]), 4),
        },
        "satellite_features_summary": {
            "ndvi_peak": round(float(feat_row["ndvi_peak"]), 4),
            "ndvi_auc_daily_mean": round(float(feat_row["ndvi_auc_daily_mean"]), 4),
            "ndvi_auc_anomaly": round(float(feat_row["ndvi_auc_anomaly"]), 4),
            "rain_total_mm": round(float(feat_row["rain_total_mm"]), 1),
            "tmean_avg_c": round(float(feat_row["tmean_avg_c"]), 2),
            "heat_stress_months": int(feat_row["heat_stress_months"]),
        },
        "base_yield_t_ha": round(base_yield_t_ha, 3),
        "base_yield_maunds_acre": round(base_yield_t_ha * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
        "adjusted_yield_t_ha": round(adjusted_t_ha, 3),
        "adjusted_yield_maunds_acre": round(adjusted_t_ha * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
        "yield_range_t_ha": [low_t, high_t],
        "yield_range_maunds_acre": [
            round(low_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
            round(high_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
        ],
        "adjustments": adjustments,
        "model_used": f"satellite_{chosen_lead}_{lm['model_family']}",
        "model_metrics": test_m,
        "fallback_reason": None,
        "boundary_mismatch_warning": boundary_warn,
        "language": code,
        "is_synthetic_model": False,
        "source_type": "real",
        "synthetic_warning": None,
        "disclaimer": t("disclaimer_general", code),
    }
