"""Training script and pipeline for Module 1: Wheat Leaf Disease Detection (MobileNetV2)."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Dataset

import shared.config  # noqa: F401 - sets local cache dirs before torch/matplotlib import
from modules.disease_detection.dataset_prep import (
    build_leak_free_subset_splits,
    save_split_manifest,
)
from modules.disease_detection.evaluate import evaluate_model_on_loader
from modules.disease_detection.model import (
    DEFAULT_IMAGE_SIZE,
    build_mobilenetv2_classifier,
    get_eval_transforms,
    get_train_transforms,
)
from modules.disease_detection.predict import clear_model_cache
from modules.disease_detection.synthetic_data import generate_synthetic_disease_dataset
from shared.config import (
    DISEASE_CLASSES_PATH,
    DISEASE_METADATA_PATH,
    DISEASE_MODEL_PATH,
    DISEASE_SPLIT_MANIFEST_PATH,
    MODELS_DIR,
    RAW_DISEASE_DIR,
    SAMPLE_DISEASE_DIR,
)
from shared.data_resolver import DatasetSource, resolve_disease_dataset_dir
from shared.i18n import t

DEFAULT_CONFUSION_MATRIX_PATH: Path = MODELS_DIR / "disease_confusion_matrix.png"
LOW_TEST_SUPPORT_THRESHOLD: int = 25


class _ManifestDataset(Dataset):
    """PyTorch Dataset backed by an explicit split manifest entry list."""

    def __init__(
        self,
        entries: list[dict[str, str]],
        class_to_idx: dict[str, int],
        transform: Any,
    ) -> None:
        self.entries = entries
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self) -> int:
        return len(self.entries)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        item = self.entries[idx]
        with Image.open(item["path"]) as im:
            rgb = im.convert("RGB")
        if self.transform is not None:
            rgb = self.transform(rgb)
        return rgb, self.class_to_idx[item["class"]]


def stratified_train_val_test_split(
    targets: list[int],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[list[int], list[int], list[int]]:
    """Split dataset indices per class into train, validation, and test sets."""
    if not (0.0 < train_ratio < 1.0 and 0.0 < val_ratio < 1.0 and train_ratio + val_ratio < 1.0):
        raise ValueError("train_ratio and val_ratio must be > 0 and sum to < 1.0.")

    rng = random.Random(seed)
    by_class: dict[int, list[int]] = defaultdict(list)
    for idx, label in enumerate(targets):
        by_class[label].append(idx)

    train_idx: list[int] = []
    val_idx: list[int] = []
    test_idx: list[int] = []

    for cls_indices in by_class.values():
        shuffled = list(cls_indices)
        rng.shuffle(shuffled)
        n = len(shuffled)
        if n < 3:
            raise ValueError(
                f"Each class needs at least 3 images for train/val/test split, found {n}."
            )
        n_val = max(1, round(n * val_ratio))
        n_test = max(1, round(n * (1.0 - train_ratio - val_ratio)))
        n_train = n - n_val - n_test
        if n_train < 1:
            n_train = 1
            if n_val > 1:
                n_val -= 1
            elif n_test > 1:
                n_test -= 1

        train_idx.extend(shuffled[:n_train])
        val_idx.extend(shuffled[n_train : n_train + n_val])
        test_idx.extend(shuffled[n_train + n_val :])

    return train_idx, val_idx, test_idx


def resolve_or_prepare_disease_dataset(
    raw_dir: Path = RAW_DISEASE_DIR,
    sample_dir: Path = SAMPLE_DISEASE_DIR,
    synthetic_images_per_class: int = 30,
    image_size: int = DEFAULT_IMAGE_SIZE,
    seed: int = 42,
) -> DatasetSource:
    """Check data/raw/ first; clearly report if missing and fall back to synthetic data."""
    source = resolve_disease_dataset_dir(real_dir=raw_dir, sample_dir=sample_dir)
    if not source.is_synthetic:
        print(f"[INFO] Real wheat disease dataset found: {source.description_en}")
        return source

    print(
        "[NOTICE] No real wheat disease dataset found in "
        f"'{raw_dir}'. Falling back to SYNTHETIC sample data at '{sample_dir}' "
        "(labeled as synthetic in all outputs; do NOT report synthetic metrics as real)."
    )
    if not source.exists:
        generate_synthetic_disease_dataset(
            output_dir=sample_dir,
            images_per_class=synthetic_images_per_class,
            image_size=image_size,
            seed=seed,
        )
        source = resolve_disease_dataset_dir(real_dir=raw_dir, sample_dir=sample_dir)
    return source


def train_disease_model(
    raw_dir: Path = RAW_DISEASE_DIR,
    sample_dir: Path = SAMPLE_DISEASE_DIR,
    model_path: Path = DISEASE_MODEL_PATH,
    classes_path: Path = DISEASE_CLASSES_PATH,
    metadata_path: Path = DISEASE_METADATA_PATH,
    manifest_path: Path = DISEASE_SPLIT_MANIFEST_PATH,
    confusion_matrix_path: Path = DEFAULT_CONFUSION_MATRIX_PATH,
    image_size: int = DEFAULT_IMAGE_SIZE,
    epochs: int = 6,
    batch_size: int = 16,
    learning_rate: float = 1.5e-3,
    pretrained: bool = True,
    freeze_backbone: bool = True,
    max_train_per_class: int = 300,
    hamming_threshold: int = 4,
    synthetic_images_per_class: int = 30,
    seed: int = 42,
) -> dict[str, Any]:
    """Train MobileNetV2 classifier on leak-free splits, evaluate on test set, and save artifacts."""
    torch.manual_seed(seed)
    random.seed(seed)

    dataset_source = resolve_or_prepare_disease_dataset(
        raw_dir=raw_dir,
        sample_dir=sample_dir,
        synthetic_images_per_class=synthetic_images_per_class,
        image_size=image_size,
        seed=seed,
    )

    effective_hamming = 0 if dataset_source.is_synthetic else hamming_threshold
    manifest = build_leak_free_subset_splits(
        dataset_root=dataset_source.path,
        max_train_per_class=max_train_per_class,
        val_ratio=0.15,
        test_ratio=0.15,
        hamming_threshold=effective_hamming,
        seed=seed,
    )
    save_split_manifest(manifest, manifest_path)
    print(
        f"[INFO] Leak-free split manifest saved to {manifest_path} | "
        f"conflicts_excluded={manifest['conflict_group_count']} groups "
        f"({manifest['conflict_image_count']} images) | "
        f"splits={manifest['split_totals']}"
    )

    class_names: list[str] = list(manifest["class_names"])
    class_to_idx = {name: i for i, name in enumerate(class_names)}

    train_entries = manifest["splits"]["train"]
    val_entries = manifest["splits"]["valid"]
    test_entries = manifest["splits"]["test"]

    train_ds = _ManifestDataset(train_entries, class_to_idx, get_train_transforms(image_size))
    val_ds = _ManifestDataset(val_entries, class_to_idx, get_eval_transforms(image_size))
    test_ds = _ManifestDataset(test_entries, class_to_idx, get_eval_transforms(image_size))

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, used_pretrained = build_mobilenetv2_classifier(
        num_classes=len(class_names),
        pretrained=pretrained,
        freeze_backbone=freeze_backbone,
    )
    model = model.to(device)

    # Gentle square-root inverse class weighting so smaller classes (e.g. Stem fly) are balanced
    train_counts = Counter(item["class"] for item in train_entries)
    max_cls_count = max(train_counts.values())
    cls_weights = torch.tensor(
        [(max_cls_count / max(train_counts[c], 1)) ** 0.5 for c in class_names],
        dtype=torch.float32,
        device=device,
    )
    criterion = nn.CrossEntropyLoss(weight=cls_weights)

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.Adam(trainable_params, lr=learning_rate)

    best_val_acc = -1.0
    best_state: dict[str, Any] | None = None
    history: list[dict[str, float | int]] = []

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        train_correct = 0
        train_total = 0

        for images, labels in train_loader:
            images = images.to(device)
            labels = labels.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

            running_loss += float(loss.item()) * labels.size(0)
            train_correct += int((logits.argmax(dim=1) == labels).sum().item())
            train_total += int(labels.size(0))

        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        with torch.no_grad():
            for images, labels in val_loader:
                images = images.to(device)
                labels = labels.to(device)
                logits = model(images)
                loss = criterion(logits, labels)
                val_loss += float(loss.item()) * labels.size(0)
                val_correct += int((logits.argmax(dim=1) == labels).sum().item())
                val_total += int(labels.size(0))

        train_acc = train_correct / max(train_total, 1)
        val_acc = val_correct / max(val_total, 1)
        epoch_record = {
            "epoch": epoch,
            "train_loss": round(running_loss / max(train_total, 1), 4),
            "train_accuracy": round(train_acc, 4),
            "val_loss": round(val_loss / max(val_total, 1), 4),
            "val_accuracy": round(val_acc, 4),
        }
        history.append(epoch_record)
        print(
            f"Epoch {epoch}/{epochs} | "
            f"train_loss={epoch_record['train_loss']:.4f}, train_acc={train_acc:.3f} | "
            f"val_loss={epoch_record['val_loss']:.4f}, val_acc={val_acc:.3f}",
            flush=True,
        )

        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)
        model = model.to(device)

    eval_metrics = evaluate_model_on_loader(
        model=model,
        dataloader=test_loader,
        class_names=class_names,
        device=device,
        confusion_matrix_path=confusion_matrix_path,
        is_synthetic=dataset_source.is_synthetic,
    )

    low_test_support_classes = [
        cls
        for cls, cls_stats in eval_metrics["per_class"].items()
        if int(cls_stats["support"]) < LOW_TEST_SUPPORT_THRESHOLD
    ]

    model_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "architecture": "mobilenet_v2",
        "state_dict": {k: v.cpu() for k, v in model.state_dict().items()},
        "class_names": class_names,
        "image_size": image_size,
        "pretrained_backbone": used_pretrained,
        "is_synthetic": dataset_source.is_synthetic,
        "source_type": dataset_source.source_type,
        "dataset_path": str(dataset_source.path),
    }
    torch.save(checkpoint, model_path)
    clear_model_cache()

    classes_payload = {
        "class_names": class_names,
        "index_to_class": {str(i): name for i, name in enumerate(class_names)},
        "is_synthetic": dataset_source.is_synthetic,
    }
    classes_path.parent.mkdir(parents=True, exist_ok=True)
    classes_path.write_text(json.dumps(classes_payload, indent=2), encoding="utf-8")

    metadata: dict[str, Any] = {
        "module": "disease_detection",
        "architecture": "MobileNetV2 (transfer learning)",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "device": str(device),
        "is_synthetic": dataset_source.is_synthetic,
        "source_type": dataset_source.source_type,
        "dataset_description_en": dataset_source.description_en,
        "dataset_description_ur": dataset_source.description_ur,
        "synthetic_warning_en": t("synthetic_data_warning", "en") if dataset_source.is_synthetic else None,
        "synthetic_warning_ur": t("synthetic_data_warning", "ur") if dataset_source.is_synthetic else None,
        "class_names": class_names,
        "image_size": image_size,
        "epochs": epochs,
        "batch_size": batch_size,
        "learning_rate": learning_rate,
        "freeze_backbone": freeze_backbone,
        "pretrained_backbone": used_pretrained,
        "deduplication": {
            "method": "SHA-256 + 128-bit dihedral HV-dHash",
            "hamming_threshold": effective_hamming,
            "total_scanned_images": manifest["total_scanned_images"],
            "total_unique_groups": manifest["total_unique_groups"],
            "conflict_group_count": manifest["conflict_group_count"],
            "conflict_image_count": manifest["conflict_image_count"],
        },
        "split_counts": {
            "train": len(train_entries),
            "val": len(val_entries),
            "test": len(test_entries),
            "total_used": len(train_entries) + len(val_entries) + len(test_entries),
        },
        "per_class_split_counts": manifest["per_class_counts"],
        "low_test_support_threshold": LOW_TEST_SUPPORT_THRESHOLD,
        "low_test_support_classes": low_test_support_classes,
        "history": history,
        "evaluation": eval_metrics,
        "artifacts": {
            "model_path": str(model_path),
            "classes_path": str(classes_path),
            "manifest_path": str(manifest_path),
            "confusion_matrix_path": str(confusion_matrix_path),
        },
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return metadata


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train lightweight MobileNetV2 wheat leaf disease classifier."
    )
    parser.add_argument("--epochs", type=int, default=6, help="Number of training epochs.")
    parser.add_argument("--batch-size", type=int, default=16, help="Mini-batch size.")
    parser.add_argument("--image-size", type=int, default=DEFAULT_IMAGE_SIZE, help="Square input size.")
    parser.add_argument("--lr", type=float, default=1.5e-3, help="Adam learning rate.")
    parser.add_argument("--max-train-per-class", type=int, default=300, help="Cap train images per class.")
    parser.add_argument("--hamming-threshold", type=int, default=4, help="128-bit HV-dHash threshold.")
    parser.add_argument("--unfreeze-backbone", action="store_true", help="Fine-tune all MobileNetV2 layers.")
    parser.add_argument("--no-pretrained", action="store_true", help="Disable ImageNet pretrained weights.")
    parser.add_argument("--synthetic-per-class", type=int, default=30, help="Images/class if using synthetic fallback.")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    summary = train_disease_model(
        image_size=args.image_size,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        max_train_per_class=args.max_train_per_class,
        hamming_threshold=args.hamming_threshold,
        pretrained=not args.no_pretrained,
        freeze_backbone=not args.unfreeze_backbone,
        synthetic_images_per_class=args.synthetic_per_class,
    )
    print("\n=== Training & Test Evaluation Summary ===")
    print(f"Data source : {summary['source_type'].upper()} (is_synthetic={summary['is_synthetic']})")
    print(
        f"Conflicts   : {summary['deduplication']['conflict_group_count']} groups "
        f"({summary['deduplication']['conflict_image_count']} images excluded)"
    )
    print(f"Split totals: {summary['split_counts']}")
    print("Images per class (clean_groups / train / valid / test):")
    for cls_name, counts in summary["per_class_split_counts"].items():
        print(
            f"  - {cls_name:22s}: groups={counts['clean_groups']}, "
            f"train={counts['train']}, valid={counts['valid']}, test={counts['test']}"
        )
    print(f"Test Acc    : {summary['evaluation']['accuracy']:.4f}")
    print("Per-class metrics (test split):")
    for cls_name, cls_metrics in summary["evaluation"]["per_class"].items():
        print(
            f"  - {cls_name:22s}: "
            f"precision={cls_metrics['precision']:.4f}, "
            f"recall={cls_metrics['recall']:.4f}, "
            f"f1={cls_metrics['f1_score']:.4f}, "
            f"support={cls_metrics['support']}"
        )
    if summary["low_test_support_classes"]:
        print(
            f"[CAUTION] Low test support (< {summary['low_test_support_threshold']} images): "
            f"{summary['low_test_support_classes']} — treat metrics for these classes as unreliable."
        )
    print(f"Manifest    : {summary['artifacts']['manifest_path']}")
    print(f"Confusion   : {summary['artifacts']['confusion_matrix_path']}")
