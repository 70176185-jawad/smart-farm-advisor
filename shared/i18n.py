"""Bilingual (English / Urdu) localization helpers and UI/API message strings."""

from __future__ import annotations

from typing import Any

from shared.config import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES

TRANSLATIONS: dict[str, dict[str, str]] = {
    "app_title": {
        "en": "Smart Farm Advisor — Punjab Wheat",
        "ur": "اسمارٹ فارم ایڈوائزر — پنجاب گندم",
    },
    "app_subtitle": {
        "en": "AI & Agronomic Decision Support for Wheat Farmers in Punjab, Pakistan",
        "ur": "پنجاب، پاکستان کے گندم کے کاشتکاروں کے لیے مصنوعی ذہانت اور زرعی رہنمائی",
    },
    "language_label": {
        "en": "Language / زبان",
        "ur": "زبان / Language",
    },
    "district_label": {
        "en": "Punjab District",
        "ur": "ضلع پنجاب",
    },
    "nav_disease": {
        "en": "1. Leaf Disease Detection",
        "ur": "1. پتوں کی بیماری کی تشخیص",
    },
    "nav_yield": {
        "en": "2. Wheat Yield Prediction",
        "ur": "2. گندم کی پیداوار کا اندازہ",
    },
    "nav_irrigation": {
        "en": "3. FAO-56 Irrigation Advisor",
        "ur": "3. آبپاشی کی رہنمائی (FAO-56)",
    },
    "nav_fertilizer": {
        "en": "4. Soil-Test Fertilizer Plan",
        "ur": "4. زمین کے ٹیسٹ کے مطابق کھاد کا منصوبہ",
    },
    "low_confidence_fallback": {
        "en": "Not sure, consult an expert. Model confidence ({confidence:.0%}) is below the {threshold:.0%} reliability threshold. Please retake a clear, well-lit close-up photo of the wheat leaf or contact a local agriculture officer.",
        "ur": "یقین نہیں ہے، براہ کرم زرعی ماہر سے مشورہ کریں۔ ماڈل کا اعتماد ({confidence:.0%}) مطلوبہ حد ({threshold:.0%}) سے کم ہے۔ براہ کرم گندم کے پتے کی واضح اور روشن قریبی تصویر دوبارہ لیں یا مقامی زرعی افسر سے رابطہ کریں۔",
    },
    "synthetic_data_warning": {
        "en": "SYNTHETIC DATA NOTICE: The active dataset/model uses synthetic sample data for demonstration only. Do not treat synthetic accuracy/error metrics as real-world field performance.",
        "ur": "مصنوعی ڈیٹا کی اطلاع: موجودہ ماڈل یا ڈیٹا صرف آزمائشی مقاصد کے لیے مصنوعی نمونہ ڈیٹا پر مبنی ہے۔ ان نتائج یا اعداد و شمار کو حقیقی کھیت کی کارکردگی نہ سمجھیں۔",
    },
    "real_data_badge": {
        "en": "Real Dataset Active",
        "ur": "حقیقی ڈیٹا سیٹ فعال ہے",
    },
    "synthetic_data_badge": {
        "en": "Synthetic Sample Data (Demo Only)",
        "ur": "مصنوعی نمونہ ڈیٹا (صرف آزمائش کے لیے)",
    },
    "unit_tonnes_ha": {
        "en": "tonnes/ha",
        "ur": "ٹن فی ہیکٹر",
    },
    "unit_maunds_acre": {
        "en": "maunds/acre",
        "ur": "من فی ایکڑ",
    },
    "disclaimer_general": {
        "en": "Student AI advisory prototype. Always verify recommendations with local Punjab Agriculture Extension experts.",
        "ur": "یہ طلبہ کا تعلیمی AI نظام ہے۔ حتمی فیصلے سے پہلے مقامی محکمہ زراعت پنجاب کے ماہرین سے تصدیق ضرور کریں۔",
    },
}


def normalize_lang(lang: str | None) -> str:
    """Return a validated language code ('en' or 'ur'), defaulting to 'en'."""
    if not lang:
        return DEFAULT_LANGUAGE
    cleaned = lang.strip().lower()
    if cleaned in SUPPORTED_LANGUAGES:
        return cleaned
    return "en"


def t(key: str, lang: str | None = "en", **kwargs: Any) -> str:
    """Translate a message key into English ('en') or Urdu ('ur')."""
    code = normalize_lang(lang)
    entry = TRANSLATIONS.get(key)
    if not entry:
        return key
    template = entry.get(code) or entry.get("en") or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
    return template


def localize_value(value: Any, lang: str | None = "en") -> Any:
    """Extract the localized string/list from a {'en': ..., 'ur': ...} mapping."""
    if isinstance(value, dict) and ("en" in value or "ur" in value):
        code = normalize_lang(lang)
        return value.get(code, value.get("en"))
    return value
