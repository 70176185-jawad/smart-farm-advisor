"""Rule-based wheat fertilizer recommender from soil_rules.json (Module 4)."""

from __future__ import annotations

import math
from typing import Any

from modules.irrigation_advisor.fao56 import FUNGAL_DISEASE_CLASSES
from shared.config import DEFAULT_CROP, SUPPORTED_CROPS
from shared.i18n import localize_value, normalize_lang, t
from shared.kb_loader import load_soil_rules_kb


def _classify_level(value: float, low_max: float, medium_max: float) -> str:
    if value <= low_max:
        return "low"
    if value <= medium_max:
        return "medium"
    return "high"


def recommend_fertilizer(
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
    """Recommend N-P2O5-K2O rates and DAP/Urea/SOP bags from soil test values."""
    code = normalize_lang(lang)
    crop_l = (crop or DEFAULT_CROP).strip().lower()
    if crop_l not in SUPPORTED_CROPS:
        raise ValueError(f"Unsupported crop '{crop}'. Supported pilot crops: {SUPPORTED_CROPS}")

    if organic_matter_pct is None and available_n_ppm is None:
        raise ValueError("Provide either organic_matter_pct or available_n_ppm.")
    if area_value <= 0:
        raise ValueError("area_value must be > 0.")

    kb = load_soil_rules_kb()
    thresholds = kb["thresholds"]
    ha_to_ac = float(kb["metadata"]["hectare_to_acre"])
    bag_kg = float(kb["metadata"]["bag_weight_kg"])

    sys_key = farming_system.strip().lower()
    if sys_key not in ("irrigated", "rainfed"):
        raise ValueError("farming_system must be 'irrigated' or 'rainfed'.")

    prev_key = previous_crop.strip().lower()
    prev_map = kb["previous_crop_adjustments_kg_per_ha"]
    if prev_key not in prev_map:
        raise ValueError(f"previous_crop must be one of {list(prev_map.keys())}.")

    unit_key = area_unit.strip().lower()
    if unit_key not in ("acres", "hectares"):
        raise ValueError("area_unit must be 'acres' or 'hectares'.")

    # Classify soil N, P, K into low / medium / high
    if available_n_ppm is not None:
        n_status = _classify_level(
            float(available_n_ppm),
            float(thresholds["available_n_ppm"]["low_max"]),
            float(thresholds["available_n_ppm"]["medium_max"]),
        )
    else:
        n_status = _classify_level(
            float(organic_matter_pct),
            float(thresholds["organic_matter_pct"]["low_max"]),
            float(thresholds["organic_matter_pct"]["medium_max"]),
        )

    p_status = _classify_level(
        float(olsen_p_ppm),
        float(thresholds["olsen_p_ppm"]["low_max"]),
        float(thresholds["olsen_p_ppm"]["medium_max"]),
    )
    k_status = _classify_level(
        float(exchangeable_k_ppm),
        float(thresholds["exchangeable_k_ppm"]["low_max"]),
        float(thresholds["exchangeable_k_ppm"]["medium_max"]),
    )

    base_targets = kb["nutrient_targets_kg_per_ha"][sys_key]
    prev_adj = prev_map[prev_key]

    target_n_ha = max(0.0, float(base_targets["N"][n_status]) + float(prev_adj["N"]))
    target_p2o5_ha = max(0.0, float(base_targets["P2O5"][p_status]) + float(prev_adj["P2O5"]))
    target_k2o_ha = max(0.0, float(base_targets["K2O"][k_status]) + float(prev_adj["K2O"]))

    # Cross-module feedback: reduce nitrogen advice by 20% if active fungal disease detected
    disease_n_reduction_applied = False
    disease_n_note: str | None = None
    if detected_disease and detected_disease in FUNGAL_DISEASE_CLASSES:
        disease_n_reduction_applied = True
        target_n_ha = round(target_n_ha * 0.80, 1)
        disease_n_note = (
            f"Nitrogen reduced by 20% because fungal disease ({detected_disease}) was detected; excess nitrogen creates lush, susceptible foliage and accelerates rust/mildew spread."
            if code == "en"
            else f"پھپھوندی کی بیماری ({detected_disease}) کی وجہ سے نائٹروجن کی سفارش 20% کم کر دی گئی ہے؛ زیادہ نائٹروجن سے پتوں میں بیماری تیزی سے پھیلتی ہے۔"
        )

    # Convert kg/ha to requested total farm area (and per-acre for Punjab farmers)
    total_hectares = area_value / ha_to_ac if unit_key == "acres" else area_value
    total_acres = area_value if unit_key == "acres" else area_value * ha_to_ac

    per_acre_n = target_n_ha / ha_to_ac
    per_acre_p2o5 = target_p2o5_ha / ha_to_ac
    per_acre_k2o = target_k2o_ha / ha_to_ac

    ferts = kb["fertilizers"]
    dap_p_pct = float(ferts["DAP"]["p2o5_pct"])
    dap_n_pct = float(ferts["DAP"]["n_pct"])
    urea_n_pct = float(ferts["Urea"]["n_pct"])
    sop_k_pct = float(ferts["SOP"]["k2o_pct"])

    # Per-acre fertilizer products (DAP supplies P2O5 + 18% N; Urea supplies remaining N; SOP supplies K2O)
    dap_kg_acre = per_acre_p2o5 / dap_p_pct if per_acre_p2o5 > 0 else 0.0
    n_from_dap_acre = dap_kg_acre * dap_n_pct
    rem_n_acre = max(0.0, per_acre_n - n_from_dap_acre)
    urea_kg_acre = rem_n_acre / urea_n_pct if rem_n_acre > 0 else 0.0
    sop_kg_acre = per_acre_k2o / sop_k_pct if per_acre_k2o > 0 else 0.0

    def _product_summary(key: str, kg_per_acre: float) -> dict[str, Any]:
        total_kg = kg_per_acre * total_acres
        return {
            "product_code": key,
            "name": localize_value(ferts[key]["name"], code),
            "kg_per_acre": round(kg_per_acre, 1),
            "bags_per_acre": round(kg_per_acre / bag_kg, 2),
            "total_kg": round(total_kg, 1),
            "total_bags": round(total_kg / bag_kg, 2),
            "rounded_bags_to_buy": round(total_kg / bag_kg * 2) / 2,  # nearest 0.5 bag
        }

    # Soil pH advisories
    ph_warnings: list[str] = []
    if soil_ph >= float(thresholds["ph"]["high_alkaline_min"]):
        ph_warnings.append(localize_value(kb["advisories"]["high_ph_warning"], code))
    elif soil_ph <= float(thresholds["ph"]["acidic_max"]):
        ph_warnings.append(localize_value(kb["advisories"]["acidic_ph_warning"], code))

    prev_note = localize_value(prev_adj["note"], code)
    split_schedule = localize_value(kb["advisories"]["split_schedule"][sys_key], code)

    return {
        "crop": crop_l,
        "farming_system": sys_key,
        "previous_crop": prev_key,
        "previous_crop_note": prev_note,
        "area_acres": round(total_acres, 2),
        "area_hectares": round(total_hectares, 2),
        "soil_status": {
            "nitrogen": n_status,
            "phosphorus": p_status,
            "potassium": k_status,
            "ph": round(float(soil_ph), 2),
        },
        "nutrients_kg_per_ha": {
            "N": round(target_n_ha, 1),
            "P2O5": round(target_p2o5_ha, 1),
            "K2O": round(target_k2o_ha, 1),
        },
        "nutrients_kg_per_acre": {
            "N": round(per_acre_n, 1),
            "P2O5": round(per_acre_p2o5, 1),
            "K2O": round(per_acre_k2o, 1),
        },
        "fertilizer_products": {
            "DAP": _product_summary("DAP", dap_kg_acre),
            "Urea": _product_summary("Urea", urea_kg_acre),
            "SOP": _product_summary("SOP", sop_kg_acre),
        },
        "split_application_schedule": split_schedule,
        "ph_warnings": ph_warnings,
        "disease_nitrogen_reduction_applied": disease_n_reduction_applied,
        "disease_nitrogen_note": disease_n_note,
        "language": code,
        "is_synthetic_model": False,
        "disclaimer": (
            f"{t('disclaimer_general', code)} "
            + (
                "Confirm exact fertilizer product grade and field quantities on the bag label or with a local agriculture extension officer."
                if code == "en"
                else "کھاد کی قسم اور درست مقدار کی تصدیق تھیلے کے لیبل یا مقامی زرعی توسیعی افسر سے ضرور کروائیں۔"
            )
        ),
    }
