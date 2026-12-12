"""Automatic real-vs-synthetic dataset resolution with explicit provenance flags."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from shared.config import (
    IMAGE_EXTENSIONS,
    RAW_DISEASE_DIR,
    RAW_YIELD_CSV_OVERRIDE,
    RAW_YIELD_DIR,
    SAMPLE_DISEASE_DIR,
    SAMPLE_YIELD_CSV,
)


@dataclass(frozen=True)
class DatasetSource:
    """Describes the resolved dataset path and whether it is synthetic or real."""

    path: Path
    is_synthetic: bool
    source_type: str  # "real" or "synthetic"
    exists: bool
    item_count: int
    description_en: str
    description_ur: str


def _count_images_by_class(root: Path) -> tuple[int, int]:
    """Return (valid_class_count, total_image_count) for flat or pre-split ImageFolder dirs."""
    if not root.exists() or not root.is_dir():
        return 0, 0

    split_names = ("train", "valid", "val", "test")
    split_dirs = [root / s for s in split_names if (root / s).is_dir()]
    if (root / "train").is_dir():
        train_classes = sum(
            1
            for c in (root / "train").iterdir()
            if c.is_dir()
            and not c.name.startswith(".")
            and any(f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS for f in c.rglob("*"))
        )
        total_images = sum(
            1
            for sdir in split_dirs
            for f in sdir.rglob("*")
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
        )
        return train_classes, total_images

    class_count = 0
    image_count = 0
    for child in root.iterdir():
        if not child.is_dir() or child.name.startswith("."):
            continue
        imgs = [
            f
            for f in child.rglob("*")
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
        ]
        if imgs:
            class_count += 1
            image_count += len(imgs)
    return class_count, image_count


def resolve_disease_dataset_dir(
    real_dir: Path = RAW_DISEASE_DIR,
    sample_dir: Path = SAMPLE_DISEASE_DIR,
) -> DatasetSource:
    """Prefer real Kaggle/field leaf image folders; fall back to synthetic samples."""
    real_classes, real_images = _count_images_by_class(real_dir)
    if real_classes >= 2 and real_images > 0:
        return DatasetSource(
            path=real_dir,
            is_synthetic=False,
            source_type="real",
            exists=True,
            item_count=real_images,
            description_en=f"Real leaf image dataset ({real_classes} classes, {real_images} images) at {real_dir}",
            description_ur=f"حقیقی پتوں کی تصاویر کا ڈیٹا سیٹ ({real_classes} اقسام، {real_images} تصاویر)",
        )

    sample_classes, sample_images = _count_images_by_class(sample_dir)
    return DatasetSource(
        path=sample_dir,
        is_synthetic=True,
        source_type="synthetic",
        exists=sample_classes >= 2 and sample_images > 0,
        item_count=sample_images,
        description_en=(
            f"SYNTHETIC sample leaf images ({sample_classes} classes, {sample_images} images) at {sample_dir}"
            if sample_images > 0
            else f"SYNTHETIC sample leaf dataset not generated yet (target: {sample_dir})"
        ),
        description_ur=(
            f"مصنوعی نمونہ پتوں کی تصاویر ({sample_classes} اقسام، {sample_images} تصاویر)"
            if sample_images > 0
            else "مصنوعی نمونہ تصاویر ابھی تیار نہیں کی گئیں"
        ),
    )


def _count_csv_rows(path: Path) -> int:
    """Count data rows (excluding header) in a CSV file."""
    with path.open("r", encoding="utf-8") as fh:
        return max(sum(1 for _ in fh) - 1, 0)


def resolve_yield_dataset_path(
    raw_dir: Path = RAW_YIELD_DIR,
    sample_csv: Path = SAMPLE_YIELD_CSV,
    explicit_real_csv: str | Path | None = RAW_YIELD_CSV_OVERRIDE,
) -> DatasetSource:
    """Prefer a real Punjab yield CSV in raw_dir (or explicit override); else synthetic CSV."""
    if explicit_real_csv:
        candidate = Path(explicit_real_csv)
        if candidate.is_file() and candidate.stat().st_size > 0:
            row_count = _count_csv_rows(candidate)
            return DatasetSource(
                path=candidate,
                is_synthetic=False,
                source_type="real",
                exists=True,
                item_count=row_count,
                description_en=f"Real yield CSV ({row_count} rows) at {candidate}",
                description_ur=f"حقیقی پیداوار CSV ڈیٹا ({row_count} قطاریں)",
            )

    if raw_dir.exists() and raw_dir.is_dir():
        csv_files = sorted(
            f for f in raw_dir.glob("*.csv") if f.is_file() and f.stat().st_size > 0
        )
        if csv_files:
            chosen = csv_files[0]
            row_count = _count_csv_rows(chosen)
            return DatasetSource(
                path=chosen,
                is_synthetic=False,
                source_type="real",
                exists=True,
                item_count=row_count,
                description_en=f"Real yield CSV ({row_count} rows) at {chosen}",
                description_ur=f"حقیقی پیداوار CSV ڈیٹا ({row_count} قطاریں)",
            )

    exists = sample_csv.is_file() and sample_csv.stat().st_size > 0
    row_count = _count_csv_rows(sample_csv) if exists else 0
    return DatasetSource(
        path=sample_csv,
        is_synthetic=True,
        source_type="synthetic",
        exists=exists,
        item_count=row_count,
        description_en=(
            f"SYNTHETIC sample yield CSV ({row_count} rows) at {sample_csv}"
            if exists
            else f"SYNTHETIC sample yield CSV not generated yet (target: {sample_csv})"
        ),
        description_ur=(
            f"مصنوعی نمونہ پیداوار CSV ({row_count} قطاریں)"
            if exists
            else "مصنوعی نمونہ پیداوار CSV ابھی تیار نہیں کی گئی"
        ),
    )
