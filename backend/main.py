"""FastAPI entrypoint for Smart Farm Advisor."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import disease, fertilizer, irrigation, system, yield_pred
from shared.config import DEFAULT_CROP

app = FastAPI(
    title="Smart Farm Advisor API",
    description="Decision support API for wheat farmers in Punjab, Pakistan (pilot crop: wheat).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(disease.router)
app.include_router(yield_pred.router)
app.include_router(irrigation.router)
app.include_router(fertilizer.router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Liveness probe returning service status and active pilot crop."""
    return {"status": "ok", "service": "smart-farm-advisor", "pilot_crop": DEFAULT_CROP}
