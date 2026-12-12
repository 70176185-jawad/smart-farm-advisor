"""Rule-based FAO-56 irrigation advisor with cross-module disease and stress links."""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any

from shared.config import DEFAULT_CROP, SUPPORTED_CROPS
from shared.districts import get_district
from shared.i18n import localize_value, normalize_lang, t
from shared.kb_loader import load_crop_coefficients_kb

FUNGAL_DISEASE_CLASSES: set[str] = {
    "Yellow Rust",
    "Yellow_Rust",
    "Brown Rust",
    "Brown_Rust",
    "Black Rust",
    "Stem_Rust",
    "Blast",
    "Wheat_Blast",
    "Mildew",
    "Powdery_Mildew",
    "Septoria",
    "Septoria_Leaf_Blotch",
    "Smut",
    "Loose_Smut",
    "Leaf Blight",
    "Leaf_Blight",
    "Tan spot",
    "Tan_Spot",
    "Fusarium Head Blight",
    "Fusarium_Head_Blight",
    "Common Root Rot",
    "Common_Root_Rot",
}


def compute_extraterrestrial_radiation_ra(latitude_deg: float, day_of_year: int) -> float:
    """FAO-56 Equations 21–25: daily extraterrestrial radiation Ra (MJ m^-2 day^-1)."""
    lat_rad = math.radians(latitude_deg)
    dr = 1.0 + 0.033 * math.cos(2.0 * math.pi * day_of_year / 365.0)
    delta = 0.409 * math.sin(2.0 * math.pi * day_of_year / 365.0 - 1.39)
    arg = max(-1.0, min(1.0, -math.tan(lat_rad) * math.tan(delta)))
    omega_s = math.acos(arg)
    g_sc = 0.0820
    ra = (
        (24.0 * 60.0 / math.pi)
        * g_sc
        * dr
        * (
            omega_s * math.sin(lat_rad) * math.sin(delta)
            + math.cos(lat_rad) * math.cos(delta) * math.sin(omega_s)
        )
    )
    return max(0.0, ra)


def compute_hargreaves_et0(
    t_min_c: float,
    t_max_c: float,
    latitude_deg: float,
    day_of_year: int,
) -> float:
    """FAO-56 Eq. 52 Hargreaves-Samani reference evapotranspiration ET0 (mm/day)."""
    t_max = max(t_min_c, t_max_c)
    t_mean = 0.5 * (t_min_c + t_max)
    ra = compute_extraterrestrial_radiation_ra(latitude_deg, day_of_year)
    ra_mm = 0.408 * ra
    temp_range = max(0.0, t_max - t_min_c)
    et0 = 0.0023 * (t_mean + 17.8) * math.sqrt(temp_range) * ra_mm
    return max(0.0, et0)


def get_wheat_stage_parameters(
    days_after_sowing: int,
    kb: dict[str, Any] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Interpolate FAO-56 Kc, rooting depth Zr (m), and depletion fraction p for DAS."""
    data = kb or load_crop_coefficients_kb()
    stages = data["growth_stages"]
    das = max(0, int(das_val := days_after_sowing))

    chosen = stages[-1]
    for st in stages:
        if st["start_day"] <= das <= st["end_day"]:
            chosen = st
            break

    span = max(1, chosen["end_day"] - chosen["start_day"])
    frac = max(0.0, min(1.0, (das - chosen["start_day"]) / span))
    kc = chosen["kc_start"] + frac * (chosen["kc_end"] - chosen["kc_start"])
    zr = chosen["root_depth_start_m"] + frac * (
        chosen["root_depth_end_m"] - chosen["root_depth_start_m"]
    )
    return {
        "stage_id": chosen["id"],
        "stage_name": localize_value(chosen["name"], lang),
        "days_after_sowing": das_val,
        "kc": round(kc, 3),
        "root_depth_m": round(zr, 3),
        "depletion_fraction_p": float(chosen["depletion_fraction_p"]),
    }


def _effective_rainfall(rain_mm: float) -> float:
    if rain_mm <= 2.0:
        return 0.0
    return 0.80 * rain_mm


def advise_irrigation(
    district_id: str,
    days_after_sowing: int,
    soil_texture: str,
    forecast_days: list[dict[str, Any]],
    days_since_last_irrigation: int = 14,
    initial_depletion_mm: float | None = None,
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    forecast_source: str = "manual",
    lang: str = "en",
) -> dict[str, Any]:
    """Run FAO-56 7-day soil water balance and return bilingual irrigation advice."""
    code = normalize_lang(lang)
    crop_l = (crop or DEFAULT_CROP).strip().lower()
    if crop_l not in SUPPORTED_CROPS:
        raise ValueError(f"Unsupported crop '{crop}'. Supported pilot crops: {SUPPORTED_CROPS}")

    if not forecast_days:
        raise ValueError("forecast_days must contain at least 1 day.")

    district = get_district(district_id)
    kb = load_crop_coefficients_kb()
    tex_key = soil_texture.strip().lower().replace(" ", "_")
    textures = kb["soil_textures"]
    if tex_key not in textures:
        raise ValueError(f"Unknown soil texture '{soil_texture}'. Options: {list(textures.keys())}")
    tex_info = textures[tex_key]

    stage_info = get_wheat_stage_parameters(days_after_sowing, kb=kb, lang=code)
    taw_mm = float(tex_info["taw_mm_per_m"]) * stage_info["root_depth_m"]
    raw_mm = taw_mm * stage_info["depletion_fraction_p"]

    # Estimate initial depletion if user did not provide exact sensor/tensiometer depletion
    if initial_depletion_mm is None:
        first_day = forecast_days[0]
        doy0 = datetime.fromisoformat(str(first_day["date"])).timetuple().tm_yday
        et0_0 = compute_hargreaves_et0(
            float(first_day["t_min_c"]), float(first_day["t_max_c"]), district.latitude, doy0
        )
        est_etc = max(1.0, et0_0 * stage_info["kc"])
        depletion = min(taw_mm * 0.92, max(0.0, days_since_last_irrigation * est_etc * 0.85))
    else:
        depletion = max(0.0, min(taw_mm, float(initial_depletion_mm)))

    starting_depletion = depletion
    daily_balance: list[dict[str, Any]] = []
    first_trigger_day_idx: int | None = None
    total_rain_mm = 0.0
    total_etc_mm = 0.0
    humidity_vals: list[float] = []
    mild_humid_days = 0

    for idx, fday in enumerate(forecast_days):
        d_str = str(fday.get("date") or date.today().isoformat())
        doy = datetime.fromisoformat(d_str).timetuple().tm_yday
        day_stage = get_wheat_stage_parameters(days_after_sowing + idx, kb=kb, lang=code)
        et0 = compute_hargreaves_et0(
            float(fday["t_min_c"]), float(fday["t_max_c"]), district.latitude, doy
        )
        etc = et0 * day_stage["kc"]
        rain = max(0.0, float(fday.get("rainfall_mm", 0.0)))
        eff_rain = _effective_rainfall(rain)
        rh = float(fday.get("humidity_pct", 60.0))
        t_mean = 0.5 * (float(fday["t_min_c"]) + float(fday["t_max_c"]))

        humidity_vals.append(rh)
        if rh >= 75.0 and 10.0 <= t_mean <= 26.0:
            mild_humid_days += 1

        depletion = max(0.0, min(taw_mm, depletion + etc - eff_rain))
        day_taw = float(tex_info["taw_mm_per_m"]) * day_stage["root_depth_m"]
        day_raw = day_taw * day_stage["depletion_fraction_p"]

        if first_trigger_day_idx is None and depletion >= day_raw:
            first_trigger_day_idx = idx

        total_rain_mm += rain
        total_etc_mm += etc
        daily_balance.append(
            {
                "date": d_str,
                "das": days_after_sowing + idx,
                "kc": day_stage["kc"],
                "et0_mm": round(et0, 2),
                "etc_mm": round(etc, 2),
                "rainfall_mm": round(rain, 1),
                "effective_rain_mm": round(eff_rain, 1),
                "humidity_pct": round(rh, 1),
                "depletion_mm": round(depletion, 1),
                "raw_threshold_mm": round(day_raw, 1),
                "taw_mm": round(day_taw, 1),
            }
        )

    # Critical Punjab stage alert
    critical_alert: str | None = None
    in_maturity_cutoff = False
    for cst in kb["critical_stages_punjab"]:
        if cst["das_min"] <= days_after_sowing <= cst["das_max"]:
            critical_alert = localize_value(cst["message"], code)
            if cst["id"] == "maturity_cutoff":
                in_maturity_cutoff = True
            break

    # Cross-module feedback 1: high humidity -> disease risk warning
    avg_rh = sum(humidity_vals) / len(humidity_vals)
    max_rh = max(humidity_vals)
    high_humidity_risk = avg_rh >= 75.0 or mild_humid_days >= 2 or max_rh >= 85.0
    disease_risk_warning: str | None = None
    if high_humidity_risk:
        disease_risk_warning = (
            f"High forecast humidity (avg {avg_rh:.0f}%, peak {max_rh:.0f}%) raises Yellow/Brown Rust and foliar blight risk. Inspect upper leaves early and use the Disease Detection module if spots appear."
            if code == "en"
            else f"موسمی پیشگوئی میں زیادہ نمی (اوسط {avg_rh:.0f}%، زیادہ سے زیادہ {max_rh:.0f}%) کی وجہ سے پیلے/بھورے زنگ اور پتوں کے جھلساؤ کا خطرہ بڑھ گیا ہے۔ پتوں کا معائنہ کریں۔"
        )

    # Determine water stress level (shared with Yield module)
    stress_ratio = starting_depletion / max(raw_mm, 1.0)
    if stress_ratio >= 1.35:
        water_stress_level = "severe"
    elif stress_ratio >= 1.10:
        water_stress_level = "high"
    elif stress_ratio >= 0.90:
        water_stress_level = "moderate"
    else:
        water_stress_level = "none"

    # Cross-module feedback 2: detected disease adjusts irrigation advice
    has_fungal_disease = bool(detected_disease and detected_disease in FUNGAL_DISEASE_CLASSES)
    disease_irrigation_note: str | None = None
    if has_fungal_disease:
        disease_irrigation_note = (
            f"Active fungal disease ({detected_disease}) detected: avoid over-irrigation and irrigate only in the morning so leaf surfaces dry quickly; delay non-urgent watering if depletion is still below RAW."
            if code == "en"
            else f"پھپھوندی کی بیماری ({detected_disease}) کی موجودگی میں زیادہ آبپاشی سے گریز کریں اور صرف صبح کے وقت پانی لگائیں تاکہ پتے جلد خشک ہوں۔"
        )

    # Final irrigation decision
    near_term_rain_mm = sum(d["rainfall_mm"] for d in daily_balance[:3])
    if in_maturity_cutoff:
        action_code = "stop_maturity"
        recommended_depth_mm = 0.0
        headline = (
            "Stop Irrigation — Crop Near Maturity"
            if code == "en"
            else "آبپاشی روک دیں — فصل پکنے کے قریب ہے"
        )
        explanation = (
            "Wheat is past 128 DAS. Withholding irrigation helps uniform grain drying and prevents lodging."
            if code == "en"
            else "گندم بوائی کے 128 دن سے آگے ہے؛ اب پانی بند کرنے سے دانہ یکساں پکے گا اور فصل گرنے سے بچے گی۔"
        )
    elif starting_depletion >= raw_mm and near_term_rain_mm < 15.0:
        action_code = "irrigate_now"
        recommended_depth_mm = round(
            min(float(tex_info["default_irrigation_depth_mm"]), max(35.0, starting_depletion * 1.05)),
            0,
        )
        headline = (
            f"Irrigate Now (~{recommended_depth_mm:.0f} mm)"
            if code == "en"
            else f"فوری آبپاشی کریں (~{recommended_depth_mm:.0f} ملی میٹر)"
        )
        explanation = (
            f"Soil moisture depletion ({starting_depletion:.1f} mm) has reached or exceeded Readily Available Water ({raw_mm:.1f} mm) with minimal rain ahead."
            if code == "en"
            else f"زمین میں نمی کی کمی ({starting_depletion:.1f} ملی میٹر) قابلِ دستیاب حد ({raw_mm:.1f} ملی میٹر) تک پہنچ چکی ہے اور قریب میں خاطر خواہ بارش متوقع نہیں۔"
        )
    elif starting_depletion >= raw_mm and near_term_rain_mm >= 15.0:
        action_code = "delay_rain"
        recommended_depth_mm = 0.0
        headline = (
            "Delay Irrigation — Significant Rain Forecast"
            if code == "en"
            else "آبپاشی مؤخر کریں — بارش متوقع ہے"
        )
        explanation = (
            f"{near_term_rain_mm:.1f} mm of rain is forecast in the next 3 days. Re-check moisture after rainfall before irrigating."
            if code == "en"
            else f"اگلے 3 دنوں میں {near_term_rain_mm:.1f} ملی میٹر بارش متوقع ہے۔ بارش کے بعد دوبارہ جائزہ لیں۔"
        )
    elif first_trigger_day_idx is not None:
        # If fungal disease is present and depletion is borderline, nudge 1 day later unless critical
        trigger_date = daily_balance[first_trigger_day_idx]["date"]
        action_code = "schedule_soon"
        recommended_depth_mm = float(tex_info["default_irrigation_depth_mm"])
        headline = (
            f"Plan Irrigation in {first_trigger_day_idx} day(s) ({trigger_date})"
            if code == "en"
            else f"{first_trigger_day_idx} دن بعد آبپاشی کی تیاری کریں ({trigger_date})"
        )
        explanation = (
            f"Soil moisture is currently adequate ({starting_depletion:.1f}/{raw_mm:.1f} mm RAW), projected to reach trigger threshold on {trigger_date}."
            if code == "en"
            else f"زمین میں فی الحال مناسب نمی موجود ہے ({starting_depletion:.1f}/{raw_mm:.1f} ملی میٹر)، اور {trigger_date} کو پانی کی ضرورت متوقع ہے۔"
        )
    else:
        action_code = "no_irrigation_needed"
        recommended_depth_mm = 0.0
        headline = (
            "No Irrigation Needed in Next 7 Days"
            if code == "en"
            else "اگلے 7 دنوں میں آبپاشی کی ضرورت نہیں"
        )
        explanation = (
            f"Forecast rainfall ({total_rain_mm:.1f} mm) and current soil reserve keep depletion below the {raw_mm:.1f} mm RAW threshold."
            if code == "en"
            else f"متوقع بارش ({total_rain_mm:.1f} ملی میٹر) اور زمین کی نمی اگلے 7 دن کے لیے کافی ہے۔"
        )

    return {
        "crop": crop_l,
        "district_id": district.id,
        "district_name": district.display_name(code),
        "forecast_source": forecast_source,
        "soil_texture": tex_key,
        "soil_texture_name": localize_value(tex_info["display_name"], code),
        "growth_stage": stage_info,
        "action_code": action_code,
        "headline": headline,
        "explanation": explanation,
        "recommended_depth_mm": recommended_depth_mm,
        "starting_depletion_mm": round(starting_depletion, 1),
        "raw_threshold_mm": round(raw_mm, 1),
        "taw_mm": round(taw_mm, 1),
        "forecast_total_rain_mm": round(total_rain_mm, 1),
        "forecast_total_etc_mm": round(total_etc_mm, 1),
        "water_stress_level": water_stress_level,
        "critical_stage_alert": critical_alert,
        "high_humidity_disease_risk": high_humidity_risk,
        "disease_risk_warning": disease_risk_warning,
        "disease_irrigation_note": disease_irrigation_note,
        "daily_balance": daily_balance,
        "language": code,
        "is_synthetic_model": False,
        "disclaimer": t("disclaimer_general", code),
    }
