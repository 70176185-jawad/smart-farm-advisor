"""Frontend API client calling FastAPI with transparent local-service fallback."""

from __future__ import annotations

from typing import Any

import requests

from shared import advisory_service
from shared.config import BACKEND_URL


def check_backend_health(timeout_sec: float = 1.5) -> bool:
    """Return True if the FastAPI backend is reachable."""
    try:
        resp = requests.get(f"{BACKEND_URL}/health", timeout=timeout_sec)
        return resp.status_code == 200
    except Exception:
        return False


def get_system_status(lang: str = "en") -> dict[str, Any]:
    try:
        resp = requests.get(
            f"{BACKEND_URL}/api/v1/system/status", params={"lang": lang}, timeout=3.0
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return advisory_service.get_system_status(lang=lang)


def predict_disease_api(
    image_bytes: bytes,
    filename: str,
    lang: str = "en",
) -> dict[str, Any]:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/disease/predict",
            params={"lang": lang},
            files={"file": (filename, image_bytes, "image/png")},
            timeout=20.0,
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return advisory_service.run_disease_advisory(image_input=image_bytes, lang=lang)


def predict_yield_api(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/yield/predict", json=payload, timeout=10.0
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return advisory_service.run_yield_advisory(**payload)


def predict_field_yield_api(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/yield/predict-field", json=payload, timeout=45.0
        )
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code >= 400:
            detail = resp.json().get("detail", resp.text)
            raise RuntimeError(detail)
    except requests.RequestException:
        pass
    return advisory_service.run_field_yield_advisory(**payload)


def fetch_forecast_api(district_id: str, days: int = 7) -> dict[str, Any]:
    try:
        resp = requests.get(
            f"{BACKEND_URL}/api/v1/irrigation/forecast",
            params={"district_id": district_id, "days": days},
            timeout=12.0,
        )
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code >= 400:
            detail = resp.json().get("detail", resp.text)
            raise RuntimeError(detail)
    except requests.RequestException:
        pass
    from modules.irrigation_advisor import fetch_open_meteo_forecast

    return fetch_open_meteo_forecast(district_id=district_id, days=days)


def advise_irrigation_api(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/irrigation/advise", json=payload, timeout=15.0
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return advisory_service.run_irrigation_advisory(**payload)


def recommend_fertilizer_api(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/fertilizer/recommend", json=payload, timeout=10.0
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return advisory_service.run_fertilizer_advisory(**payload)
