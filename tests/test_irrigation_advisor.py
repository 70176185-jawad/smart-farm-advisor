"""Unit tests for Module 3: Rule-based FAO-56 Irrigation Advisor."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from modules.irrigation_advisor import (
    WeatherFetchError,
    advise_irrigation,
    compute_hargreaves_et0,
    fetch_open_meteo_forecast,
    get_wheat_stage_parameters,
    normalize_manual_forecast,
)


def _make_forecast(rain_mm: float = 0.0, humidity_pct: float = 55.0) -> list[dict]:
    return normalize_manual_forecast(
        [
            {
                "date": f"2026-12-{6 + i:02d}",
                "t_min_c": 9.0,
                "t_max_c": 23.0,
                "rainfall_mm": rain_mm if i == 0 else 0.0,
                "humidity_pct": humidity_pct,
            }
            for i in range(7)
        ]
    )


class TestIrrigationAdvisorModule(unittest.TestCase):
    def test_et0_and_kc_stages(self) -> None:
        et0 = compute_hargreaves_et0(t_min_c=10.0, t_max_c=24.0, latitude_deg=30.15, day_of_year=45)
        self.assertGreater(et0, 1.5)
        self.assertLess(et0, 7.0)

        init_stage = get_wheat_stage_parameters(10)
        mid_stage = get_wheat_stage_parameters(80)
        late_stage = get_wheat_stage_parameters(145)
        self.assertAlmostEqual(init_stage["kc"], 0.35, places=2)
        self.assertAlmostEqual(mid_stage["kc"], 1.15, places=2)
        self.assertLess(late_stage["kc"], 0.40)

    def test_irrigate_now_vs_delay_rain_and_maturity(self) -> None:
        dry = advise_irrigation(
            district_id="multan",
            days_after_sowing=21,
            soil_texture="sandy_loam",
            forecast_days=_make_forecast(rain_mm=0.0),
            initial_depletion_mm=30.0,
            lang="en",
        )
        self.assertEqual(dry["action_code"], "irrigate_now")
        self.assertGreater(dry["recommended_depth_mm"], 0)
        self.assertIsNotNone(dry["critical_stage_alert"])

        rainy = advise_irrigation(
            district_id="multan",
            days_after_sowing=21,
            soil_texture="sandy_loam",
            forecast_days=_make_forecast(rain_mm=25.0),
            initial_depletion_mm=30.0,
            lang="ur",
        )
        self.assertEqual(rainy["action_code"], "delay_rain")
        self.assertEqual(rainy["recommended_depth_mm"], 0.0)

        mature = advise_irrigation(
            district_id="multan",
            days_after_sowing=135,
            soil_texture="loam",
            forecast_days=_make_forecast(),
            initial_depletion_mm=60.0,
            lang="en",
        )
        self.assertEqual(mature["action_code"], "stop_maturity")

    def test_humidity_disease_risk_and_fungal_feedback(self) -> None:
        res = advise_irrigation(
            district_id="lahore",
            days_after_sowing=75,
            soil_texture="loam",
            forecast_days=_make_forecast(rain_mm=0.0, humidity_pct=84.0),
            initial_depletion_mm=25.0,
            detected_disease="Yellow Rust",
            lang="en",
        )
        self.assertTrue(res["high_humidity_disease_risk"])
        self.assertIsNotNone(res["disease_risk_warning"])
        self.assertIsNotNone(res["disease_irrigation_note"])

    @patch("modules.irrigation_advisor.weather.requests.get")
    def test_live_open_meteo_parser_and_error(self, mock_get: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "daily": {
                "time": ["2026-12-06", "2026-12-07"],
                "temperature_2m_min": [9.5, 10.0],
                "temperature_2m_max": [22.5, 23.0],
                "precipitation_sum": [0.0, 2.5],
                "relative_humidity_2m_mean": [62.0, 70.0],
            }
        }
        mock_get.return_value = mock_resp

        forecast = fetch_open_meteo_forecast("multan", days=2)
        self.assertEqual(forecast["source"], "open-meteo")
        self.assertEqual(len(forecast["days"]), 2)
        self.assertEqual(forecast["days"][1]["rainfall_mm"], 2.5)

        mock_get.side_effect = OSError("network offline")
        with self.assertRaises(WeatherFetchError):
            fetch_open_meteo_forecast("multan")


if __name__ == "__main__":
    unittest.main()
