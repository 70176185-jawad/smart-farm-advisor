"""Central configuration, filesystem paths, and domain constants for Smart Farm Advisor."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent


def _load_dotenv(dotenv_path: Path) -> None:
    """Populate os.environ from a local .env file without overriding existing env vars."""
    if not dotenv_path.is_file():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, val)


_load_dotenv(PROJECT_ROOT / ".env")

CACHE_DIR: Path = PROJECT_ROOT / ".cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
(CACHE_DIR / "matplotlib").mkdir(parents=True, exist_ok=True)
(CACHE_DIR / "torch").mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(CACHE_DIR / "matplotlib"))
os.environ.setdefault("TORCH_HOME", str(CACHE_DIR / "torch"))

DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
RAW_DISEASE_DIR: Path = Path(
    os.getenv("REAL_DISEASE_DATA_DIR", str(RAW_DATA_DIR / "disease_images"))
)
RAW_YIELD_DIR: Path = RAW_DATA_DIR / "yield_data"
RAW_YIELD_CSV_OVERRIDE: str | None = os.getenv("REAL_YIELD_CSV_PATH") or None

SAMPLE_DATA_DIR: Path = DATA_DIR / "sample"
SAMPLE_DISEASE_DIR: Path = SAMPLE_DATA_DIR / "disease_images_synthetic"
SAMPLE_YIELD_CSV: Path = SAMPLE_DATA_DIR / "wheat_yield_synthetic.csv"

KNOWLEDGE_BASE_DIR: Path = DATA_DIR / "knowledge_base"
TREATMENTS_KB_PATH: Path = KNOWLEDGE_BASE_DIR / "treatments.json"
CROP_COEFFICIENTS_KB_PATH: Path = KNOWLEDGE_BASE_DIR / "crop_coefficients.json"
SOIL_RULES_KB_PATH: Path = KNOWLEDGE_BASE_DIR / "soil_rules.json"

MODELS_DIR: Path = PROJECT_ROOT / "models"
DISEASE_MODEL_PATH: Path = MODELS_DIR / "disease_cnn.pt"
DISEASE_CLASSES_PATH: Path = MODELS_DIR / "disease_classes.json"
DISEASE_METADATA_PATH: Path = MODELS_DIR / "disease_metadata.json"
DISEASE_SPLIT_MANIFEST_PATH: Path = MODELS_DIR / "disease_split_manifest.json"

YIELD_MODEL_PATH: Path = MODELS_DIR / "yield_model.joblib"
YIELD_METADATA_PATH: Path = MODELS_DIR / "yield_metadata.json"
YIELD_DISTRICT_STATS_PATH: Path = MODELS_DIR / "yield_district_stats.json"
YIELD_SATELLITE_MODEL_PATH: Path = MODELS_DIR / "yield_satellite_model.joblib"
YIELD_SATELLITE_METADATA_PATH: Path = MODELS_DIR / "yield_satellite_metadata.json"
YIELD_SATELLITE_FEATURE_IMPORTANCE_PNG: Path = (
    MODELS_DIR / "yield_satellite_feature_importance.png"
)

# Crop configuration parameter (wheat is the pilot crop)
SUPPORTED_CROPS: tuple[str, ...] = ("wheat",)
DEFAULT_CROP: str = os.getenv("DEFAULT_CROP", "wheat").strip().lower()
if DEFAULT_CROP not in SUPPORTED_CROPS:
    DEFAULT_CROP = "wheat"

# Inference & agronomic constants
DISEASE_CONFIDENCE_THRESHOLD: float = float(
    os.getenv("DISEASE_CONFIDENCE_THRESHOLD", "0.60")
)
IMAGE_INPUT_SIZE: tuple[int, int] = (224, 224)
IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".webp", ".bmp")

# 1 metric tonne/hectare = 1000 kg / 2.47105 acres / 40 kg per maund = 10.1171 maunds/acre
TONNES_PER_HA_TO_MAUNDS_PER_ACRE: float = 10.1171
HECTARE_TO_ACRE: float = 2.47105

# Localization
SUPPORTED_LANGUAGES: tuple[str, ...] = ("en", "ur")
DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "en").lower()
if DEFAULT_LANGUAGE not in SUPPORTED_LANGUAGES:
    DEFAULT_LANGUAGE = "en"

# Backend URL for frontend requests
BACKEND_URL: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

# Optional OpenRouter LLM API settings (loaded from .env)
OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "openrouter/auto")


def ensure_project_dirs() -> None:
    """Create standard data and model directories if they do not exist."""
    for directory in (
        RAW_DISEASE_DIR,
        RAW_YIELD_DIR,
        SAMPLE_DATA_DIR,
        KNOWLEDGE_BASE_DIR,
        MODELS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
