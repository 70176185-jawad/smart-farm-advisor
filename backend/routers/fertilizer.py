"""Rule-based fertilizer recommendation API route."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.schemas.advisory import FertilizerRequest
from shared.advisory_service import run_fertilizer_advisory

router = APIRouter(prefix="/api/v1/fertilizer", tags=["Fertilizer Recommender"])


@router.post("/recommend")
def recommend_wheat_fertilizer(payload: FertilizerRequest) -> dict:
    """Recommend N-P2O5-K2O and DAP/Urea/SOP bags from soil test values."""
    try:
        return run_fertilizer_advisory(
            olsen_p_ppm=payload.olsen_p_ppm,
            exchangeable_k_ppm=payload.exchangeable_k_ppm,
            soil_ph=payload.soil_ph,
            organic_matter_pct=payload.organic_matter_pct,
            available_n_ppm=payload.available_n_ppm,
            farming_system=payload.farming_system,
            previous_crop=payload.previous_crop,
            area_value=payload.area_value,
            area_unit=payload.area_unit,
            crop=payload.crop,
            detected_disease=payload.detected_disease,
            lang=payload.lang,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
