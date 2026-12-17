"""FAO-56 irrigation advisor and Open-Meteo weather forecast API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.schemas.advisory import IrrigationAdviceRequest
from modules.irrigation_advisor import WeatherFetchError, fetch_open_meteo_forecast
from shared.advisory_service import run_irrigation_advisory

router = APIRouter(prefix="/api/v1/irrigation", tags=["Irrigation Advisor"])


@router.get("/forecast")
def get_live_forecast(
    district_id: str = Query(..., examples=["multan"]),
    days: int = Query(default=7, ge=1, le=14),
    past_days: int = Query(default=0, ge=0, le=14),
    latitude: float | None = Query(default=None, ge=24.0, le=37.5),
    longitude: float | None = Query(default=None, ge=60.0, le=78.0),
) -> dict:
    """Fetch live 7-day daily weather forecast (and optional recent history) from Open-Meteo."""
    try:
        return fetch_open_meteo_forecast(
            district_id=district_id,
            days=days,
            past_days=past_days,
            latitude=latitude,
            longitude=longitude,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except WeatherFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/advise")
def irrigation_advise(payload: IrrigationAdviceRequest) -> dict:
    """Compute FAO-56 soil water balance and farmer-ready irrigation advice."""
    try:
        forecast_dicts = (
            [d.model_dump() for d in payload.forecast_days]
            if payload.forecast_days
            else None
        )
        return run_irrigation_advisory(
            district_id=payload.district_id,
            days_after_sowing=payload.days_after_sowing,
            soil_texture=payload.soil_texture,
            forecast_days=forecast_dicts,
            use_live_weather=payload.use_live_weather,
            days_since_last_irrigation=payload.days_since_last_irrigation,
            initial_depletion_mm=payload.initial_depletion_mm,
            field_area_acres=payload.field_area_acres,
            tubewell_lps=payload.tubewell_lps,
            irrigation_method=payload.irrigation_method,
            latitude=payload.latitude,
            longitude=payload.longitude,
            crop=payload.crop,
            detected_disease=payload.detected_disease,
            lang=payload.lang,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except WeatherFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
