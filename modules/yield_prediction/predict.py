"""Yield prediction inference with cross-module disease and water-stress adjustments."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from shared.config import (
    DEFAULT_CROP,
    TONNES_PER_HA_TO_MAUNDS_PER_ACRE,
    YIELD_DISTRICT_STATS_PATH,
    YIELD_METADATA_PATH,
    YIELD_MODEL_PATH,
)
from shared.i18n import normalize_lang, t

# Yield reduction penalties when active disease is detected (general agronomic estimates)
HIGH_SEVERITY_DISEASES: set[str] = {
    "Yellow Rust",
    "Yellow_Rust",
    "Black Rust",
    "Stem_Rust",
    "Blast",
    "Wheat_Blast",
    "Fusarium Head Blight",
    "Fusarium_Head_Blight",
}
MODERATE_SEVERITY_DISEASES: set[str] = {
    "Brown Rust",
    "Brown_Rust",
    "Septoria",
    "Septoria_Leaf_Blotch",
    "Smut",
    "Loose_Smut",
    "Common Root Rot",
    "Common_Root_Rot",
}


@lru_cache(maxsize=2)
def _load_yield_bundle(model_path_str: str, stats_path_str: str) -> dict[str, Any]:
    m_path = Path(model_path_str)
    s_path = Path(stats_path_str)
    if not m_path.is_file():
        raise FileNotFoundError(
            f"Yield model not found at {m_path}. Run 'python -m modules.yield_prediction.train' first."
        )
    bundle = joblib.load(m_path)
    stats = json.loads(s_path.read_text(encoding="utf-8")) if s_path.is_file() else {}
    bundle["district_stats"] = stats
    return bundle


def clear_yield_cache() -> None:
    """Clear cached yield model bundle."""
    _load_yield_bundle.cache_clear()


def _resolve_district_stats(district: str, stats: dict[str, dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    if district in stats:
        return district, stats[district]
    low = district.strip().lower().replace("_", " ")
    for key, val in stats.items():
        if key.lower() == low:
            return key, val
    # Fallback to median stats if an unseen district name is passed
    if stats:
        areas = [v["latest_area_thousand_acres"] for v in stats.values()]
        yields = [v["latest_yield_t_ha"] for v in stats.values()]
        return district, {
            "latest_year_start": 2024,
            "latest_area_thousand_acres": float(sorted(areas)[len(areas) // 2]),
            "latest_yield_t_ha": float(sorted(yields)[len(yields) // 2]),
            "rolling3_yield_t_ha": float(sorted(yields)[len(yields) // 2]),
        }
    return district, {
        "latest_year_start": 2024,
        "latest_area_thousand_acres": 350.0,
        "latest_yield_t_ha": 3.0,
        "rolling3_yield_t_ha": 2.9,
    }


def predict_yield(
    district: str,
    area_thousand_acres: float | None = None,
    year_start: int = 2025,
    lag1_yield_t_ha: float | None = None,
    rolling3_yield_t_ha: float | None = None,
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    disease_confidence: float | None = None,
    water_stress_level: str | None = None,
    lang: str = "en",
    model_path: Path = YIELD_MODEL_PATH,
    district_stats_path: Path = YIELD_DISTRICT_STATS_PATH,
    metadata_path: Path = YIELD_METADATA_PATH,
) -> dict[str, Any]:
    """Predict wheat yield (t/ha and maunds/acre) with disease & water-stress feedback."""
    code = normalize_lang(lang)
    bundle = _load_yield_bundle(str(model_path.resolve()), str(district_stats_path.resolve()))
    pipe = bundle["pipeline"]
    is_synthetic = bool(bundle.get("is_synthetic", False))

    canonical_district, d_stats = _resolve_district_stats(district, bundle["district_stats"])
    latest_area = float(d_stats.get("latest_area_thousand_acres", 350.0))
    area_val = float(area_thousand_acres if area_thousand_acres is not None else latest_area)
    area_change_val = (
        (area_val - latest_area) / latest_area
        if area_thousand_acres is not None and latest_area > 0
        else float(d_stats.get("latest_area_change_pct", 0.0))
    )
    lag1_val = float(lag1_yield_t_ha if lag1_yield_t_ha is not None else d_stats["latest_yield_t_ha"])
    lag2_val = float(d_stats.get("lag2_yield_t_ha", lag1_val))
    roll3_val = float(rolling3_yield_t_ha if rolling3_yield_t_ha is not None else d_stats["rolling3_yield_t_ha"])
    dist_mean_val = float(d_stats.get("district_mean_yield_t_ha", roll3_val))

    row_df = pd.DataFrame(
        [
            {
                "district": canonical_district,
                "year_start": int(year_start),
                "year_trend": int(year_start) - 2000,
                "area_thousand_acres": area_val,
                "area_change_pct": area_change_val,
                "lag1_yield_t_ha": lag1_val,
                "lag2_yield_t_ha": lag2_val,
                "rolling3_yield_t_ha": roll3_val,
                "district_mean_yield_t_ha": dist_mean_val,
            }
        ]
    )
    raw_pred = float(pipe.predict(row_df)[0])
    if bundle.get("target_mode") == "delta":
        base_yield_t_ha = max(0.3, lag1_val + raw_pred)
    else:
        base_yield_t_ha = max(0.3, raw_pred)

    adjustments: list[dict[str, Any]] = []
    combined_multiplier = 1.0

    # Cross-module feedback 1: detected disease lowers yield forecast
    if detected_disease and detected_disease not in ("Healthy", "Uncertain"):
        if detected_disease in HIGH_SEVERITY_DISEASES:
            pct_loss = 0.18
        elif detected_disease in MODERATE_SEVERITY_DISEASES:
            pct_loss = 0.12
        else:
            pct_loss = 0.08
        # Scale slightly if low-moderate confidence provided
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

    # Cross-module feedback 2: water stress lowers yield forecast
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

    adjusted_t_ha = max(0.25, base_yield_t_ha * combined_multiplier)
    base_maunds = base_yield_t_ha * TONNES_PER_HA_TO_MAUNDS_PER_ACRE
    adjusted_maunds = adjusted_t_ha * TONNES_PER_HA_TO_MAUNDS_PER_ACRE

    meta = (
        json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata_path.is_file()
        else {}
    )

    return {
        "crop": crop,
        "district": canonical_district,
        "year_start": int(year_start),
        "inputs_used": {
            "area_thousand_acres": round(area_val, 2),
            "lag1_yield_t_ha": round(lag1_val, 4),
            "rolling3_yield_t_ha": round(roll3_val, 4),
        },
        "base_yield_t_ha": round(base_yield_t_ha, 3),
        "base_yield_maunds_acre": round(base_maunds, 2),
        "adjusted_yield_t_ha": round(adjusted_t_ha, 3),
        "adjusted_yield_maunds_acre": round(adjusted_maunds, 2),
        "adjustments": adjustments,
        "model_used": bundle.get("model_name"),
        "model_metrics": meta.get("best_metrics"),
        "language": code,
        "is_synthetic_model": is_synthetic,
        "source_type": bundle.get("source_type", "real"),
        "synthetic_warning": t("synthetic_data_warning", code) if is_synthetic else None,
        "disclaimer": t("disclaimer_general", code),
    }
