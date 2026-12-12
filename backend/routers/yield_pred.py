"""Yield prediction API route."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.schemas.advisory import FieldYieldPredictionRequest, YieldPredictionRequest
from modules.satellite.field_estimator import FieldSatelliteFetchError
from shared.advisory_service import run_field_yield_advisory, run_yield_advisory

router = APIRouter(prefix="/api/v1/yield", tags=["Yield Prediction"])


@router.post("/predict")
def predict_wheat_yield(payload: YieldPredictionRequest) -> dict:
    """Predict district wheat yield (t/ha and maunds/acre) with disease & stress feedback."""
    try:
        return run_yield_advisory(
            district=payload.district,
            lead_time=payload.lead_time,
            area_thousand_acres=payload.area_thousand_acres,
            year_start=payload.year_start,
            lag1_yield_t_ha=payload.lag1_yield_t_ha,
            rolling3_yield_t_ha=payload.rolling3_yield_t_ha,
            crop=payload.crop,
            detected_disease=payload.detected_disease,
            disease_confidence=payload.disease_confidence,
            water_stress_level=payload.water_stress_level,
            lang=payload.lang,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/predict-field")
def predict_field_wheat_yield(payload: FieldYieldPredictionRequest) -> dict:
    """Predict district-calibrated wheat yield for a drawn satellite land polygon."""
    try:
        return run_field_yield_advisory(
            polygon_lon_lat=payload.polygon_lon_lat,
            district_override=payload.district_override,
            window_mode=payload.window_mode,
            crop=payload.crop,
            detected_disease=payload.detected_disease,
            disease_confidence=payload.disease_confidence,
            water_stress_level=payload.water_stress_level,
            lang=payload.lang,
        )
    except FieldSatelliteFetchError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
