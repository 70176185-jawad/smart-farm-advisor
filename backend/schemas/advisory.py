"""Pydantic schemas for Smart Farm Advisor API endpoints."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class YieldPredictionRequest(BaseModel):
    district: str = Field(..., examples=["Multan"])
    lead_time: str = Field(default="auto")
    area_thousand_acres: float | None = Field(default=None, gt=0)
    year_start: int = Field(default=2025, ge=2000, le=2035)
    lag1_yield_t_ha: float | None = Field(default=None, gt=0, le=10.0)
    rolling3_yield_t_ha: float | None = Field(default=None, gt=0, le=10.0)
    crop: str = Field(default="wheat")
    detected_disease: str | None = Field(default=None)
    disease_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    water_stress_level: Literal["none", "moderate", "high", "severe"] | None = Field(default=None)
    lang: Literal["en", "ur"] = Field(default="en")


class FieldYieldPredictionRequest(BaseModel):
    polygon_lon_lat: list[list[float]] = Field(..., min_length=3)
    district_override: str | None = Field(default=None)
    window_mode: Literal["peak_rabi", "recent_live"] = Field(default="peak_rabi")
    crop: str = Field(default="wheat")
    detected_disease: str | None = Field(default=None)
    disease_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    water_stress_level: Literal["none", "moderate", "high", "severe"] | None = Field(default=None)
    lang: Literal["en", "ur"] = Field(default="en")


class ForecastDayInput(BaseModel):
    date: str | None = Field(default=None, examples=["2026-12-06"])
    t_min_c: float = Field(..., ge=-15.0, le=45.0)
    t_max_c: float = Field(..., ge=-10.0, le=55.0)
    rainfall_mm: float = Field(default=0.0, ge=0.0, le=500.0)
    humidity_pct: float = Field(default=60.0, ge=5.0, le=100.0)
    wind_speed_kmh: float | None = Field(default=None, ge=0.0, le=200.0)
    et0_fao_mm: float | None = Field(default=None, ge=0.0, le=25.0)


class IrrigationAdviceRequest(BaseModel):
    district_id: str = Field(..., examples=["multan"])
    days_after_sowing: int = Field(..., ge=0, le=170)
    soil_texture: Literal["sandy_loam", "loam", "clay_loam"] = Field(default="loam")
    days_since_last_irrigation: int = Field(default=14, ge=0, le=120)
    initial_depletion_mm: float | None = Field(default=None, ge=0.0, le=300.0)
    use_live_weather: bool = Field(default=False)
    forecast_days: list[ForecastDayInput] | None = Field(default=None)
    field_area_acres: float = Field(default=1.0, gt=0.0, le=10000.0)
    tubewell_lps: float = Field(default=28.3, gt=1.0, le=200.0)
    irrigation_method: Literal["flood", "laser_flood", "furrow", "sprinkler"] = Field(
        default="flood"
    )
    latitude: float | None = Field(default=None, ge=24.0, le=37.5)
    longitude: float | None = Field(default=None, ge=60.0, le=78.0)
    crop: str = Field(default="wheat")
    detected_disease: str | None = Field(default=None)
    lang: Literal["en", "ur"] = Field(default="en")


class FertilizerRequest(BaseModel):
    organic_matter_pct: float | None = Field(default=None, ge=0.0, le=10.0)
    available_n_ppm: float | None = Field(default=None, ge=0.0, le=200.0)
    olsen_p_ppm: float = Field(..., ge=0.0, le=100.0)
    exchangeable_k_ppm: float = Field(..., ge=0.0, le=600.0)
    soil_ph: float = Field(..., ge=3.5, le=10.5)
    farming_system: Literal["irrigated", "rainfed"] = Field(default="irrigated")
    previous_crop: Literal["rice", "cotton", "maize", "legume", "fallow"] = Field(default="fallow")
    area_value: float = Field(default=1.0, gt=0.0, le=10000.0)
    area_unit: Literal["acres", "hectares"] = Field(default="acres")
    crop: str = Field(default="wheat")
    detected_disease: str | None = Field(default=None)
    lang: Literal["en", "ur"] = Field(default="en")


class ErrorResponse(BaseModel):
    detail: str
    extra: dict[str, Any] | None = None
