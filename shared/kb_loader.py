"""Knowledge base loaders with caching and bilingual formatting."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from shared.config import (
    CROP_COEFFICIENTS_KB_PATH,
    SOIL_RULES_KB_PATH,
    TREATMENTS_KB_PATH,
)
from shared.i18n import localize_value, normalize_lang


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Knowledge base file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=4)
def load_treatments_kb(path: Path = TREATMENTS_KB_PATH) -> dict[str, Any]:
    """Load the wheat disease treatments knowledge base."""
    return _read_json(path)


@lru_cache(maxsize=4)
def load_crop_coefficients_kb(path: Path = CROP_COEFFICIENTS_KB_PATH) -> dict[str, Any]:
    """Load FAO-56 wheat growth stage and soil texture parameters."""
    return _read_json(path)


@lru_cache(maxsize=4)
def load_soil_rules_kb(path: Path = SOIL_RULES_KB_PATH) -> dict[str, Any]:
    """Load Punjab soil test thresholds and fertilizer conversion rules."""
    return _read_json(path)


def normalize_disease_key(label: str, kb: dict[str, Any] | None = None) -> str:
    """Resolve raw/model disease labels (via aliases) to a canonical KB key."""
    data = kb or load_treatments_kb()
    diseases = data.get("diseases", {})
    if label in diseases:
        return label
    cleaned = label.strip().lower().replace("-", "_")
    aliases = data.get("aliases", {})
    if cleaned in aliases:
        return aliases[cleaned]
    underscored = cleaned.replace(" ", "_")
    if underscored in aliases:
        return aliases[underscored]
    for canonical in diseases:
        if canonical.lower() == underscored:
            return canonical
    return label


def get_disease_treatment(disease_label: str, lang: str = "en") -> dict[str, Any]:
    """Return localized treatment and management advice for a wheat disease."""
    code = normalize_lang(lang)
    kb = load_treatments_kb()
    canonical_key = normalize_disease_key(disease_label, kb)
    entry = kb.get("diseases", {}).get(canonical_key)
    disclaimer = localize_value(kb.get("metadata", {}).get("disclaimer", {}), code)

    if not entry:
        return {
            "disease_key": canonical_key,
            "found": False,
            "needs_expert_review": True,
            "display_name": disease_label,
            "pathogen": "Unknown",
            "severity_risk": "",
            "symptoms": "",
            "cultural_and_preventive": [],
            "treatment_guidance": (
                "No matching entry in knowledge base. Consult a local agriculture officer."
                if code == "en"
                else "نالج بیس میں اس بیماری کا ریکارڈ موجود نہیں۔ مقامی زرعی افسر سے مشورہ کریں۔"
            ),
            "disclaimer": disclaimer,
        }

    return {
        "disease_key": canonical_key,
        "found": True,
        "needs_expert_review": bool(entry.get("needs_expert_review", False)),
        "display_name": localize_value(entry["display_name"], code),
        "pathogen": entry["pathogen"],
        "severity_risk": localize_value(entry["severity_risk"], code),
        "symptoms": localize_value(entry["symptoms"], code),
        "cultural_and_preventive": localize_value(entry["cultural_and_preventive"], code),
        "treatment_guidance": localize_value(entry["treatment_guidance"], code),
        "disclaimer": disclaimer,
    }
