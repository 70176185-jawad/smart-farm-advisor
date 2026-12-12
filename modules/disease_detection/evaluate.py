"""Evaluation metrics and confusion matrix plotting for wheat disease classification."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import shared.config  # noqa: F401 - ensures MPLCONFIGDIR is set before matplotlib import
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from torch.utils.data import DataLoader


def compute_classification_metrics(
    y_true: list[int] | np.ndarray,
    y_pred: list[int] | np.ndarray,
    class_names: list[str],
) -> dict[str, Any]:
    """Compute accuracy, per-class precision/recall/F1, and confusion matrix."""
    y_true_arr = np.asarray(y_true, dtype=np.int64)
    y_pred_arr = np.asarray(y_pred, dtype=np.int64)
    num_classes = len(class_names)

    cm = np.zeros((num_classes, num_classes), dtype=np.int64)
    for t_idx, p_idx in zip(y_true_arr, y_pred_arr):
        if 0 <= t_idx < num_classes and 0 <= p_idx < num_classes:
            cm[t_idx, p_idx] += 1

    total = int(cm.sum())
    accuracy = float(np.trace(cm) / total) if total > 0 else 0.0

    per_class: dict[str, dict[str, float | int]] = {}
    for idx, cls_name in enumerate(class_names):
        tp = int(cm[idx, idx])
        fp = int(cm[:, idx].sum() - tp)
        fn = int(cm[idx, :].sum() - tp)
        support = int(cm[idx, :].sum())
        precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1 = (
            float(2 * precision * recall / (precision + recall))
            if (precision + recall) > 0
            else 0.0
        )
        per_class[cls_name] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "support": support,
        }

    return {
        "total_samples": total,
        "accuracy": round(accuracy, 4),
        "per_class": per_class,
        "confusion_matrix": cm.tolist(),
    }


def save_confusion_matrix_image(
    confusion_matrix: list[list[int]] | np.ndarray,
    class_names: list[str],
    output_path: Path,
    is_synthetic: bool,
) -> Path:
    """Save confusion matrix heatmap PNG, explicitly labeled if data is synthetic."""
    cm = np.asarray(confusion_matrix, dtype=np.int64)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    n_cls = len(class_names)
    fig_dim = max(6.5, 0.72 * n_cls)
    fig, ax = plt.subplots(figsize=(fig_dim + 1.2, fig_dim))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax)

    tick_marks = np.arange(n_cls)
    label_font = 8 if n_cls > 8 else 9
    cell_font = 8 if n_cls > 8 else 10
    ax.set_xticks(tick_marks)
    ax.set_yticks(tick_marks)
    ax.set_xticklabels(class_names, rotation=40, ha="right", fontsize=label_font)
    ax.set_yticklabels(class_names, fontsize=label_font)

    title = "Wheat Leaf Disease Confusion Matrix"
    if is_synthetic:
        title += "\n[SYNTHETIC DATA — DEMO ONLY, NOT REAL METRICS]"
    ax.set_title(title, fontsize=11, pad=12, color=("darkred" if is_synthetic else "black"))
    ax.set_ylabel("True Label")
    ax.set_xlabel("Predicted Label")

    thresh = cm.max() / 2.0 if cm.size > 0 else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=cell_font,
            )

    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    return output_path


def evaluate_model_on_loader(
    model: torch.nn.Module,
    dataloader: DataLoader,
    class_names: list[str],
    device: torch.device,
    confusion_matrix_path: Path | None = None,
    is_synthetic: bool = True,
) -> dict[str, Any]:
    """Run evaluation on a DataLoader and optionally save confusion matrix PNG."""
    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []

    with torch.no_grad():
        for images, labels in dataloader:
            images = images.to(device)
            outputs = model(images)
            preds = outputs.argmax(dim=1).cpu().tolist()
            y_pred.extend(preds)
            y_true.extend(labels.tolist())

    metrics = compute_classification_metrics(y_true, y_pred, class_names)
    metrics["is_synthetic"] = is_synthetic
    if is_synthetic:
        metrics["notice"] = (
            "SYNTHETIC DATA METRICS: Computed on synthetic sample images for pipeline verification only."
        )

    if confusion_matrix_path is not None:
        saved_path = save_confusion_matrix_image(
            metrics["confusion_matrix"],
            class_names,
            confusion_matrix_path,
            is_synthetic=is_synthetic,
        )
        metrics["confusion_matrix_image"] = str(saved_path)

    return metrics
