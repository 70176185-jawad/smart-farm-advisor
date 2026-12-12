"""Unit tests for the region-independent satellite crop-monitoring data layer.

All temporary CSV inputs created inside these tests are TEST FIXTURES ONLY.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

import pandas as pd

from modules.satellite import (
    SatelliteDataNotFoundError,
    SatelliteSchemaError,
    build_satellite_feature_table,
    compute_season_date_bounds,
    get_region_config,
    list_region_ids,
    load_satellite_region_data,
    predict_yield_satellite_or_fallback,
)
from modules.satellite.loader import compare_duplicate_export_files
from modules.satellite.train_satellite_yield import SATELLITE_YIELD_MODEL_PATH
from shared.config import RAW_DATA_DIR


def _write_test_fixture_region_config(root: Path, yield_csv_path: Path) -> Path:
    """Write a minimal multi-region config (TEST FIXTURE ONLY)."""
    cfg = {
        "regions": {
            "test_pilot_wheat": {
                "region_id": "test_pilot_wheat",
                "display_name": {"en": "Test Pilot Wheat", "ur": "ٹیسٹ"},
                "crop": "wheat",
                "country": "Testland",
                "country_iso3": "TST",
                "admin_level": 2,
                "admin1_name": "TestProvince",
                "sowing_month": 11,
                "harvest_month": 4,
                "crosses_calendar_year": True,
                "season_window_months": [11, 12, 1, 2, 3, 4],
                "heat_stress": {"tmax_threshold_c": 32.0, "months": [3, 4]},
                "yield_csv": {
                    "path": str(yield_csv_path),
                    "columns": {
                        "district": "District",
                        "season": "Year",
                        "area": "Area('000 acres)",
                        "production": "Production('000 tonns)",
                        "yield": "Yield(tonnes_per_acre)",
                    },
                    "yield_to_t_ha_factor": 2.47105,
                    "excluded_districts": ["Islamabad"],
                    "require_non_null_columns": [
                        "Area('000 acres)",
                        "Production('000 tonns)",
                    ],
                    "district_aliases": {"Dera Ghazi Khan Dist": "Dera Ghazi Khan"},
                },
            }
        }
    }
    cfg_path = root / "regions_fixture.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    return cfg_path


class TestSatelliteDataLayer(unittest.TestCase):
    def test_real_regions_config_loads_punjab_pilot_and_calendar(self) -> None:
        ids = list_region_ids()
        self.assertIn("punjab_pakistan_wheat", ids)
        cfg = get_region_config("punjab_pakistan_wheat")
        self.assertEqual(cfg.crop, "wheat")
        self.assertEqual(cfg.sowing_month, 11)
        self.assertEqual(cfg.harvest_month, 4)
        self.assertEqual(cfg.season_window_months, (11, 12, 1, 2, 3, 4))
        self.assertEqual(cfg.heat_stress.tmax_threshold_c, 32.0)
        self.assertEqual(cfg.heat_stress.months, (3, 4))
        self.assertIn("Islamabad", cfg.yield_csv.excluded_districts)

        start_dt, end_dt = compute_season_date_bounds(cfg, "2000-01")
        self.assertEqual(start_dt, date(2000, 11, 1))
        self.assertEqual(end_dt, date(2001, 4, 30))

    def test_missing_satellite_files_raises_clear_error_no_synthetic_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            yield_csv = root / "yield_fixture.csv"
            yield_csv.write_text(
                "District,Year,Area('000 acres),Production('000 tonns),Yield(tonnes_per_acre)\n"
                "Multan,2000-01,400,480,1.2\n",
                encoding="utf-8",
            )
            cfg_path = _write_test_fixture_region_config(root, yield_csv)
            sat_root = root / "empty_satellite"
            sat_root.mkdir()

            with self.assertRaises(SatelliteDataNotFoundError) as ctx:
                load_satellite_region_data(
                    region_id="test_pilot_wheat",
                    satellite_root=sat_root,
                    config_path=cfg_path,
                )
            msg = str(ctx.exception)
            self.assertIn("No synthetic satellite data", msg)
            self.assertIn("export_features.js", msg)

    def test_schema_validation_rejects_bad_columns_and_kelvin_temps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            yield_csv = root / "yield_fixture.csv"
            yield_csv.write_text(
                "District,Year,Area('000 acres),Production('000 tonns),Yield(tonnes_per_acre)\n"
                "Multan,2000-01,400,480,1.2\n",
                encoding="utf-8",
            )
            cfg_path = _write_test_fixture_region_config(root, yield_csv)
            sat_dir = root / "sat" / "test_pilot_wheat"
            sat_dir.mkdir(parents=True)

            # TEST FIXTURE ONLY: invalid valid_pixel_fraction > 1.0
            (sat_dir / "ndvi_timeseries_test_pilot_wheat_2000-01.csv").write_text(
                "region_id,district,season,date,ndvi_mean,valid_pixel_fraction\n"
                "test_pilot_wheat,Multan,2000-01,2001-02-18,0.68,1.5\n",
                encoding="utf-8",
            )
            (sat_dir / "weather_monthly_test_pilot_wheat_2000-01.csv").write_text(
                "region_id,district,season,year,month,rain_mm,tmean_c,tmax_c\n"
                "test_pilot_wheat,Multan,2000-01,2001,2,10.0,15.0,22.0\n",
                encoding="utf-8",
            )
            with self.assertRaises(SatelliteSchemaError):
                load_satellite_region_data(
                    region_id="test_pilot_wheat",
                    satellite_root=root / "sat",
                    config_path=cfg_path,
                )

            # Fix NDVI, break Weather with unconverted Kelvin tmax_c = 305.0
            (sat_dir / "ndvi_timeseries_test_pilot_wheat_2000-01.csv").write_text(
                "region_id,district,season,date,ndvi_mean,valid_pixel_fraction\n"
                "test_pilot_wheat,Multan,2000-01,2001-02-18,0.68,0.92\n",
                encoding="utf-8",
            )
            (sat_dir / "weather_monthly_test_pilot_wheat_2000-01.csv").write_text(
                "region_id,district,season,year,month,rain_mm,tmean_c,tmax_c\n"
                "test_pilot_wheat,Multan,2000-01,2001,2,10.0,15.0,305.0\n",
                encoding="utf-8",
            )
            with self.assertRaises(SatelliteSchemaError):
                load_satellite_region_data(
                    region_id="test_pilot_wheat",
                    satellite_root=root / "sat",
                    config_path=cfg_path,
                )

    def test_batch_load_exclusions_missing_seasons_and_unmatched_districts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # TEST FIXTURE ONLY: includes excluded Islamabad, incomplete Chiniot 2000-01,
            # alias Dera Ghazi Khan, and unmatched Layyah
            yield_csv = root / "yield_fixture.csv"
            yield_csv.write_text(
                "District,Year,Area('000 acres),Production('000 tonns),Yield(tonnes_per_acre)\n"
                "Islamabad,2000-01,30,10,0.33\n"
                "Chiniot,2000-01,,,0.91\n"
                "Multan,2000-01,400,480,1.20\n"
                "Dera Ghazi Khan,2000-01,320,350,1.09\n"
                "Layyah,2000-01,280,310,1.10\n"
                "Multan,2001-02,410,500,1.22\n",
                encoding="utf-8",
            )
            cfg_path = _write_test_fixture_region_config(root, yield_csv)
            sat_dir = root / "sat" / "test_pilot_wheat"
            sat_dir.mkdir(parents=True)

            # TEST FIXTURE ONLY: only 2000-01 exported (2001-02 missing); boundary has 'Rahimyar Khan' (unmatched)
            (sat_dir / "ndvi_timeseries_test_pilot_wheat_2000-01.csv").write_text(
                "region_id,district,season,date,ndvi_mean,valid_pixel_fraction\n"
                "test_pilot_wheat,Multan,2000-01,2001-02-18,0.72,0.95\n"
                "test_pilot_wheat,Dera Ghazi Khan Dist,2000-01,2001-02-18,0.66,0.90\n"
                "test_pilot_wheat,Rahimyar Khan,2000-01,2001-02-18,0.61,0.88\n"
                "test_pilot_wheat,Islamabad,2000-01,2001-02-18,0.50,0.80\n",
                encoding="utf-8",
            )
            (sat_dir / "weather_monthly_test_pilot_wheat_2000-01.csv").write_text(
                "region_id,district,season,year,month,rain_mm,tmean_c,tmax_c\n"
                "test_pilot_wheat,Multan,2000-01,2000,11,2.0,19.0,27.0\n"
                "test_pilot_wheat,Multan,2000-01,2000,12,4.0,14.0,22.0\n"
                "test_pilot_wheat,Multan,2000-01,2001,1,6.0,12.0,19.0\n"
                "test_pilot_wheat,Multan,2000-01,2001,2,8.0,15.0,23.0\n"
                "test_pilot_wheat,Multan,2000-01,2001,3,10.0,21.0,30.0\n",
                encoding="utf-8",
            )

            buf = io.StringIO()
            with redirect_stdout(buf):
                report = load_satellite_region_data(
                    region_id="test_pilot_wheat",
                    satellite_root=root / "sat",
                    config_path=cfg_path,
                    verbose=True,
                )
            printed = buf.getvalue()

            self.assertFalse(report["is_synthetic"])
            self.assertEqual(report["yield_counts"]["excluded_territory_rows"], 1)
            self.assertEqual(report["yield_counts"]["excluded_incomplete_rows"], 1)
            self.assertNotIn("Islamabad", set(report["ndvi_df"]["district"]))
            self.assertEqual(report["missing_ndvi_seasons"], ["2001-02"])
            self.assertEqual(report["missing_weather_seasons"], ["2001-02"])
            self.assertEqual(report["missing_weather_months"], {"2000-01": [4]})

            dmap = report["district_mapping"]
            self.assertEqual(dmap["boundary_to_yield"]["Multan"], "Multan")
            self.assertEqual(dmap["boundary_to_yield"]["Dera Ghazi Khan Dist"], "Dera Ghazi Khan")
            self.assertIn("Layyah", dmap["unmatched_yield_districts"])
            self.assertIn("Rahimyar Khan", dmap["unmatched_boundary_districts"])
            self.assertIn("Layyah", printed)
            self.assertIn("Rahimyar Khan", printed)

    def test_duplicate_export_exclusion_and_comparison(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # TEST FIXTURE ONLY
            yield_csv = root / "yield_fixture.csv"
            yield_csv.write_text(
                "District,Year,Area('000 acres),Production('000 tonns),Yield(tonnes_per_acre)\n"
                "Multan,2005-06,400,480,1.20\n",
                encoding="utf-8",
            )
            cfg_path = _write_test_fixture_region_config(root, yield_csv)
            sat_dir = root / "sat" / "test_pilot_wheat"
            sat_dir.mkdir(parents=True)

            (sat_dir / "ndvi_timeseries_test_pilot_wheat_2005-06.csv").write_text(
                "region_id,district,season,date,ndvi_mean,valid_pixel_fraction\n"
                "test_pilot_wheat,Multan,2005-06,2005-11-17,0.320,0.95\n"
                "test_pilot_wheat,Multan,2005-06,2006-02-18,0.680,0.92\n",
                encoding="utf-8",
            )
            # TEST FIXTURE ONLY: simulated "(1)" duplicate export with small diff
            (sat_dir / "ndvi_timeseries_test_pilot_wheat_2005-06 (1).csv").write_text(
                "region_id,district,season,date,ndvi_mean,valid_pixel_fraction\n"
                "test_pilot_wheat,Multan,2005-06,2005-11-17,0.321,0.95\n"
                "test_pilot_wheat,Multan,2005-06,2006-02-18,0.680,0.92\n",
                encoding="utf-8",
            )
            (sat_dir / "weather_monthly_test_pilot_wheat_2005-06.csv").write_text(
                "region_id,district,season,year,month,rain_mm,tmean_c,tmax_c\n"
                "test_pilot_wheat,Multan,2005-06,2005,11,3.0,19.0,27.0\n",
                encoding="utf-8",
            )

            report = load_satellite_region_data(
                region_id="test_pilot_wheat",
                satellite_root=root / "sat",
                config_path=cfg_path,
                verbose=False,
            )
            # Duplicate file is NOT loaded into ndvi_df or ndvi_files
            self.assertEqual(len(report["ndvi_df"]), 2)
            self.assertEqual(len(report["ndvi_files"]), 1)

            dup_cmp = report["data_quality"]["duplicate_export_check"]
            self.assertEqual(dup_cmp["pair_count"], 1)
            self.assertEqual(dup_cmp["total_missing_in_original"], 0)
            self.assertEqual(dup_cmp["total_missing_in_duplicate"], 0)
            self.assertAlmostEqual(dup_cmp["overall_max_abs_diff_ndvi_mean"], 0.001, places=6)

            direct_cmp = compare_duplicate_export_files(
                region_id="test_pilot_wheat",
                satellite_root=root / "sat",
                prefix="ndvi_timeseries",
            )
            self.assertEqual(direct_cmp["pair_count"], 1)

    def test_lead_time_cutoff_and_causal_anomaly_no_leakage_plus_nan_interpolation(self) -> None:
        cfg = get_region_config("punjab_pakistan_wheat")
        # TEST FIXTURE ONLY: 4 seasons (2000-01..2003-04) for Multan with 11/12 composites and 1 cloud NaN
        ndvi_rows = []
        weather_rows = []
        yield_rows = []
        comp_dates = [
            (11, 16), (12, 3), (12, 19), (1, 1), (1, 17), (2, 2),
            (2, 18), (3, 6), (3, 22), (4, 7), (4, 23),
        ]
        for s_idx, y0 in enumerate([2000, 2001, 2002, 2003]):
            season = f"{y0}-{(y0 + 1) % 100:02d}"
            yield_rows.append(
                {
                    "__district": "Multan",
                    "__season": season,
                    "Area('000 acres)": 400.0 + s_idx * 10,
                    "__yield_t_ha": 2.9 + s_idx * 0.1,
                }
            )
            for m, d in comp_dates:
                cal_y = y0 if m >= 11 else y0 + 1
                ndvi_val = 0.25 + 0.05 * (1 if m in (11, 12) else 4 if m == 2 else 2) + 0.02 * s_idx
                # Inject one internal cloud-masked NaN in 2001-02 Jan 17
                if season == "2001-02" and (m, d) == (1, 17):
                    ndvi_val = float("nan")
                ndvi_rows.append(
                    {
                        "region_id": "punjab_pakistan_wheat",
                        "district": "Multan District",
                        "season": season,
                        "date": f"{cal_y}-{m:02d}-{d:02d}",
                        "ndvi_mean": ndvi_val,
                        "valid_pixel_fraction": 0.0 if pd.isna(ndvi_val) else 0.9,
                    }
                )
            for m in [11, 12, 1, 2, 3, 4]:
                cal_y = y0 if m >= 11 else y0 + 1
                weather_rows.append(
                    {
                        "region_id": "punjab_pakistan_wheat",
                        "district": "Multan District",
                        "season": season,
                        "year": cal_y,
                        "month": m,
                        "rain_mm": 5.0 + s_idx,
                        "tmean_c": 16.0 if m in (12, 1) else 25.0,
                        "tmax_c": 34.0 if m == 4 else 26.0,
                    }
                )

        ndvi_df = pd.DataFrame(ndvi_rows)
        weather_df = pd.DataFrame(weather_rows)
        yield_df = pd.DataFrame(yield_rows)
        bmap = {"Multan District": "Multan"}

        # Verify lead_m2 invariance when months 3 & 4 (Jan-Apr) are drastically altered
        ndvi_altered = ndvi_df.copy()
        ndvi_altered.loc[ndvi_altered["date"].str.contains("-03-|-04-"), "ndvi_mean"] = 0.99
        weather_altered = weather_df.copy()
        weather_altered.loc[weather_altered["month"].isin([1, 2, 3, 4]), "rain_mm"] = 999.0

        f_m2_orig, meta_m2 = build_satellite_feature_table(
            ndvi_df, weather_df, yield_df, cfg, bmap, cutoff_month_count=2
        )
        f_m2_alt, _ = build_satellite_feature_table(
            ndvi_altered, weather_altered, yield_df, cfg, bmap, cutoff_month_count=2
        )
        pd.testing.assert_frame_equal(f_m2_orig, f_m2_alt)
        self.assertEqual(meta_m2["interpolated_ndvi_total"], 0)

        # Verify full-season within-season cloud NaN interpolation count == 1 for 2001-02
        f_full_orig, meta_full = build_satellite_feature_table(
            ndvi_df, weather_df, yield_df, cfg, bmap, cutoff_month_count=6
        )
        self.assertEqual(meta_full["interpolated_ndvi_total"], 1)
        self.assertEqual(meta_full["interpolated_ndvi_per_season"].get("2001-02"), 1)

        # Verify causal anomaly: changing season 2003-04 must NOT change 2002-03 anomalies
        ndvi_future_edit = ndvi_df.copy()
        ndvi_future_edit.loc[ndvi_future_edit["season"] == "2003-04", "ndvi_mean"] = 0.95
        f_full_future, _ = build_satellite_feature_table(
            ndvi_future_edit, weather_df, yield_df, cfg, bmap, cutoff_month_count=6
        )
        row_2002_orig = f_full_orig[f_full_orig["season"] == "2002-03"].iloc[0]
        row_2002_fut = f_full_future[f_full_future["season"] == "2002-03"].iloc[0]
        self.assertAlmostEqual(
            float(row_2002_orig["ndvi_auc_anomaly"]),
            float(row_2002_fut["ndvi_auc_anomaly"]),
            places=8,
        )
        self.assertAlmostEqual(
            float(row_2002_orig["ndvi_peak_anomaly"]),
            float(row_2002_fut["ndvi_peak_anomaly"]),
            places=8,
        )

    def test_punjab_real_matching_and_trained_satellite_inference_paths(self) -> None:
        sat_punjab_dir = RAW_DATA_DIR / "satellite" / "punjab_pakistan_wheat"
        if not sat_punjab_dir.is_dir() or not SATELLITE_YIELD_MODEL_PATH.is_file():
            self.skipTest("Real Punjab satellite CSVs or trained bundle not present.")

        report = load_satellite_region_data("punjab_pakistan_wheat", verbose=False)
        dmap = report["district_mapping"]
        self.assertEqual(dmap["matched_count"], 34)
        self.assertEqual(len(dmap["boundary_to_yield"]), 34)
        self.assertEqual(
            sorted(dmap["unmatched_yield_districts"]),
            ["Chiniot", "Nankana Sahib"],
        )

        # Matched district -> satellite prediction + yield range + no boundary warning
        res_multan = predict_yield_satellite_or_fallback(
            district="Multan", lead_time="auto", lang="en"
        )
        self.assertEqual(res_multan["prediction_mode"], "satellite")
        self.assertFalse(res_multan["is_synthetic_model"])
        self.assertIsNone(res_multan["boundary_mismatch_warning"])
        self.assertEqual(len(res_multan["yield_range_t_ha"]), 2)
        self.assertLess(
            res_multan["yield_range_t_ha"][0], res_multan["adjusted_yield_t_ha"]
        )
        self.assertGreater(
            res_multan["yield_range_t_ha"][1], res_multan["adjusted_yield_t_ha"]
        )

        # Jhang -> satellite prediction WITH boundary mismatch warning
        res_jhang = predict_yield_satellite_or_fallback(
            district="Jhang", lead_time="lead_m3", lang="en"
        )
        self.assertEqual(res_jhang["prediction_mode"], "satellite")
        self.assertEqual(res_jhang["lead_time"], "lead_m3")
        self.assertIsNotNone(res_jhang["boundary_mismatch_warning"])

        # Chiniot -> automatic fallback to non-satellite district model
        res_chiniot = predict_yield_satellite_or_fallback(
            district="Chiniot", lead_time="auto", lang="en"
        )
        self.assertEqual(res_chiniot["prediction_mode"], "non_satellite_fallback")
        self.assertFalse(res_chiniot["is_synthetic_model"])
        self.assertIn("Chiniot", res_chiniot["fallback_reason"])
        self.assertEqual(len(res_chiniot["yield_range_t_ha"]), 2)


if __name__ == "__main__":
    unittest.main()
