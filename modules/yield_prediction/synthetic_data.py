"""Synthetic fallback yield dataset generator (used ONLY when no real CSV exists)."""

from __future__ import annotations

import csv
import random
from pathlib import Path

from shared.config import SAMPLE_YIELD_CSV
from shared.districts import PUNJAB_DISTRICTS


def generate_synthetic_yield_csv(
    output_path: Path = SAMPLE_YIELD_CSV,
    seed: int = 42,
) -> Path:
    """Generate a clearly labeled SYNTHETIC district wheat yield CSV matching real schema."""
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    years = [f"{y}-{str(y + 1)[-2:]}" for y in range(2005, 2025)]

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "District",
                "Year",
                "Area('000 acres)",
                "Production('000 tonns)",
                "Yield(tonnes_per_acre)",
            ]
        )
        for d in PUNJAB_DISTRICTS.values():
            base_area = 180.0 if d.typical_system == "rainfed" else 420.0
            base_yield = 0.65 if d.typical_system == "rainfed" else 1.15
            for idx, yr in enumerate(years):
                area = round(base_area + rng.uniform(-25.0, 25.0), 1)
                trend = 0.008 * idx
                yld = max(0.30, base_yield + trend + rng.uniform(-0.10, 0.10))
                prod = round(area * yld, 1)
                writer.writerow([d.name_en, yr, area, prod, yld])
    return output_path
