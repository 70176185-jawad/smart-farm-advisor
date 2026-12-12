"""Disease detection API route."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from shared.advisory_service import run_disease_advisory
from shared.config import DISEASE_CONFIDENCE_THRESHOLD

router = APIRouter(prefix="/api/v1/disease", tags=["Disease Detection"])


@router.post("/predict")
async def predict_leaf_disease(
    file: UploadFile = File(...),
    lang: Literal["en", "ur"] = Query(default="en"),
    confidence_threshold: float = Query(default=DISEASE_CONFIDENCE_THRESHOLD, ge=0.0, le=1.0),
) -> dict:
    """Classify wheat leaf image, return top-3 predictions, fallback, and bilingual treatment."""
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        return run_disease_advisory(
            image_input=contents,
            lang=lang,
            confidence_threshold=confidence_threshold,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image or prediction error: {exc}") from exc
