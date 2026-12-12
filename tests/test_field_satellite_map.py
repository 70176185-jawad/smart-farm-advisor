"""Unit and API tests for the interactive satellite field map estimator.

All polygons and Sentinel-2 snapshot dictionaries inside this file are TEST FIXTURES ONLY.
"""

from __future__ import annotations

import unittest
from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from modules.satellite.field_estimator import (
    PUNJAB_36_COORDS,
    FieldSatelliteFetchError,
    compute_calibrated_field_metrics,
    nearest_punjab_district,
    polygon_area_and_centroid,
    select_stac_search_windows,
)


class TestFieldSatelliteEstimator(unittest.TestCase):
    def test_polygon_area_and_nearest_punjab_district(self) -> None:
        # TEST FIXTURE ONLY: ~100 m x 100 m (~2.47 acres) plot near Multan
        ring = [
            [71.5000, 30.1500],
            [71.50104, 30.1500],
            [71.50104, 30.15090],
            [71.5000, 30.15090],
            [71.5000, 30.1500],
        ]
        geom = polygon_area_and_centroid(ring)
        self.assertGreater(geom["area_acres"], 2.0)
        self.assertLess(geom["area_acres"], 3.0)
        self.assertAlmostEqual(geom["area_ha"], 1.0, delta=0.15)

        loc = nearest_punjab_district(geom["centroid_lat"], geom["centroid_lon"])
        self.assertEqual(loc["district"], "Multan")
        self.assertTrue(loc["within_punjab_bounds"])
        self.assertEqual(len(PUNJAB_36_COORDS), 36)

        # Too-small polygon must be rejected cleanly
        tiny = [
            [71.5000, 30.1500],
            [71.50002, 30.1500],
            [71.50002, 30.15002],
            [71.5000, 30.1500],
        ]
        with self.assertRaises(ValueError):
            polygon_area_and_centroid(tiny)

    def test_stac_window_selection_and_bounded_calibration(self) -> None:
        rabi_windows = select_stac_search_windows("peak_rabi", reference_date=date(2026, 12, 10))
        self.assertTrue(rabi_windows[0][0].startswith("2026-01-15"))

        # TEST FIXTURE ONLY: mock district baseline & Sentinel-2 metrics
        dist_res = {
            "district": "Multan",
            "adjusted_yield_t_ha": 4.0,
            "yield_range_t_ha": [3.6, 4.4],
            "prediction_mode": "satellite",
            "is_synthetic_model": False,
            "adjustments": [],
        }
        geom = {"area_m2": 40468.6, "area_ha": 4.047, "area_acres": 10.0, "centroid_lat": 30.15, "centroid_lon": 71.50}

        # Higher NDVI plot (+100% raw over surrounding, must be capped at +20%)
        snap_high = {
            "plot_ndvi_mean": 0.80,
            "surrounding_cropland_ndvi_mean": 0.40,
            "plot_valid_fraction": 0.98,
            "plot_vegetated_fraction": 0.95,
        }
        cal_high = compute_calibrated_field_metrics(dist_res, geom, snap_high, code="en")
        self.assertTrue(cal_high["field_ndvi_reliable"])
        self.assertEqual(cal_high["vigor_adjustment_applied_pct"], 20.0)
        self.assertAlmostEqual(cal_high["field_yield_t_ha"], 4.8, places=3)
        self.assertAlmostEqual(cal_high["total_expected_tonnes"], 4.8 * 4.047, delta=0.05)

        # Non-vegetated / bare land (NDVI 0.12) must trigger warning & apply 0% calibration
        snap_bare = {
            "plot_ndvi_mean": 0.12,
            "surrounding_cropland_ndvi_mean": 0.50,
            "plot_valid_fraction": 1.0,
            "plot_vegetated_fraction": 0.05,
        }
        cal_bare = compute_calibrated_field_metrics(dist_res, geom, snap_bare, code="en")
        self.assertFalse(cal_bare["field_ndvi_reliable"])
        self.assertEqual(cal_bare["vigor_adjustment_applied_pct"], 0.0)
        self.assertTrue(cal_bare["field_warnings"])

    def test_fastapi_predict_field_endpoint_and_fetch_error_status(self) -> None:
        client = TestClient(app)
        ring = [
            [71.478, 30.118],
            [71.482, 30.118],
            [71.482, 30.122],
            [71.478, 30.122],
            [71.478, 30.118],
        ]
        # TEST FIXTURE ONLY: mocked Sentinel-2 fetch so test runs cleanly offline
        fake_snap = {
            "source": "TEST FIXTURE",
            "window_label": "Peak Rabi 2025-26",
            "scene_id": "S2B_TEST_SCENE",
            "scene_date": "2026-02-28",
            "scene_cloud_cover_pct": 1.5,
            "plot_pixel_count": 1700,
            "plot_valid_fraction": 0.99,
            "plot_vegetated_fraction": 0.92,
            "plot_ndvi_mean": 0.62,
            "plot_ndvi_p90": 0.74,
            "surrounding_cropland_ndvi_mean": 0.56,
            "ndvi_preview_png_b64": "",
        }
        with patch(
            "modules.satellite.field_estimator.fetch_sentinel2_field_snapshot",
            return_value=fake_snap,
        ):
            resp = client.post(
                "/api/v1/yield/predict-field",
                json={"polygon_lon_lat": ring, "window_mode": "peak_rabi", "lang": "en"},
            )
            self.assertEqual(resp.status_code, 200, resp.text)
            body = resp.json()
            self.assertEqual(body["estimation_type"], "district_calibrated_field_estimate")
            self.assertEqual(body["district_used"], "Multan")
            self.assertGreater(body["total_expected_maunds"], 0)
            self.assertFalse(body["is_synthetic_model"])

        # Real fetch failure must return HTTP 502 (never synthetic NDVI)
        with patch(
            "modules.satellite.field_estimator.fetch_sentinel2_field_snapshot",
            side_effect=FieldSatelliteFetchError("Network unavailable"),
        ):
            resp_err = client.post(
                "/api/v1/yield/predict-field",
                json={"polygon_lon_lat": ring, "window_mode": "peak_rabi", "lang": "en"},
            )
            self.assertEqual(resp_err.status_code, 502)

    def test_freehand_draw_control_renders_inside_streamlit_folium(self) -> None:
        import folium
        from folium.plugins import Draw
        from streamlit_folium import _get_map_string

        from frontend.views.yield_view import _FreehandDrawControl

        m = folium.Map(location=[30.1575, 71.5249], zoom_start=12)
        Draw(export=False).add_to(m)
        _FreehandDrawControl(label="Freehand Draw", tooltip="Drag cursor").add_to(m)
        m.get_root().render()
        js = _get_map_string(m)
        self.assertIn("draw:created", js)
        self.assertIn("Freehand Draw", js)
        self.assertIn("map_div", js)


if __name__ == "__main__":
    unittest.main()
