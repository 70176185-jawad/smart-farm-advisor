"""End-to-end FastAPI & cross-module feedback integration tests."""

from __future__ import annotations

import io
import unittest

from PIL import Image

try:
    from fastapi.testclient import TestClient

    from backend.main import app
    from shared.config import DISEASE_MODEL_PATH, YIELD_MODEL_PATH

    HAS_API = True
except ImportError:
    HAS_API = False


@unittest.skipUnless(HAS_API, "FastAPI and dependencies are required for API tests.")
class TestFastAPIEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_health_and_system_status(self) -> None:
        r_health = self.client.get("/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertEqual(r_health.json()["pilot_crop"], "wheat")

        r_status = self.client.get("/api/v1/system/status", params={"lang": "ur"})
        self.assertEqual(r_status.status_code, 200)
        body = r_status.json()
        self.assertEqual(body["pilot_crop"], "wheat")
        self.assertIn("data_sources", body)
        self.assertGreaterEqual(len(body["districts"]), 8)

    def test_irrigation_and_fertilizer_endpoints_en_ur(self) -> None:
        irr_payload = {
            "district_id": "multan",
            "days_after_sowing": 45,
            "soil_texture": "loam",
            "days_since_last_irrigation": 18,
            "use_live_weather": False,
            "field_area_acres": 4.0,
            "tubewell_lps": 28.3,
            "irrigation_method": "laser_flood",
            "forecast_days": [
                {
                    "date": f"2026-12-{6 + i:02d}",
                    "t_min_c": 10.0,
                    "t_max_c": 24.0,
                    "rainfall_mm": 0.0,
                    "humidity_pct": 80.0,
                    "wind_speed_kmh": 14.0,
                }
                for i in range(7)
            ],
            "crop": "wheat",
            "detected_disease": "Yellow Rust",
            "lang": "ur",
        }
        r_irr = self.client.post("/api/v1/irrigation/advise", json=irr_payload)
        self.assertEqual(r_irr.status_code, 200)
        irr_data = r_irr.json()
        self.assertTrue(irr_data["high_humidity_disease_risk"])
        self.assertIsNotNone(irr_data["disease_irrigation_note"])
        self.assertIn("delivery", irr_data)
        self.assertEqual(irr_data["delivery"]["field_area_acres"], 4.0)
        self.assertEqual(len(irr_data["farmer_checklist"]), 3)

        fert_payload = {
            "organic_matter_pct": 0.7,
            "olsen_p_ppm": 6.0,
            "exchangeable_k_ppm": 100.0,
            "soil_ph": 8.3,
            "farming_system": "irrigated",
            "previous_crop": "rice",
            "area_value": 2.0,
            "area_unit": "acres",
            "detected_disease": "Yellow Rust",
            "lang": "en",
        }
        r_fert = self.client.post("/api/v1/fertilizer/recommend", json=fert_payload)
        self.assertEqual(r_fert.status_code, 200)
        self.assertTrue(r_fert.json()["disease_nitrogen_reduction_applied"])

    def test_disease_and_yield_endpoints_when_models_exist(self) -> None:
        if DISEASE_MODEL_PATH.is_file():
            buf = io.BytesIO()
            Image.new("RGB", (160, 160), (80, 140, 60)).save(buf, format="PNG")
            buf.seek(0)
            r_dis = self.client.post(
                "/api/v1/disease/predict",
                params={"lang": "en", "confidence_threshold": 0.99},
                files={"file": ("leaf.png", buf.getvalue(), "image/png")},
            )
            self.assertEqual(r_dis.status_code, 200)
            d_body = r_dis.json()
            self.assertEqual(len(d_body["top_predictions"]), 3)
            self.assertTrue(d_body["is_uncertain"])

        if YIELD_MODEL_PATH.is_file():
            r_yld = self.client.post(
                "/api/v1/yield/predict",
                json={
                    "district": "Multan",
                    "detected_disease": "Yellow Rust",
                    "water_stress_level": "moderate",
                    "lang": "en",
                },
            )
            self.assertEqual(r_yld.status_code, 200)
            y_body = r_yld.json()
            self.assertLess(y_body["adjusted_yield_t_ha"], y_body["base_yield_t_ha"])


if __name__ == "__main__":
    unittest.main()
