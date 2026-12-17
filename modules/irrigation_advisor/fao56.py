"""Farmer-friendly FAO-56 wheat irrigation advisor with Penman/Hargreaves ET0 & tubewell sizing."""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any

from shared.config import DEFAULT_CROP, SUPPORTED_CROPS
from shared.districts import get_district
from shared.i18n import localize_value, normalize_lang, t
from shared.kb_loader import load_crop_coefficients_kb

SQM_PER_ACRE = 4046.8564224
MM_PER_INCH = 25.4
LITERS_PER_CUSEC_PER_SEC = 28.3168

IRRIGATION_EFFICIENCY: dict[str, tuple[float, dict[str, str]]] = {
    "flood": (
        0.65,
        {"en": "Traditional Basin Flood (~65% eff.)", "ur": "روایتی کھلا پانی (~65% کارکردگی)"},
    ),
    "laser_flood": (
        0.78,
        {"en": "Laser-Leveled Flood (~78% eff.)", "ur": "لیزر لیول کھیت (~78% کارکردگی)"},
    ),
    "furrow": (
        0.75,
        {"en": "Bed / Furrow (~75% eff.)", "ur": "کھیلیوں / بیڈ پر کاشت (~75% کارکردگی)"},
    ),
    "sprinkler": (
        0.85,
        {"en": "Sprinkler (~85% eff.)", "ur": "فوارہ / اسپرنکلر (~85% کارکردگی)"},
    ),
}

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
    das_val = int(days_after_sowing)
    das = max(0, das_val)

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


def _day_et0(day_dict: dict[str, Any], latitude_deg: float) -> tuple[float, str]:
    """Prefer Open-Meteo FAO-56 Penman-Monteith ET0 when provided, else Hargreaves-Samani."""
    if day_dict.get("et0_fao_mm") is not None:
        return max(0.0, float(day_dict["et0_fao_mm"])), "penman-monteith"
    d_str = str(day_dict.get("date") or date.today().isoformat())
    doy = datetime.fromisoformat(d_str).timetuple().tm_yday
    et0 = compute_hargreaves_et0(
        float(day_dict["t_min_c"]), float(day_dict["t_max_c"]), latitude_deg, doy
    )
    return et0, "hargreaves"


def _compute_delivery_metrics(
    recommended_depth_mm: float,
    field_area_acres: float,
    tubewell_lps: float,
    irrigation_method: str,
    has_fungal_disease: bool,
    lodging_risk: bool,
    code: str,
) -> dict[str, Any]:
    """Translate net irrigation depth (mm) into farmer-ready inches, liters & tubewell hours."""
    method_key = (irrigation_method or "flood").strip().lower()
    if method_key not in IRRIGATION_EFFICIENCY:
        method_key = "flood"
    eff, method_names = IRRIGATION_EFFICIENCY[method_key]
    area_ac = max(0.05, float(field_area_acres))
    lps = max(2.0, float(tubewell_lps))

    net_mm = max(0.0, float(recommended_depth_mm))
    gross_mm = round(net_mm / eff, 1) if net_mm > 0 else 0.0
    net_inches = round(net_mm / MM_PER_INCH, 2)
    gross_inches = round(gross_mm / MM_PER_INCH, 2)
    # 1 standard Punjab canal/tubewell wheat watering ("pani") ~ 75 mm (3 inches)
    standard_pani = round(net_mm / 75.0, 2)

    area_sqm = area_ac * SQM_PER_ACRE
    total_cubic_m = round((gross_mm / 1000.0) * area_sqm, 1)
    total_liters = round(total_cubic_m * 1000.0, 0)
    hours_total = round(total_liters / (lps * 3600.0), 2) if gross_mm > 0 else 0.0
    hours_per_acre = round(hours_total / area_ac, 2) if gross_mm > 0 else 0.0

    if net_mm <= 0:
        best_time = (
            "No watering needed right now"
            if code == "en"
            else "اس وقت پانی لگانے کی ضرورت نہیں"
        )
    elif has_fungal_disease:
        best_time = (
            "Morning only (6:00 AM – 10:00 AM) so wet leaves dry quickly and rust does not spread"
            if code == "en"
            else "صرف صبح کے وقت (6 تا 10 بجے) پانی لگائیں تاکہ پتے جلد خشک ہوں اور کنگی/زنگ نہ پھیلے"
        )
    elif lodging_risk:
        best_time = (
            "Calm evening/night ONLY after winds drop below 15 km/h to prevent crop lodging"
            if code == "en"
            else "صرف پرسکون ہوا (15 کلومیٹر/گھنٹہ سے کم) میں ہلکا پانی لگائیں تاکہ گندم نہ گرے"
        )
    else:
        best_time = (
            "Early morning or late afternoon to minimize evaporation losses"
            if code == "en"
            else "صبح سویرے یا شام کے وقت پانی لگائیں تاکہ بخارات سے ضیاع کم ہو"
        )

    return {
        "field_area_acres": round(area_ac, 2),
        "irrigation_method": method_key,
        "irrigation_method_name": localize_value(method_names, code),
        "application_efficiency_pct": int(round(eff * 100)),
        "net_depth_mm": round(net_mm, 1),
        "net_depth_inches": net_inches,
        "gross_depth_mm": gross_mm,
        "gross_depth_inches": gross_inches,
        "standard_pani_fraction": standard_pani,
        "total_water_cubic_m": total_cubic_m,
        "total_water_liters": total_liters,
        "tubewell_lps": round(lps, 1),
        "tubewell_cusec": round(lps / LITERS_PER_CUSEC_PER_SEC, 2),
        "tubewell_hours_total": hours_total,
        "tubewell_hours_per_acre": hours_per_acre,
        "best_time_of_day": best_time,
    }


def _format_hours_hm(hours_val: float, code: str) -> str:
    total_mins = max(0, int(round(hours_val * 60)))
    hrs, mins = divmod(total_mins, 60)
    if code == "ur":
        return f"{hrs} گھنٹے {mins} منٹ" if hrs > 0 else f"{mins} منٹ"
    return f"{hrs} hr {mins} min" if hrs > 0 else f"{mins} min"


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
    field_area_acres: float = 1.0,
    tubewell_lps: float = 28.3,
    irrigation_method: str = "flood",
    past_days: list[dict[str, Any]] | None = None,
    latitude_override: float | None = None,
) -> dict[str, Any]:
    """Run FAO-56 soil water balance and return practical farmer-ready irrigation advice."""
    code = normalize_lang(lang)
    crop_l = (crop or DEFAULT_CROP).strip().lower()
    if crop_l not in SUPPORTED_CROPS:
        raise ValueError(f"Unsupported crop '{crop}'. Supported pilot crops: {SUPPORTED_CROPS}")

    if not forecast_days:
        raise ValueError("forecast_days must contain at least 1 day.")

    district = get_district(district_id)
    lat = float(latitude_override) if latitude_override is not None else district.latitude
    kb = load_crop_coefficients_kb()
    tex_key = soil_texture.strip().lower().replace(" ", "_")
    textures = kb["soil_textures"]
    if tex_key not in textures:
        raise ValueError(f"Unknown soil texture '{soil_texture}'. Options: {list(textures.keys())}")
    tex_info = textures[tex_key]

    stage_info = get_wheat_stage_parameters(days_after_sowing, kb=kb, lang=code)
    taw_mm = float(tex_info["taw_mm_per_m"]) * stage_info["root_depth_m"]
    raw_mm = taw_mm * stage_info["depletion_fraction_p"]

    # Reconstruct initial soil moisture depletion from recent Open-Meteo history if available
    past_rain_total = 0.0
    history_mode = "estimated_from_days"
    if initial_depletion_mm is not None:
        depletion = max(0.0, min(taw_mm, float(initial_depletion_mm)))
        history_mode = "sensor_or_manual_override"
    elif past_days and days_since_last_irrigation > 0:
        history_mode = "open_meteo_past_weather"
        window_n = min(len(past_days), max(1, int(days_since_last_irrigation)))
        recent_slice = past_days[-window_n:]
        unobserved_days = max(0, int(days_since_last_irrigation) - window_n)
        if unobserved_days > 0:
            early_et0, _ = _day_et0(recent_slice[0], lat)
            early_stage = get_wheat_stage_parameters(
                max(0, days_after_sowing - int(days_since_last_irrigation)), kb=kb, lang=code
            )
            depletion = min(taw_mm * 0.85, unobserved_days * max(0.6, early_et0 * early_stage["kc"]) * 0.85)
        else:
            depletion = 0.0

        for idx_back, pday in enumerate(recent_slice):
            day_das = max(0, days_after_sowing - (window_n - idx_back))
            p_stage = get_wheat_stage_parameters(day_das, kb=kb, lang=code)
            p_taw = float(tex_info["taw_mm_per_m"]) * p_stage["root_depth_m"]
            p_et0, _ = _day_et0(pday, lat)
            p_etc = p_et0 * p_stage["kc"]
            p_rain = max(0.0, float(pday.get("rainfall_mm", 0.0)))
            past_rain_total += p_rain
            depletion = max(0.0, min(p_taw, depletion + p_etc - _effective_rainfall(p_rain)))
    else:
        first_day = forecast_days[0]
        et0_0, _ = _day_et0(first_day, lat)
        est_etc = max(1.0, et0_0 * stage_info["kc"])
        depletion = min(taw_mm * 0.92, max(0.0, days_since_last_irrigation * est_etc * 0.85))

    starting_depletion = depletion
    daily_balance: list[dict[str, Any]] = []
    first_trigger_day_idx: int | None = None
    total_rain_mm = 0.0
    total_etc_mm = 0.0
    humidity_vals: list[float] = []
    wind_vals: list[float] = []
    et0_methods_used: set[str] = set()
    mild_humid_days = 0

    for idx, fday in enumerate(forecast_days):
        d_str = str(fday.get("date") or date.today().isoformat())
        day_stage = get_wheat_stage_parameters(days_after_sowing + idx, kb=kb, lang=code)
        et0, et0_method = _day_et0(fday, lat)
        et0_methods_used.add(et0_method)
        etc = et0 * day_stage["kc"]
        rain = max(0.0, float(fday.get("rainfall_mm", 0.0)))
        eff_rain = _effective_rainfall(rain)
        rh = float(fday.get("humidity_pct", 60.0))
        wind_kmh = float(fday["wind_speed_kmh"]) if fday.get("wind_speed_kmh") is not None else 0.0
        t_mean = 0.5 * (float(fday["t_min_c"]) + float(fday["t_max_c"]))

        humidity_vals.append(rh)
        if fday.get("wind_speed_kmh") is not None:
            wind_vals.append(wind_kmh)
        if rh >= 75.0 and 10.0 <= t_mean <= 26.0:
            mild_humid_days += 1

        day_taw = float(tex_info["taw_mm_per_m"]) * day_stage["root_depth_m"]
        day_raw = day_taw * day_stage["depletion_fraction_p"]
        depletion = max(0.0, min(day_taw, depletion + etc - eff_rain))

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
                "wind_speed_kmh": round(wind_kmh, 1) if fday.get("wind_speed_kmh") is not None else None,
                "depletion_mm": round(depletion, 1),
                "raw_threshold_mm": round(day_raw, 1),
                "taw_mm": round(day_taw, 1),
            }
        )

    # Critical Punjab stage alert
    critical_alert: str | None = None
    critical_stage_id: str | None = None
    in_maturity_cutoff = False
    for cst in kb["critical_stages_punjab"]:
        if cst["das_min"] <= days_after_sowing <= cst["das_max"]:
            critical_alert = localize_value(cst["message"], code)
            critical_stage_id = cst["id"]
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

    # Lodging wind warning during grain filling / soft dough (98–128 DAS)
    peak_wind_kmh = max(wind_vals) if wind_vals else 0.0
    lodging_risk = (98 <= days_after_sowing <= 128) and peak_wind_kmh >= 22.0
    lodging_warning: str | None = None
    if lodging_risk:
        lodging_warning = (
            f"Lodging Alert: Gusty winds up to {peak_wind_kmh:.0f} km/h are forecast while wheat is in heading/grain filling ({days_after_sowing} DAS). Irrigating just before high wind can lodge (flatten) tall wheat; wait for calm conditions."
            if code == "en"
            else f"فصل گرنے کا خطرہ: گندم اس وقت سٹہ/دانہ بننے کے مرحلے میں ہے اور {peak_wind_kmh:.0f} کلومیٹر/گھنٹہ تک تیز ہوا متوقع ہے۔ تیز ہوا سے پہلے پانی لگانے سے فصل گر سکتی ہے، پرسکون موسم کا انتظار کریں۔"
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
            f"Irrigate Now (~{recommended_depth_mm:.0f} mm / {recommended_depth_mm / MM_PER_INCH:.1f} in)"
            if code == "en"
            else f"فوری آبپاشی کریں (~{recommended_depth_mm:.0f} ملی میٹر / {recommended_depth_mm / MM_PER_INCH:.1f} انچ)"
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
        effective_idx = first_trigger_day_idx
        if (
            has_fungal_disease
            and effective_idx == 0
            and critical_stage_id not in ("cri", "booting_flowering")
            and len(daily_balance) > 1
        ):
            effective_idx = 1
        trigger_date = daily_balance[effective_idx]["date"]
        action_code = "schedule_soon"
        recommended_depth_mm = float(tex_info["default_irrigation_depth_mm"])
        if effective_idx == 0:
            headline = (
                f"Irrigate Today ({trigger_date}) — ~{recommended_depth_mm:.0f} mm"
                if code == "en"
                else f"آج آبپاشی کریں ({trigger_date}) — ~{recommended_depth_mm:.0f} ملی میٹر"
            )
        else:
            headline = (
                f"Plan Irrigation in {effective_idx} day(s) ({trigger_date})"
                if code == "en"
                else f"{effective_idx} دن بعد آبپاشی کی تیاری کریں ({trigger_date})"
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

    delivery = _compute_delivery_metrics(
        recommended_depth_mm=recommended_depth_mm,
        field_area_acres=field_area_acres,
        tubewell_lps=tubewell_lps,
        irrigation_method=irrigation_method,
        has_fungal_disease=has_fungal_disease,
        lodging_risk=lodging_risk,
        code=code,
    )

    # Plain-language 3-point farmer checklist
    farmer_checklist: list[str]
    if recommended_depth_mm > 0:
        runtime_str = _format_hours_hm(delivery["tubewell_hours_total"], code)
        per_acre_str = _format_hours_hm(delivery["tubewell_hours_per_acre"], code)
        if code == "ur":
            farmer_checklist = [
                f"کتنا پانی: کھیت میں تقریباً {delivery['net_depth_inches']:.1f} انچ ({recommended_depth_mm:.0f} ملی میٹر، یعنی معیاری 3 انچ پانی کا {delivery['standard_pani_fraction']:.2f} حصہ) دیں۔",
                f"ٹیوب ویل کا وقت: {delivery['field_area_acres']} ایکڑ ({delivery['irrigation_method_name']}) کے لیے {delivery['tubewell_cusec']} کیوسک ٹیوب ویل تقریباً {runtime_str} چلائیں ({per_acre_str} فی ایکڑ)۔",
                f"بہترین وقت: {delivery['best_time_of_day']}۔",
            ]
        else:
            farmer_checklist = [
                f"Water depth: Apply ~{delivery['net_depth_inches']:.1f} inches ({recommended_depth_mm:.0f} mm net; {delivery['standard_pani_fraction']:.2f}x of a standard 3-inch Punjab pani).",
                f"Tubewell runtime: For {delivery['field_area_acres']} acres ({delivery['irrigation_method_name']}), run a {delivery['tubewell_cusec']} cusec ({delivery['tubewell_lps']:.0f} L/s) tubewell for ~{runtime_str} total ({per_acre_str}/acre).",
                f"Best timing: {delivery['best_time_of_day']}.",
            ]
    else:
        if code == "ur":
            farmer_checklist = [
                f"پانی ابھی نہ لگائیں: {headline}۔",
                f"حالیہ/متوقع بارش: پچھلے دنوں میں {past_rain_total:.1f} ملی میٹر اور اگلے 7 دن میں {total_rain_mm:.1f} ملی میٹر بارش ریکارڈ/متوقع ہے۔",
                "بارش یا کٹائی سے قبل زمین کی نمی دوبارہ چیک کریں۔",
            ]
        else:
            farmer_checklist = [
                f"Hold watering: {headline}.",
                f"Rainfall credit: {past_rain_total:.1f} mm recent past rain accounted + {total_rain_mm:.1f} mm forecast rain ahead.",
                "Re-run after 3–4 days or after any rain event to verify field moisture.",
            ]

    et0_source = (
        "Open-Meteo FAO-56 Penman-Monteith"
        if "penman-monteith" in et0_methods_used
        else "Hargreaves-Samani (Temp + Latitude)"
    )

    return {
        "crop": crop_l,
        "district_id": district.id,
        "district_name": district.display_name(code),
        "forecast_source": forecast_source,
        "et0_method": et0_source,
        "history_mode": history_mode,
        "past_rain_mm": round(past_rain_total, 1),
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
        "lodging_risk": lodging_risk,
        "lodging_warning": lodging_warning,
        "delivery": delivery,
        "farmer_checklist": farmer_checklist,
        "daily_balance": daily_balance,
        "language": code,
        "is_synthetic_model": False,
        "disclaimer": t("disclaimer_general", code),
    }
