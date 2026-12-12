"""MobileNetV2 transfer learning model and image transforms for wheat leaf disease detection."""

from __future__ import annotations

import torch
import torch.nn as nn
from torchvision import models, transforms

DEFAULT_IMAGE_SIZE: int = 160
IMAGENET_MEAN: tuple[float, float, float] = (0.485, 0.456, 0.406)
IMAGENET_STD: tuple[float, float, float] = (0.229, 0.224, 0.225)


def get_train_transforms(image_size: int = DEFAULT_IMAGE_SIZE) -> transforms.Compose:
    """Data augmentation pipeline for lightweight wheat leaf training."""
    return transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomVerticalFlip(p=0.3),
            transforms.RandomRotation(degrees=20),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.15),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


def get_eval_transforms(image_size: int = DEFAULT_IMAGE_SIZE) -> transforms.Compose:
    """Deterministic preprocessing pipeline for validation, test, and inference."""
    return transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


def build_mobilenetv2_classifier(
    num_classes: int,
    pretrained: bool = True,
    freeze_backbone: bool = True,
    dropout: float = 0.25,
) -> tuple[nn.Module, bool]:
    """Build a MobileNetV2 classifier with transfer learning.

    Returns ``(model, used_pretrained_weights)``.
    """
    if num_classes < 2:
        raise ValueError(f"Expected at least 2 classes, got {num_classes}.")

    weights = models.MobileNet_V2_Weights.DEFAULT if pretrained else None
    model = models.mobilenet_v2(weights=weights)

    if freeze_backbone:
        for param in model.features.parameters():
            param.requires_grad = False

    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(p=dropout),
        nn.Linear(in_features, num_classes),
    )
    return model, pretrained
