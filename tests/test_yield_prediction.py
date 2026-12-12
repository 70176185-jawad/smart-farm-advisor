"""Unit tests for Module 2: Wheat Yield Prediction."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

try:
    import joblib  # noqa: F401
    import pandas  # noqa: F401
    import sklearn  # noqa: F401
    import xgboost  # noqa: F401

    HAS_ML = True
except ImportError:
    HAS_ML = False

if HAS_ML:
    from modules.yield_prediction import clear_yield_cache, predict_yield
    from modules.yield_prediction.train import (
        ACRES_PER_HECTARE,
        load_and_prepare_yield_dataframe,
        train_yield_model,
    )


@unittest.skipUnless(HAS_ML, "pandas, scikit-learn, xgboost, and joblib are required.")
class TestYieldPredictionModule(unittest.TestCase):
    def setUp(self) -> None:
        clear_yield_cache()

    def tearDown(self) -> None:
        clear_yield_cache()

    def test_dataframe_preparation_and_unit_conversion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "sample.csv"
            csv_path.write_text(
                "District,Year,Area('000 acres),Production('000 tonns),Yield(tonnes_per_acre)\n"
                "Multan,2017-18,390,448.5,1.15\n"
                "Multan,2018-19,400,480,1.2\n"
                "Multan,2019-20,410,512.5,1.25\n"
                "Islamabad,2018-19,30,24,0.8\n"
                "Islamabad,2019-20,30,27,0.9\n"
                "Chiniot,2000-01,,,0.91\n",
                encoding="utf-8",
            )
            df, stats = load_and_prepare_yield_dataframe(csv_path)
            self.assertEqual(stats["excluded_territory_rows"], 2)
            self.assertNotIn("Islamabad", set(df["district"]))
            self.assertEqual(stats["excluded_missing_or_invalid_rows"], 1)
            self.assertEqual(stats["initial_rows_dropped_for_lag2"], 2)
            self.assertEqual(len(df), 1)
            self.assertAlmostEqual(df.loc[0, "yield_t_ha"], 1.25 * ACRES_PER_HECTARE, places=4)
            self.assertAlmostEqual(df.loc[0, "lag1_yield_t_ha"], 1.2 * ACRES_PER_HECTARE, places=4)
            self.assertAlmostEqual(df.loc[0, "lag2_yield_t_ha"], 1.15 * ACRES_PER_HECTARE, places=4)
            self.assertAlmostEqual(df.loc[0, "delta_yield_t_ha"], 0.05 * ACRES_PER_HECTARE, places=4)

    def test_synthetic_fallback_train_and_feedback_adjustments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / "raw_empty"
            raw_dir.mkdir()
            sample_csv = root / "sample.csv"
            model_path = root / "yield_model.joblib"
            meta_path = root / "yield_meta.json"
            stats_path = root / "yield_stats.json"

            summary = train_yield_model(
                raw_dir=raw_dir,
                sample_csv=sample_csv,
                model_path=model_path,
                metadata_path=meta_path,
                district_stats_path=stats_path,
                test_years=3,
                val_years=2,
                seed=42,
            )
            self.assertTrue(summary["is_synthetic"])
            self.assertIn("previous_year_district_yield", summary["baselines"])
            self.assertIn("historical_mean_up_to_prior_year", summary["baselines"])
            self.assertIn("random_forest_delta", summary["model_comparison"])
            self.assertIn("xgboost_delta", summary["model_comparison"])
            self.assertIn("ridge_delta", summary["model_comparison"])
            self.assertIn("rmse_maunds_acre", summary["best_metrics"])
            self.assertIn("rmse_t_ha", summary["best_metrics"])
            self.assertIn("mae_t_ha", summary["best_metrics"])
            self.assertIn("r2", summary["best_metrics"])

            base = predict_yield(
                district="Multan",
                lang="en",
                model_path=model_path,
                district_stats_path=stats_path,
                metadata_path=meta_path,
            )
            stressed = predict_yield(
                district="Multan",
                detected_disease="Yellow Rust",
                water_stress_level="high",
                lang="ur",
                model_path=model_path,
                district_stats_path=stats_path,
                metadata_path=meta_path,
            )
            self.assertLess(stressed["adjusted_yield_t_ha"], base["base_yield_t_ha"])
            self.assertEqual(len(stressed["adjustments"]), 2)
            self.assertTrue(stressed["is_synthetic_model"])


if __name__ == "__main__":
    unittest.main()
