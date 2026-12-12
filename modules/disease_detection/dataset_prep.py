"""Leak-free dataset preparation, near-duplicate grouping, conflict removal, and split manifest."""

from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from shared.config import IMAGE_EXTENSIONS, PROJECT_ROOT

# 8 disjoint 16-bit bands covering 128-bit HV-dHash (64-bit horizontal + 64-bit vertical).
# By the Pigeonhole Principle, any two 128-bit hashes with Hamming distance <= 7
# must share at least one identical 16-bit band.
_BAND_SHIFTS_AND_MASKS: tuple[tuple[int, int], ...] = tuple(
    (i * 16, (1 << 16) - 1) for i in range(8)
)


@dataclass(frozen=True)
class ImageRecord:
    """Metadata and perceptual/byte fingerprints for one image file."""

    path: Path
    rel_path: str
    class_name: str
    original_split: str
    sha256: str
    dhash_canonical: int
    dhash_dihedral: tuple[int, ...]


def normalize_split_folder_class(split_name: str, folder_name: str) -> str:
    """Normalize split-specific folder names (e.g. 'blast_test_valid') to canonical class names."""
    raw = folder_name.strip()
    lower = raw.lower().replace(" ", "_")
    split_l = split_name.strip().lower()

    if split_l in ("valid", "val"):
        if lower == "blast_test_valid":
            lower = "blast"
        elif lower.endswith("_valid"):
            lower = lower[: -len("_valid")]
        elif lower.endswith("_val"):
            lower = lower[: -len("_val")]
    elif split_l == "test":
        if lower.endswith("_test"):
            lower = lower[: -len("_test")]

    # Preserve clean human-readable canonical labels consistent with train/ folder names
    canonical_map = {
        "aphid": "Aphid",
        "black_rust": "Black Rust",
        "blast": "Blast",
        "brown_rust": "Brown Rust",
        "common_root_rot": "Common Root Rot",
        "fusarium_head_blight": "Fusarium Head Blight",
        "healthy": "Healthy",
        "leaf_blight": "Leaf Blight",
        "mildew": "Mildew",
        "mite": "Mite",
        "septoria": "Septoria",
        "smut": "Smut",
        "stem_fly": "Stem fly",
        "tan_spot": "Tan spot",
        "yellow_rust": "Yellow Rust",
    }
    return canonical_map.get(lower, raw)


def _hv_dhash_128(gray_img: Image.Image, hash_size: int = 8) -> int:
    """128-bit horizontal + vertical difference hash (resistant to false collisions)."""
    resized = gray_img.resize((hash_size + 1, hash_size + 1), Image.Resampling.BILINEAR)
    pixels = list(
        resized.get_flattened_data()
        if hasattr(resized, "get_flattened_data")
        else resized.getdata()
    )
    stride = hash_size + 1
    bits = 0
    # 64 horizontal comparisons
    for row in range(hash_size):
        row_start = row * stride
        for col in range(hash_size):
            bits = (bits << 1) | (
                1 if pixels[row_start + col] > pixels[row_start + col + 1] else 0
            )
    # 64 vertical comparisons
    for row in range(hash_size):
        for col in range(hash_size):
            bits = (bits << 1) | (
                1 if pixels[row * stride + col] > pixels[(row + 1) * stride + col] else 0
            )
    return bits


def compute_dihedral_dhashes(img: Image.Image) -> tuple[int, ...]:
    """Return 8 128-bit HV-dHashes covering 4 rotations x 2 flips."""
    base = img.convert("L").resize((64, 64), Image.Resampling.BILINEAR)
    hashes: list[int] = []
    cur = base
    for _ in range(4):
        hashes.append(_hv_dhash_128(cur))
        hashes.append(_hv_dhash_128(ImageOps.mirror(cur)))
        cur = cur.rotate(90)
    return tuple(hashes)


def _fingerprint_one(item: tuple[Path, str, str, Path]) -> ImageRecord | None:
    path, class_name, original_split, rel_anchor = item
    sha = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            sha.update(chunk)
    try:
        with Image.open(path) as im:
            im.draft("L", (64, 64))
            im.load()
            dihedral = compute_dihedral_dhashes(im)
    except Exception:
        return None

    try:
        rel_path = str(path.relative_to(rel_anchor))
    except ValueError:
        rel_path = str(path)

    return ImageRecord(
        path=path,
        rel_path=rel_path,
        class_name=class_name,
        original_split=original_split,
        sha256=sha.hexdigest(),
        dhash_canonical=dihedral[0],
        dhash_dihedral=dihedral,
    )


def collect_image_records(
    dataset_root: Path,
    rel_anchor: Path = PROJECT_ROOT,
    max_workers: int = 8,
) -> tuple[list[ImageRecord], int]:
    """Scan flat or pre-split ImageFolder root and fingerprint every image."""
    tasks: list[tuple[Path, str, str, Path]] = []
    if (dataset_root / "train").is_dir():
        for split_name in ("train", "valid", "val", "test"):
            split_dir = dataset_root / split_name
            if not split_dir.is_dir():
                continue
            for cls_dir in sorted(split_dir.iterdir()):
                if not cls_dir.is_dir() or cls_dir.name.startswith("."):
                    continue
                canon_cls = normalize_split_folder_class(split_name, cls_dir.name)
                for img_path in sorted(cls_dir.rglob("*")):
                    if img_path.is_file() and img_path.suffix.lower() in IMAGE_EXTENSIONS:
                        tasks.append((img_path, canon_cls, split_name, rel_anchor))
    else:
        for cls_dir in sorted(dataset_root.iterdir()):
            if not cls_dir.is_dir() or cls_dir.name.startswith("."):
                continue
            for img_path in sorted(cls_dir.rglob("*")):
                if img_path.is_file() and img_path.suffix.lower() in IMAGE_EXTENSIONS:
                    tasks.append((img_path, cls_dir.name, "pool", rel_anchor))

    records: list[ImageRecord] = []
    unreadable_count = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for res in pool.map(_fingerprint_one, tasks, chunksize=64):
            if res is None:
                unreadable_count += 1
            else:
                records.append(res)
    return records, unreadable_count


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1


def cluster_duplicates_and_detect_conflicts(
    records: list[ImageRecord],
    hamming_threshold: int = 4,
) -> dict[str, Any]:
    """Group exact (SHA-256) and near-duplicate (128-bit dihedral HV-dHash) images.

    Any group containing >1 class label is flagged as a label conflict and excluded.
    """
    if hamming_threshold > 7:
        raise ValueError("hamming_threshold must be <= 7 for 8-band 128-bit lookup.")
    n = len(records)
    uf = _UnionFind(n)

    # 1) Union exact SHA-256 duplicates and pick one representative index per SHA-256
    by_sha: dict[str, list[int]] = defaultdict(list)
    for idx, rec in enumerate(records):
        by_sha[rec.sha256].append(idx)

    sha_reps: list[int] = []
    for indices in by_sha.values():
        rep = indices[0]
        sha_reps.append(rep)
        for other in indices[1:]:
            uf.union(rep, other)

    # 2) Index canonical dHash across 5 disjoint bit-bands for exact Hamming <= 4 lookup
    band_tables: list[dict[int, list[int]]] = [defaultdict(list) for _ in _BAND_SHIFTS_AND_MASKS]
    for rep in sha_reps:
        h = records[rep].dhash_canonical
        for b_idx, (shift, mask) in enumerate(_BAND_SHIFTS_AND_MASKS):
            band_tables[b_idx][(h >> shift) & mask].append(rep)

    # 3) Probe all 8 dihedral orientations of each unique-SHA image against the band tables
    for rep in sha_reps:
        for orient_h in records[rep].dhash_dihedral:
            candidates: set[int] = set()
            for b_idx, (shift, mask) in enumerate(_BAND_SHIFTS_AND_MASKS):
                candidates.update(band_tables[b_idx].get((orient_h >> shift) & mask, ()))
            for cand in candidates:
                if cand == rep or uf.find(cand) == uf.find(rep):
                    continue
                if (orient_h ^ records[cand].dhash_canonical).bit_count() <= hamming_threshold:
                    uf.union(rep, cand)

    # 4) Partition into connected groups & separate cross-class label conflicts
    raw_groups: dict[int, list[ImageRecord]] = defaultdict(list)
    for idx, rec in enumerate(records):
        raw_groups[uf.find(idx)].append(rec)

    clean_groups_by_class: dict[str, list[list[ImageRecord]]] = defaultdict(list)
    conflict_groups: list[dict[str, Any]] = []
    conflict_image_count = 0

    for group in raw_groups.values():
        classes = sorted({r.class_name for r in group})
        if len(classes) > 1:
            conflict_image_count += len(group)
            conflict_groups.append(
                {
                    "classes": classes,
                    "image_count": len(group),
                    "sample_files": [
                        {"class": r.class_name, "original_split": r.original_split, "path": r.rel_path}
                        for r in group[:6]
                    ],
                }
            )
        else:
            clean_groups_by_class[classes[0]].append(group)

    return {
        "total_images": n,
        "total_groups": len(raw_groups),
        "clean_groups_by_class": dict(clean_groups_by_class),
        "conflict_groups": conflict_groups,
        "conflict_group_count": len(conflict_groups),
        "conflict_image_count": conflict_image_count,
    }


def build_leak_free_subset_splits(
    dataset_root: Path,
    max_train_per_class: int = 300,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    hamming_threshold: int = 4,
    seed: int = 42,
    rel_anchor: Path = PROJECT_ROOT,
) -> dict[str, Any]:
    """Create a reproducible, leak-free train/valid/test manifest from a dataset root.

    - All members of any duplicate/near-duplicate group stay in ONE split only.
    - Cross-class duplicate/near-duplicate groups (label conflicts) are excluded.
    - Deduplicates exact SHA-256 copies inside each group, and picks at most 1
      representative per group for valid/test (and up to max_train_per_class
      unique-SHA images for train, keeping groups atomic).
    """
    records, unreadable_count = collect_image_records(dataset_root, rel_anchor=rel_anchor)
    clustered = cluster_duplicates_and_detect_conflicts(
        records, hamming_threshold=hamming_threshold
    )

    rng = random.Random(seed)
    class_names = sorted(clustered["clean_groups_by_class"].keys())
    max_val_per_class = max(1, round(max_train_per_class * (val_ratio / (1.0 - val_ratio - test_ratio))))
    max_test_per_class = max(1, round(max_train_per_class * (test_ratio / (1.0 - val_ratio - test_ratio))))

    splits: dict[str, list[dict[str, str]]] = {"train": [], "valid": [], "test": []}
    per_class_counts: dict[str, dict[str, int]] = {}

    for cls in class_names:
        groups = list(clustered["clean_groups_by_class"][cls])
        # Deduplicate byte-identical SHA-256 within each group while keeping distinct near-dups together
        dedup_groups: list[list[ImageRecord]] = []
        for g in groups:
            seen_sha: set[str] = set()
            unique_members: list[ImageRecord] = []
            for m in sorted(g, key=lambda r: r.rel_path):
                if m.sha256 not in seen_sha:
                    seen_sha.add(m.sha256)
                    unique_members.append(m)
            if unique_members:
                dedup_groups.append(unique_members)

        rng.shuffle(dedup_groups)
        total_groups = len(dedup_groups)
        if total_groups < 3:
            raise ValueError(
                f"Class '{cls}' has only {total_groups} clean distinct groups after deduplication; need >= 3."
            )

        # Target counts proportional to available unique groups, capped at 300 train / ~64 valid / ~64 test
        target_val = min(max_val_per_class, max(1, round(total_groups * val_ratio)))
        target_test = min(max_test_per_class, max(1, round(total_groups * test_ratio)))

        # Ensure enough groups remain for train
        while target_val + target_test >= total_groups:
            if target_val >= target_test and target_val > 1:
                target_val -= 1
            elif target_test > 1:
                target_test -= 1
            else:
                break

        val_groups = dedup_groups[:target_val]
        test_groups = dedup_groups[target_val : target_val + target_test]
        remaining_groups = dedup_groups[target_val + target_test :]

        # Keep 1 representative per group for valid/test so every eval image is a distinct scene
        val_items = [g[0] for g in val_groups]
        test_items = [g[0] for g in test_groups]

        # For train, assign whole groups atomically up to max_train_per_class images
        train_items: list[ImageRecord] = []
        for g in remaining_groups:
            if len(train_items) >= max_train_per_class:
                break
            take = g[: max_train_per_class - len(train_items)]
            train_items.extend(take)

        # If remaining groups yielded fewer images than proportional, still guarantee >=1
        if not train_items and remaining_groups:
            train_items.append(remaining_groups[0][0])

        for r in train_items:
            splits["train"].append(
                {
                    "class": cls,
                    "path": str(r.path),
                    "rel_path": r.rel_path,
                    "original_split": r.original_split,
                    "sha256": r.sha256,
                }
            )
        for r in val_items:
            splits["valid"].append(
                {
                    "class": cls,
                    "path": str(r.path),
                    "rel_path": r.rel_path,
                    "original_split": r.original_split,
                    "sha256": r.sha256,
                }
            )
        for r in test_items:
            splits["test"].append(
                {
                    "class": cls,
                    "path": str(r.path),
                    "rel_path": r.rel_path,
                    "original_split": r.original_split,
                    "sha256": r.sha256,
                }
            )

        per_class_counts[cls] = {
            "clean_groups": total_groups,
            "train": len(train_items),
            "valid": len(val_items),
            "test": len(test_items),
        }

    return {
        "dataset_root": str(dataset_root),
        "seed": seed,
        "hamming_threshold": hamming_threshold,
        "max_train_per_class": max_train_per_class,
        "max_val_per_class": max_val_per_class,
        "max_test_per_class": max_test_per_class,
        "unreadable_images": unreadable_count,
        "total_scanned_images": clustered["total_images"],
        "total_unique_groups": clustered["total_groups"],
        "conflict_group_count": clustered["conflict_group_count"],
        "conflict_image_count": clustered["conflict_image_count"],
        "conflict_groups": clustered["conflict_groups"],
        "class_names": class_names,
        "per_class_counts": per_class_counts,
        "split_totals": {k: len(v) for k, v in splits.items()},
        "splits": splits,
    }


def save_split_manifest(manifest: dict[str, Any], output_path: Path) -> Path:
    """Persist the split manifest JSON for exact reproducibility."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Strip absolute 'path' only if needed? Keeping both rel_path and path makes loading trivial.
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return output_path
