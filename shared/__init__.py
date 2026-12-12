"""Shared data layer package for Smart Farm Advisor."""

from shared.config import (
    DEFAULT_LANGUAGE,
    DISEASE_CONFIDENCE_THRESHOLD,
    PROJECT_ROOT,
    SUPPORTED_LANGUAGES,
    TONNES_PER_HA_TO_MAUNDS_PER_ACRE,
    ensure_project_dirs,
)
from shared.data_resolver import (
    DatasetSource,
    resolve_disease_dataset_dir,
    resolve_yield_dataset_path,
)
from shared.districts import PUNJAB_DISTRICTS, PunjabDistrict, get_district, list_districts
from shared.i18n import localize_value, normalize_lang, t
from shared.kb_loader import (
    get_disease_treatment,
    load_crop_coefficients_kb,
    load_soil_rules_kb,
    load_treatments_kb,
    normalize_disease_key,
)

__all__ = [
    "DEFAULT_LANGUAGE",
    "DISEASE_CONFIDENCE_THRESHOLD",
    "PROJECT_ROOT",
    "SUPPORTED_LANGUAGES",
    "TONNES_PER_HA_TO_MAUNDS_PER_ACRE",
    "ensure_project_dirs",
    "DatasetSource",
    "resolve_disease_dataset_dir",
    "resolve_yield_dataset_path",
    "PUNJAB_DISTRICTS",
    "PunjabDistrict",
    "get_district",
    "list_districts",
    "localize_value",
    "normalize_lang",
    "t",
    "get_disease_treatment",
    "load_crop_coefficients_kb",
    "load_soil_rules_kb",
    "load_treatments_kb",
    "normalize_disease_key",
]
