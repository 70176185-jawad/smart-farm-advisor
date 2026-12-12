"""Module 3: Rule-based FAO-56 Wheat Irrigation Advisor."""

from modules.irrigation_advisor.fao56 import (
    advise_irrigation,
    compute_extraterrestrial_radiation_ra,
    compute_hargreaves_et0,
    get_wheat_stage_parameters,
)
from modules.irrigation_advisor.weather import (
    WeatherFetchError,
    fetch_open_meteo_forecast,
    normalize_manual_forecast,
)

__all__ = [
    "WeatherFetchError",
    "advise_irrigation",
    "compute_extraterrestrial_radiation_ra",
    "compute_hargreaves_et0",
    "fetch_open_meteo_forecast",
    "get_wheat_stage_parameters",
    "normalize_manual_forecast",
]
