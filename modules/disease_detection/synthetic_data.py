"""Synthetic wheat leaf image generator for Module 1 (demo/testing only)."""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from shared.config import SAMPLE_DISEASE_DIR

SYNTHETIC_CLASSES: tuple[str, ...] = (
    "Healthy",
    "Yellow_Rust",
    "Brown_Rust",
    "Septoria_Leaf_Blotch",
)


def _draw_leaf_base(size: int, rng: random.Random) -> tuple[Image.Image, ImageDraw.ImageDraw, tuple[int, int, int, int]]:
    """Create a synthetic wheat leaf blade on a soil/sky background."""
    bg_r = rng.randint(55, 95)
    bg_g = rng.randint(45, 75)
    bg_b = rng.randint(30, 55)
    img = Image.new("RGB", (size, size), (bg_r, bg_g, bg_b))
    draw = ImageDraw.Draw(img)

    # Leaf bounding geometry (diagonal or vertical blade)
    x0 = rng.randint(int(size * 0.16), int(size * 0.28))
    x1 = rng.randint(int(size * 0.72), int(size * 0.84))
    y0 = rng.randint(4, int(size * 0.10))
    y1 = rng.randint(int(size * 0.90), size - 4)

    leaf_green = (
        rng.randint(55, 85),
        rng.randint(125, 168),
        rng.randint(40, 70),
    )
    mid_x = (x0 + x1) // 2
    polygon = [
        (mid_x + rng.randint(-6, 6), y0),
        (x1, (y0 + y1) // 2 + rng.randint(-8, 8)),
        (mid_x + rng.randint(-6, 6), y1),
        (x0, (y0 + y1) // 2 + rng.randint(-8, 8)),
    ]
    draw.polygon(polygon, fill=leaf_green)

    # Midrib vein
    draw.line(
        [(mid_x, y0 + 6), (mid_x, y1 - 6)],
        fill=(min(leaf_green[0] + 25, 255), min(leaf_green[1] + 30, 255), leaf_green[2]),
        width=max(1, size // 64),
    )
    return img, draw, (x0 + 8, y0 + 12, x1 - 8, y1 - 12)


def _generate_class_image(class_name: str, size: int, rng: random.Random) -> Image.Image:
    """Render one synthetic wheat leaf image with class-distinctive patterns."""
    img, draw, (lx0, ly0, lx1, ly1) = _draw_leaf_base(size, rng)

    if class_name == "Healthy":
        # Subtle parallel healthy leaf veins
        for x in range(lx0 + 6, lx1 - 6, max(6, size // 18)):
            draw.line([(x, ly0 + 10), (x, ly1 - 10)], fill=(75, 155, 58), width=1)

    elif class_name == "Yellow_Rust":
        # Bright yellow-orange linear pustule stripes parallel to leaf veins
        stripe_count = rng.randint(6, 10)
        for _ in range(stripe_count):
            sx = rng.randint(lx0 + 4, lx1 - 4)
            sy_start = rng.randint(ly0, (ly0 + ly1) // 2)
            sy_end = rng.randint(sy_start + size // 5, ly1)
            for py in range(sy_start, sy_end, max(4, size // 28)):
                r = rng.randint(225, 255)
                g = rng.randint(180, 225)
                b = rng.randint(10, 45)
                rad = rng.randint(2, max(3, size // 42))
                draw.ellipse([(sx - rad, py - rad), (sx + rad, py + rad)], fill=(r, g, b))

    elif class_name == "Brown_Rust":
        # Scattered oval reddish-brown pustules (not aligned in stripes)
        pustule_count = rng.randint(18, 32)
        for _ in range(pustule_count):
            px = rng.randint(lx0 + 4, lx1 - 4)
            py = rng.randint(ly0 + 4, ly1 - 4)
            rx = rng.randint(2, max(3, size // 34))
            ry = rng.randint(3, max(4, size // 28))
            color = (rng.randint(135, 180), rng.randint(55, 88), rng.randint(20, 42))
            draw.ellipse([(px - rx, py - ry), (px + rx, py + ry)], fill=color)

    elif class_name == "Septoria_Leaf_Blotch":
        # Irregular tan/brown necrotic blotches with tiny black pycnidia specks
        blotch_count = rng.randint(4, 7)
        for _ in range(blotch_count):
            bx = rng.randint(lx0 + 8, lx1 - 8)
            by = rng.randint(ly0 + 8, ly1 - 8)
            bw = rng.randint(size // 12, size // 6)
            bh = rng.randint(size // 10, size // 5)
            tan_color = (rng.randint(150, 185), rng.randint(120, 150), rng.randint(70, 98))
            draw.ellipse([(bx - bw, by - bh), (bx + bw, by + bh)], fill=tan_color)
            # Tiny dark pycnidia dots inside each necrotic blotch
            for _ in range(rng.randint(4, 9)):
                dx = rng.randint(bx - bw // 2, bx + bw // 2)
                dy = rng.randint(by - bh // 2, by + bh // 2)
                draw.rectangle([(dx, dy), (dx + 2, dy + 2)], fill=(25, 22, 18))

    if rng.random() < 0.4:
        img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    return img


def generate_synthetic_disease_dataset(
    output_dir: Path = SAMPLE_DISEASE_DIR,
    images_per_class: int = 30,
    image_size: int = 160,
    seed: int = 42,
    overwrite: bool = False,
) -> Path:
    """Generate a clearly labeled SYNTHETIC wheat leaf dataset for CPU testing/demo."""
    rng = random.Random(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    notice_path = output_dir / "SYNTHETIC_DATA_NOTICE.txt"
    notice_path.write_text(
        "SYNTHETIC DATASET — FOR PIPELINE TESTING AND DEMO ONLY.\n"
        "Do NOT report accuracy, precision, recall, or confusion matrices from this dataset as real-world results.\n"
        "Place real wheat leaf ImageFolder classes under data/raw/disease_images/ to train on real data.\n",
        encoding="utf-8",
    )

    for cls in SYNTHETIC_CLASSES:
        cls_dir = output_dir / cls
        cls_dir.mkdir(parents=True, exist_ok=True)
        existing = list(cls_dir.glob("*.png"))
        if len(existing) >= images_per_class and not overwrite:
            continue
        for idx in range(images_per_class):
            img = _generate_class_image(cls, image_size, rng)
            img.save(cls_dir / f"synthetic_{cls.lower()}_{idx:03d}.png")

    return output_dir
