"""Weather forecast clients and manual forecast normalization for Module 3."""

from __future__ import annotations

from datetime import date, datetime, timedelta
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
    past_days: int = 0,
    latitude: float | None = None,
    longitude: float | None = None,
) -> dict[str, Any]:
    """Fetch daily forecast (and optional recent history) from Open-Meteo."""
    district = get_district(district_id)
    lat = float(latitude) if latitude is not None else district.latitude
    lon = float(longitude) if longitude is not None else district.longitude
    clamped_days = max(1, min(int(days), 14))
    clamped_past = max(0, min(int(past_days), 14))

    params: dict[str, Any] = {
        "latitude": lat,
        "longitude": lon,
        "daily": (
            "temperature_2m_max,temperature_2m_min,precipitation_sum,"
            "relative_humidity_2m_mean,wind_speed_10m_max,et0_fao_evapotranspiration"
        ),
        "forecast_days": clamped_days,
        "timezone": "Asia/Karachi",
    }
    if clamped_past > 0:
        params["past_days"] = clamped_past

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
    wind_list = daily.get("wind_speed_10m_max") or [None] * len(dates)
    et0_list = daily.get("et0_fao_evapotranspiration") or [None] * len(dates)

    if not dates or len(t_max_list) != len(dates) or len(t_min_list) != len(dates):
        raise WeatherFetchError("Open-Meteo returned incomplete daily forecast fields.")

    all_rows: list[dict[str, Any]] = []
    for i, d_str in enumerate(dates):
        t_min = float(t_min_list[i])
        t_max = max(t_min, float(t_max_list[i]))
        rain = max(
            0.0,
            float(rain_list[i] if i < len(rain_list) and rain_list[i] is not None else 0.0),
        )
        rh = float(rh_list[i] if i < len(rh_list) and rh_list[i] is not None else 60.0)
        wind_raw = wind_list[i] if i < len(wind_list) else None
        et0_raw = et0_list[i] if i < len(et0_list) else None

        row: dict[str, Any] = {
            "date": d_str,
            "t_min_c": round(t_min, 1),
            "t_max_c": round(t_max, 1),
            "rainfall_mm": round(rain, 1),
            "humidity_pct": round(max(5.0, min(100.0, rh)), 1),
        }
        if wind_raw is not None:
            row["wind_speed_kmh"] = round(max(0.0, float(wind_raw)), 1)
        if et0_raw is not None:
            row["et0_fao_mm"] = round(max(0.0, float(et0_raw)), 2)
        all_rows.append(row)

    if clamped_past > 0 and len(all_rows) > clamped_days:
        split_idx = len(all_rows) - clamped_days
        past_rows = all_rows[:split_idx]
        forecast_days = all_rows[split_idx:]
    else:
        past_rows = []
        forecast_days = all_rows

    return {
        "source": "open-meteo",
        "is_live": True,
        "district_id": district.id,
        "latitude": round(lat, 5),
        "longitude": round(lon, 5),
        "past_days": past_rows,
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
        raw_date = item.get("date")
        if raw_date:
            datetime.fromisoformat(str(raw_date))
            d_str = str(raw_date)
        else:
            d_str = (base + timedelta(days=idx)).isoformat()

        row: dict[str, Any] = {
            "date": d_str,
            "t_min_c": round(t_min, 1),
            "t_max_c": round(t_max, 1),
            "rainfall_mm": round(rain, 1),
            "humidity_pct": round(rh, 1),
        }
        if item.get("wind_speed_kmh") is not None:
            row["wind_speed_kmh"] = round(max(0.0, float(item["wind_speed_kmh"])), 1)
        if item.get("et0_fao_mm") is not None:
            row["et0_fao_mm"] = round(max(0.0, float(item["et0_fao_mm"])), 2)
        normalized.append(row)
    return normalized
