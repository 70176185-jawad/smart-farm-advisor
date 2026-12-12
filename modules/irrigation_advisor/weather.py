"""Weather forecast clients and manual forecast normalization for Module 3."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import requests

from shared.districts import get_district

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherFetchError(RuntimeError):
    """Raised when live weather forecast retrieval fails."""


def fetch_open_meteo_forecast(
    district_id: str,
    days: int = 7,
    timeout_sec: float = 10.0,
) -> dict[str, Any]:
    """Fetch a 7-day daily weather forecast from Open-Meteo (free, no API key)."""
    district = get_district(district_id)
    params = {
        "latitude": district.latitude,
        "longitude": district.longitude,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,relative_humidity_2m_mean",
        "forecast_days": max(1, min(days, 14)),
        "timezone": "Asia/Karachi",
    }
    try:
        resp = requests.get(OPEN_METEO_URL, params=params, timeout=timeout_sec)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        raise WeatherFetchError(
            f"Could not fetch live Open-Meteo forecast for {district.name_en}: {exc}"
        ) from exc

    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    t_max_list = daily.get("temperature_2m_max") or []
    t_min_list = daily.get("temperature_2m_min") or []
    rain_list = daily.get("precipitation_sum") or []
    rh_list = daily.get("relative_humidity_2m_mean") or [60.0] * len(dates)

    if not dates or len(t_max_list) != len(dates) or len(t_min_list) != len(dates):
        raise WeatherFetchError("Open-Meteo returned incomplete daily forecast fields.")

    forecast_days: list[dict[str, Any]] = []
    for i, d_str in enumerate(dates):
        t_min = float(t_min_list[i])
        t_max = max(t_min, float(t_max_list[i]))
        rain = max(0.0, float(rain_list[i] if i < len(rain_list) and rain_list[i] is not None else 0.0))
        rh = float(rh_list[i] if i < len(rh_list) and rh_list[i] is not None else 60.0)
        forecast_days.append(
            {
                "date": d_str,
                "t_min_c": round(t_min, 1),
                "t_max_c": round(t_max, 1),
                "rainfall_mm": round(rain, 1),
                "humidity_pct": round(max(5.0, min(100.0, rh)), 1),
            }
        )

    return {
        "source": "open-meteo",
        "is_live": True,
        "district_id": district.id,
        "latitude": district.latitude,
        "longitude": district.longitude,
        "days": forecast_days,
    }


def normalize_manual_forecast(
    forecast_days: list[dict[str, Any]],
    start_date: date | None = None,
) -> list[dict[str, Any]]:
    """Validate and standardize manually entered forecast days for offline operation."""
    if not forecast_days:
        raise ValueError("At least 1 day of weather forecast data is required.")
    base = start_date or date.today()
    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(forecast_days):
        t_min = float(item["t_min_c"])
        t_max = float(item["t_max_c"])
        if t_max < t_min:
            t_min, t_max = t_max, t_min
        rain = max(0.0, float(item.get("rainfall_mm", 0.0)))
        rh = max(5.0, min(100.0, float(item.get("humidity_pct", 60.0))))
        d_str = str(item.get("date") or (base + timedelta(days=idx)).isoformat())
        normalized.append(
            {
                "date": d_str,
                "t_min_c": round(t_min, 1),
                "t_max_c": round(t_max, 1),
                "rainfall_mm": round(rain, 1),
                "humidity_pct": round(rh, 1),
            }
        )
    return normalized
