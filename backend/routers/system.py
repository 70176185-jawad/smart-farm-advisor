"""System status, crop config, and Punjab district reference routes."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query

from shared.advisory_service import get_system_status
from shared.districts import list_districts

router = APIRouter(prefix="/api/v1/system", tags=["System"])


@router.get("/status")
def system_status(lang: Literal["en", "ur"] = Query(default="en")) -> dict:
    """Return active pilot crop, module readiness, real-vs-synthetic status, and data sources."""
    return get_system_status(lang=lang)


@router.get("/districts")
def districts(lang: Literal["en", "ur"] = Query(default="en")) -> list[dict]:
    """List Punjab wheat districts with coordinates and agro-ecological zone metadata."""
    return list_districts(lang=lang)
