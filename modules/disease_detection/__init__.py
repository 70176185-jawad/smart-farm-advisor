"""Module 1: Wheat Leaf Disease Detection (MobileNetV2 + Treatment Knowledge Base)."""

from modules.disease_detection.evaluate import (
    compute_classification_metrics,
    evaluate_model_on_loader,
    save_confusion_matrix_image,
)
from modules.disease_detection.model import (
    DEFAULT_IMAGE_SIZE,
    build_mobilenetv2_classifier,
    get_eval_transforms,
    get_train_transforms,
)
from modules.disease_detection.predict import clear_model_cache, predict_disease
from modules.disease_detection.synthetic_data import (
    SYNTHETIC_CLASSES,
    generate_synthetic_disease_dataset,
)

__all__ = [
    "DEFAULT_IMAGE_SIZE",
    "SYNTHETIC_CLASSES",
    "build_mobilenetv2_classifier",
    "clear_model_cache",
    "compute_classification_metrics",
    "evaluate_model_on_loader",
    "generate_synthetic_disease_dataset",
    "get_eval_transforms",
    "get_train_transforms",
    "predict_disease",
    "save_confusion_matrix_image",
]
