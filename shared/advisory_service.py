"""Shared advisory service coordinating all 4 modules and cross-module feedback links."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from modules.fertilizer_recommender import recommend_fertilizer
from modules.irrigation_advisor import (
    advise_irrigation,
    fetch_open_meteo_forecast,
    normalize_manual_forecast,
)
from shared.config import (
    DEFAULT_CROP,
    DISEASE_CONFIDENCE_THRESHOLD,
    DISEASE_METADATA_PATH,
    YIELD_METADATA_PATH,
    YIELD_SATELLITE_METADATA_PATH,
)
from shared.districts import list_districts
from shared.i18n import normalize_lang, t
from shared.kb_loader import get_disease_treatment


def run_disease_advisory(
    image_input: str | Path | bytes,
    lang: str = "en",
    confidence_threshold: float = DISEASE_CONFIDENCE_THRESHOLD,
) -> dict[str, Any]:
    """Run disease prediction and enrich with top-3 predictions and Healthy caution note."""
    from modules.disease_detection import predict_disease

    code = normalize_lang(lang)
    result = predict_disease(
        image_input=image_input,
        lang=code,
        confidence_threshold=confidence_threshold,
    )

    sorted_probs = sorted(
        result["probabilities"].items(), key=lambda kv: kv[1], reverse=True
    )[:3]
    top_3: list[dict[str, Any]] = []
    for cls_name, prob in sorted_probs:
        kb_info = get_disease_treatment(cls_name, lang=code)
        top_3.append(
            {
                "class_name": cls_name,
                "display_name": kb_info.get("display_name", cls_name),
                "confidence": round(float(prob), 4),
            }
        )
    result["top_predictions"] = top_3

    if not result["is_uncertain"] and result["predicted_class"] == "Healthy":
        result["healthy_caution_note"] = (
            "The model predicts this leaf is Healthy. If the plant still looks weak, discolored, or diseased in the field, consult a local Punjab Agriculture Extension officer for an in-person check."
            if code == "en"
            else "ماڈل کے مطابق یہ پتہ صحت مند ہے۔ اگر کھیت میں پودا پھر بھی کمزور یا بیمار نظر آئے تو معائنے کے لیے مقامی محکمہ زراعت پنجاب کے افسر سے مشورہ کریں۔"
        )
    else:
        result["healthy_caution_note"] = None

    result["disclaimer"] = (
        f"{t('disclaimer_general', code)} "
        + (
            "Confirm chemical choice and exact dosage on the product label or with a local agriculture extension officer."
            if code == "en"
            else "کسی بھی زرعی دوا اور اس کی مقدار کی تصدیق پروڈکٹ کے لیبل یا مقامی زرعی افسر سے ضرور کروائیں۔"
        )
    )
    return result


def run_yield_advisory(
    district: str,
    lead_time: str = "auto",
    area_thousand_acres: float | None = None,
    year_start: int = 2025,
    lag1_yield_t_ha: float | None = None,
    rolling3_yield_t_ha: float | None = None,
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    disease_confidence: float | None = None,
    water_stress_level: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Run satellite yield forecast (or non-satellite fallback for uncovered districts)."""
    if lag1_yield_t_ha is None and rolling3_yield_t_ha is None:
        from modules.satellite.predict_satellite import predict_yield_satellite_or_fallback

        return predict_yield_satellite_or_fallback(
            district=district,
            lead_time=lead_time,
            area_thousand_acres=area_thousand_acres,
            year_start=year_start,
            crop=crop,
            detected_disease=detected_disease,
            disease_confidence=disease_confidence,
            water_stress_level=water_stress_level,
            lang=lang,
        )

    from modules.yield_prediction import predict_yield

    return predict_yield(
        district=district,
        area_thousand_acres=area_thousand_acres,
        year_start=year_start,
        lag1_yield_t_ha=lag1_yield_t_ha,
        rolling3_yield_t_ha=rolling3_yield_t_ha,
        crop=crop,
        detected_disease=detected_disease,
        disease_confidence=disease_confidence,
        water_stress_level=water_stress_level,
        lang=lang,
    )


def run_field_yield_advisory(
    polygon_lon_lat: list[list[float]] | list[tuple[float, float]],
    district_override: str | None = None,
    window_mode: str = "peak_rabi",
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    disease_confidence: float | None = None,
    water_stress_level: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Run live 10m Sentinel-2 calibrated yield estimation for a drawn field polygon."""
    from modules.satellite.field_estimator import estimate_calibrated_field_yield

    return estimate_calibrated_field_yield(
        polygon_lon_lat=polygon_lon_lat,
        district_override=district_override,
        window_mode=window_mode,
        crop=crop,
        detected_disease=detected_disease,
        disease_confidence=disease_confidence,
        water_stress_level=water_stress_level,
        lang=lang,
    )


def run_irrigation_advisory(
    district_id: str,
    days_after_sowing: int,
    soil_texture: str,
    forecast_days: list[dict[str, Any]] | None = None,
    use_live_weather: bool = False,
    days_since_last_irrigation: int = 14,
    initial_depletion_mm: float | None = None,
    field_area_acres: float = 1.0,
    tubewell_lps: float = 28.3,
    irrigation_method: str = "flood",
    latitude: float | None = None,
    longitude: float | None = None,
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Run FAO-56 irrigation advice from either live Open-Meteo (with recent history) or manual forecast."""
    source_label = "manual"
    past_days: list[dict[str, Any]] | None = None
    past_window = min(14, max(1, int(days_since_last_irrigation))) if days_since_last_irrigation > 0 else 0

    if use_live_weather and not forecast_days:
        live = fetch_open_meteo_forecast(
            district_id=district_id,
            days=7,
            past_days=past_window,
            latitude=latitude,
            longitude=longitude,
        )
        cleaned_days = live["days"]
        past_days = live.get("past_days") or None
        source_label = "open-meteo"
    else:
        if not forecast_days:
            raise ValueError("Provide manual forecast_days or set use_live_weather=True.")
        cleaned_days = normalize_manual_forecast(forecast_days)
        if use_live_weather:
            source_label = "open-meteo"
            if past_window > 0:
                try:
                    live_hist = fetch_open_meteo_forecast(
                        district_id=district_id,
                        days=1,
                        past_days=past_window,
                        latitude=latitude,
                        longitude=longitude,
                    )
                    past_days = live_hist.get("past_days") or None
                except Exception:
                    past_days = None

    return advise_irrigation(
        district_id=district_id,
        days_after_sowing=days_after_sowing,
        soil_texture=soil_texture,
        forecast_days=cleaned_days,
        days_since_last_irrigation=days_since_last_irrigation,
        initial_depletion_mm=initial_depletion_mm,
        crop=crop,
        detected_disease=detected_disease,
        forecast_source=source_label,
        lang=lang,
        field_area_acres=field_area_acres,
        tubewell_lps=tubewell_lps,
        irrigation_method=irrigation_method,
        past_days=past_days,
        latitude_override=latitude,
    )


def run_fertilizer_advisory(
    olsen_p_ppm: float,
    exchangeable_k_ppm: float,
    soil_ph: float,
    organic_matter_pct: float | None = None,
    available_n_ppm: float | None = None,
    farming_system: str = "irrigated",
    previous_crop: str = "fallow",
    area_value: float = 1.0,
    area_unit: str = "acres",
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Run soil-test fertilizer advice incorporating fungal disease nitrogen reduction."""
    return recommend_fertilizer(
        olsen_p_ppm=olsen_p_ppm,
        exchangeable_k_ppm=exchangeable_k_ppm,
        soil_ph=soil_ph,
        organic_matter_pct=organic_matter_pct,
        available_n_ppm=available_n_ppm,
        farming_system=farming_system,
        previous_crop=previous_crop,
        area_value=area_value,
        area_unit=area_unit,
        crop=crop,
        detected_disease=detected_disease,
        lang=lang,
    )


def get_system_status(lang: str = "en") -> dict[str, Any]:
    """Return active crop config, model provenance (real vs synthetic), and data sources."""
    code = normalize_lang(lang)
    disease_meta = (
        json.loads(DISEASE_METADATA_PATH.read_text(encoding="utf-8"))
        if DISEASE_METADATA_PATH.is_file()
        else {}
    )
    yield_meta = (
        json.loads(YIELD_METADATA_PATH.read_text(encoding="utf-8"))
        if YIELD_METADATA_PATH.is_file()
        else {}
    )
    yield_sat_meta = (
        json.loads(YIELD_SATELLITE_METADATA_PATH.read_text(encoding="utf-8"))
        if YIELD_SATELLITE_METADATA_PATH.is_file()
        else {}
    )
    sat_best = yield_sat_meta.get("best_overall_by_val", {})
    sat_ready = bool(sat_best and "test_metrics_34" in sat_best)
    active_yield_is_synthetic = (
        yield_sat_meta.get("is_synthetic", True)
        if sat_ready
        else yield_meta.get("is_synthetic", True)
    )
    active_yield_model = (
        f"satellite_{sat_best.get('lead_time')}_{sat_best.get('model_family')}"
        if sat_ready
        else yield_meta.get("best_model")
    )
    active_yield_metrics = (
        sat_best.get("test_metrics_34")
        if sat_ready
        else yield_meta.get("best_metrics")
    )

    return {
        "app_name": t("app_title", code),
        "pilot_crop": DEFAULT_CROP,
        "language": code,
        "districts": list_districts(lang=code),
        "modules": {
            "disease_detection": {
                "ready": bool(disease_meta),
                "is_synthetic": disease_meta.get("is_synthetic", True),
                "architecture": disease_meta.get("architecture", "MobileNetV2"),
                "num_classes": len(disease_meta.get("class_names", [])),
                "test_accuracy": disease_meta.get("evaluation", {}).get("accuracy"),
            },
            "yield_prediction": {
                "ready": bool(sat_ready or yield_meta),
                "is_synthetic": active_yield_is_synthetic,
                "satellite_enabled": sat_ready,
                "best_model": active_yield_model,
                "metrics": active_yield_metrics,
                "time_split": yield_meta.get("time_split"),
                "districts": yield_meta.get("districts", []),
                "satellite_matched_districts": yield_sat_meta.get("districts", {}).get(
                    "matched_count", 0
                ),
            },
            "irrigation_advisor": {
                "ready": True,
                "is_synthetic": False,
                "method": "FAO-56 Hargreaves-Samani ET0 + Wheat Kc Soil Water Balance",
            },
            "fertilizer_recommender": {
                "ready": True,
                "is_synthetic": False,
                "method": "Rule-based Punjab Calcareous Soil Interpreter (soil_rules.json)",
            },
        },
        "data_sources": [
            {
                "module": "پتوں کی بیماری کی تشخیص" if code == "ur" else "Disease Detection",
                "is_real": not disease_meta.get("is_synthetic", True),
                "source": (
                    (
                        "حقیقی گندم کے پتوں اور کیڑوں کا ڈیٹا سیٹ (Kaggle، 15 اقسام، ڈپلیکیٹ سے پاک)"
                        if code == "ur"
                        else "Real wheat leaf & pest dataset (Kaggle, 15 classes, leak-free deduplicated subset)"
                    )
                    if disease_meta and not disease_meta.get("is_synthetic", True)
                    else ("مصنوعی نمونہ تصاویر (صرف آزمائش)" if code == "ur" else "Synthetic fallback images (demo only)")
                ),
            },
            {
                "module": "گندم کی پیداوار کا اندازہ" if code == "ur" else "Yield Prediction",
                "is_real": not active_yield_is_synthetic,
                "source": (
                    (
                        "حقیقی پنجاب ضلعی گندم ڈیٹا (Kaggle) + MODIS NDVI، CHIRPS بارش اور ERA5-Land درجہ حرارت (34 اضلاع؛ 2 نئے اضلاع پر ضلعی ماڈل)"
                        if sat_ready and code == "ur"
                        else (
                            "Real Punjab district yield CSV (Kaggle) + MODIS/CHIRPS/ERA5-Land Earth Engine satellite features (34 districts; district-only fallback for Chiniot & Nankana Sahib)"
                            if sat_ready
                            else (
                                "حقیقی پنجاب ضلعی گندم ڈیٹا (Kaggle، 2000-01 تا 2024-25)"
                                if code == "ur"
                                else "Real Punjab district wheat dataset (Kaggle: muhammadsohaib15/punjab-district-wise-wheat-yield-and-production, 2000-01 to 2024-25)"
                            )
                        )
                    )
                    if (sat_ready or yield_meta) and not active_yield_is_synthetic
                    else ("مصنوعی ضلعی پیداوار ڈیٹا (صرف آزمائش)" if code == "ur" else "Synthetic district yield fallback (demo only)")
                ),
            },
            {
                "module": "آبپاشی کا مشورہ" if code == "ur" else "Irrigation Advisor",
                "is_real": True,
                "source": (
                    "FAO-56 فصل کی آبی ضروریات + Open-Meteo 7 روزہ لائیو موسمی پیشگوئی (یا آف لائن دستی اندراج)"
                    if code == "ur"
                    else "FAO-56 crop water equations + Live 7-day weather forecasts via Open-Meteo API (or offline manual entry)"
                ),
            },
            {
                "module": "کھاد کی سفارش" if code == "ur" else "Fertilizer Recommender",
                "is_real": True,
                "source": (
                    "پنجاب کی زمینوں کے لیبارٹری ٹیسٹ اور کھاد کے اصول (soil_rules.json)"
                    if code == "ur"
                    else "Agronomic soil test thresholds & Punjab calcareous soil guidelines (soil_rules.json)"
                ),
            },
        ],
    }
