"""Inference and bilingual treatment lookup for wheat leaf disease detection."""

from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path
from typing import Any

import torch
from PIL import Image

from modules.disease_detection.model import (
    DEFAULT_IMAGE_SIZE,
    build_mobilenetv2_classifier,
    get_eval_transforms,
)
from shared.config import DISEASE_CONFIDENCE_THRESHOLD, DISEASE_MODEL_PATH
from shared.i18n import normalize_lang, t
from shared.kb_loader import get_disease_treatment


def _load_pil_image(image_input: str | Path | bytes | Image.Image) -> Image.Image:
    if isinstance(image_input, Image.Image):
        return image_input.convert("RGB")
    if isinstance(image_input, (str, Path)):
        path = Path(image_input)
        if not path.is_file():
            raise FileNotFoundError(f"Image file not found: {path}")
        with Image.open(path) as img:
            return img.convert("RGB")
    if isinstance(image_input, (bytes, bytearray)):
        with Image.open(io.BytesIO(image_input)) as img:
            return img.convert("RGB")
    raise TypeError(f"Unsupported image_input type: {type(image_input).__name__}")


@lru_cache(maxsize=2)
def _load_cached_checkpoint(model_path_str: str) -> dict[str, Any]:
    path = Path(model_path_str)
    if not path.is_file():
        raise FileNotFoundError(
            f"Trained disease model not found at {path}. "
            "Run 'python -m modules.disease_detection.train' first."
        )
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    class_names: list[str] = checkpoint["class_names"]
    image_size: int = int(checkpoint.get("image_size", DEFAULT_IMAGE_SIZE))

    model, _ = build_mobilenetv2_classifier(
        num_classes=len(class_names),
        pretrained=False,
        freeze_backbone=False,
    )
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return {
        "model": model,
        "class_names": class_names,
        "image_size": image_size,
        "is_synthetic": bool(checkpoint.get("is_synthetic", False)),
        "source_type": checkpoint.get("source_type", "unknown"),
        "architecture": checkpoint.get("architecture", "mobilenet_v2"),
    }


def clear_model_cache() -> None:
    """Clear cached model checkpoint (useful after retraining or in tests)."""
    _load_cached_checkpoint.cache_clear()


def predict_disease(
    image_input: str | Path | bytes | Image.Image,
    lang: str = "en",
    confidence_threshold: float = DISEASE_CONFIDENCE_THRESHOLD,
    model_path: Path = DISEASE_MODEL_PATH,
) -> dict[str, Any]:
    """Predict wheat leaf disease from an image and return bilingual KB treatment.

    If top class probability is below `confidence_threshold` (default 0.60),
    returns the low-confidence fallback ("Not sure, consult an expert") instead
    of issuing a treatment prescription.
    """
    code = normalize_lang(lang)
    loaded = _load_cached_checkpoint(str(model_path.resolve()))
    model: torch.nn.Module = loaded["model"]
    class_names: list[str] = loaded["class_names"]
    image_size: int = loaded["image_size"]
    is_synthetic: bool = loaded["is_synthetic"]

    pil_img = _load_pil_image(image_input)
    tensor = get_eval_transforms(image_size)(pil_img).unsqueeze(0)

    with torch.no_grad():
        logits = model(tensor)
        probs = torch.softmax(logits, dim=1).squeeze(0).tolist()

    probabilities = {
        cls: round(float(prob), 4) for cls, prob in zip(class_names, probs)
    }
    sorted_preds = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
    top_class, top_confidence = sorted_preds[0]

    is_uncertain = top_confidence < confidence_threshold
    fallback_bilingual = {
        "en": t(
            "low_confidence_fallback",
            "en",
            confidence=top_confidence,
            threshold=confidence_threshold,
        ),
        "ur": t(
            "low_confidence_fallback",
            "ur",
            confidence=top_confidence,
            threshold=confidence_threshold,
        ),
    }

    if is_uncertain:
        treatment_bilingual = {
            "en": {
                "disease_key": "Uncertain",
                "found": False,
                "display_name": "Uncertain — Consult an Expert",
                "treatment_guidance": fallback_bilingual["en"],
            },
            "ur": {
                "disease_key": "Uncertain",
                "found": False,
                "display_name": "غیر یقینی — ماہر سے مشورہ کریں",
                "treatment_guidance": fallback_bilingual["ur"],
            },
        }
    else:
        treatment_bilingual = {
            "en": get_disease_treatment(top_class, lang="en"),
            "ur": get_disease_treatment(top_class, lang="ur"),
        }

    return {
        "predicted_class": "Uncertain" if is_uncertain else top_class,
        "top_candidate_class": top_class,
        "confidence": round(float(top_confidence), 4),
        "confidence_threshold": confidence_threshold,
        "is_uncertain": is_uncertain,
        "fallback_message": fallback_bilingual[code] if is_uncertain else None,
        "fallback_message_bilingual": fallback_bilingual if is_uncertain else None,
        "probabilities": probabilities,
        "treatment": treatment_bilingual[code],
        "treatment_bilingual": treatment_bilingual,
        "language": code,
        "is_synthetic_model": is_synthetic,
        "source_type": loaded["source_type"],
        "synthetic_warning": t("synthetic_data_warning", code) if is_synthetic else None,
    }
