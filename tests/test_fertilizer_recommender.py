"""Unit tests for Module 4: Rule-based Fertilizer Recommender."""

from __future__ import annotations

import unittest

from modules.fertilizer_recommender import recommend_fertilizer


class TestFertilizerRecommenderModule(unittest.TestCase):
    def test_irrigated_low_npk_and_high_ph_warning(self) -> None:
        res = recommend_fertilizer(
            organic_matter_pct=0.60,
            olsen_p_ppm=5.0,
            exchangeable_k_ppm=65.0,
            soil_ph=8.5,
            farming_system="irrigated",
            previous_crop="rice",
            area_value=2.0,
            area_unit="acres",
            lang="en",
        )
        self.assertEqual(res["soil_status"]["nitrogen"], "low")
        self.assertEqual(res["soil_status"]["phosphorus"], "low")
        self.assertEqual(res["soil_status"]["potassium"], "low")
        self.assertGreater(len(res["ph_warnings"]), 0)
        self.assertGreater(res["fertilizer_products"]["DAP"]["total_bags"], 0)
        self.assertGreater(res["fertilizer_products"]["Urea"]["total_bags"], 0)
        self.assertGreater(res["fertilizer_products"]["SOP"]["total_bags"], 0)
        # Rice rotation adds +12 kg/ha N -> 145 + 12 = 157 kg/ha
        self.assertAlmostEqual(res["nutrients_kg_per_ha"]["N"], 157.0, places=1)

    def test_fungal_disease_reduces_nitrogen_and_urdu_mode(self) -> None:
        baseline = recommend_fertilizer(
            organic_matter_pct=0.60,
            olsen_p_ppm=10.0,
            exchangeable_k_ppm=170.0,
            soil_ph=7.6,
            farming_system="irrigated",
            previous_crop="fallow",
            area_value=1.0,
            area_unit="acres",
            lang="ur",
        )
        with_rust = recommend_fertilizer(
            organic_matter_pct=0.60,
            olsen_p_ppm=10.0,
            exchangeable_k_ppm=170.0,
            soil_ph=7.6,
            farming_system="irrigated",
            previous_crop="fallow",
            area_value=1.0,
            area_unit="acres",
            detected_disease="Yellow Rust",
            lang="ur",
        )
        self.assertTrue(with_rust["disease_nitrogen_reduction_applied"])
        self.assertIsNotNone(with_rust["disease_nitrogen_note"])
        self.assertAlmostEqual(
            with_rust["nutrients_kg_per_ha"]["N"],
            round(baseline["nutrients_kg_per_ha"]["N"] * 0.80, 1),
            places=1,
        )
        self.assertEqual(with_rust["fertilizer_products"]["SOP"]["total_bags"], 0.0)


if __name__ == "__main__":
    unittest.main()
