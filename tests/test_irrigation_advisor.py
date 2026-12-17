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

    @patch("modules.irrigation_advisor.weather.requests.get")
    def test_open_meteo_past_days_split_and_penman_et0(self, mock_get: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "daily": {
                "time": ["2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"],
                "temperature_2m_min": [8.0, 9.0, 9.5, 10.0],
                "temperature_2m_max": [21.0, 22.0, 23.0, 23.5],
                "precipitation_sum": [12.0, 8.0, 0.0, 0.0],
                "relative_humidity_2m_mean": [75.0, 72.0, 62.0, 60.0],
                "wind_speed_10m_max": [10.0, 12.0, 15.0, 26.5],
                "et0_fao_evapotranspiration": [2.1, 2.2, 2.5, 2.6],
            }
        }
        mock_get.return_value = mock_resp

        res = fetch_open_meteo_forecast("multan", days=2, past_days=2)
        self.assertEqual(len(res["past_days"]), 2)
        self.assertEqual(len(res["days"]), 2)
        self.assertEqual(res["past_days"][0]["rainfall_mm"], 12.0)
        self.assertEqual(res["days"][1]["wind_speed_kmh"], 26.5)
        self.assertEqual(res["days"][1]["et0_fao_mm"], 2.6)

        adv = advise_irrigation(
            district_id="multan",
            days_after_sowing=112,
            soil_texture="loam",
            forecast_days=res["days"],
            past_days=res["past_days"],
            days_since_last_irrigation=10,
            field_area_acres=4.0,
            tubewell_lps=28.3,
            irrigation_method="laser_flood",
            lang="en",
        )
        self.assertEqual(adv["history_mode"], "open_meteo_past_weather")
        self.assertEqual(adv["past_rain_mm"], 20.0)
        self.assertTrue(adv["lodging_risk"])
        self.assertIsNotNone(adv["lodging_warning"])
        self.assertEqual(adv["et0_method"], "Open-Meteo FAO-56 Penman-Monteith")

    def test_farmer_delivery_tubewell_hours_and_checklist(self) -> None:
        flood = advise_irrigation(
            district_id="multan",
            days_after_sowing=45,
            soil_texture="loam",
            forecast_days=_make_forecast(rain_mm=0.0),
            initial_depletion_mm=65.0,
            field_area_acres=5.0,
            tubewell_lps=28.3,
            irrigation_method="flood",
            lang="en",
        )
        laser = advise_irrigation(
            district_id="multan",
            days_after_sowing=45,
            soil_texture="loam",
            forecast_days=_make_forecast(rain_mm=0.0),
            initial_depletion_mm=65.0,
            field_area_acres=5.0,
            tubewell_lps=28.3,
            irrigation_method="laser_flood",
            lang="ur",
        )
        self.assertEqual(flood["action_code"], "irrigate_now")
        self.assertGreater(flood["delivery"]["tubewell_hours_total"], laser["delivery"]["tubewell_hours_total"])
        self.assertAlmostEqual(flood["delivery"]["net_depth_inches"], flood["recommended_depth_mm"] / 25.4, places=1)
        self.assertEqual(len(flood["farmer_checklist"]), 3)
        self.assertEqual(len(laser["farmer_checklist"]), 3)


if __name__ == "__main__":
    unittest.main()
