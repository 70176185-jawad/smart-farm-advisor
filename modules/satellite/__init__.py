"""Region-independent satellite crop-monitoring data layer."""

from modules.satellite.features import build_satellite_feature_table, cutoff_window_bounds
from modules.satellite.field_estimator import (
    PUNJAB_36_COORDS,
    FieldSatelliteFetchError,
    compute_calibrated_field_metrics,
    estimate_calibrated_field_yield,
    fetch_sentinel2_field_snapshot,
    nearest_punjab_district,
    polygon_area_and_centroid,
)
from modules.satellite.loader import (
    RAW_SATELLITE_DIR,
    REQUIRED_NDVI_COLUMNS,
    REQUIRED_WEATHER_COLUMNS,
    SatelliteDataNotFoundError,
    SatelliteSchemaError,
    build_district_mapping,
    compare_duplicate_export_files,
    load_satellite_region_data,
)
from modules.satellite.predict_satellite import (
    clear_satellite_yield_cache,
    predict_yield_satellite_or_fallback,
)
from modules.satellite.regions import (
    REGIONS_CONFIG_PATH,
    RegionConfig,
    compute_season_date_bounds,
    get_region_config,
    list_region_ids,
    load_regions_config,
)

__all__ = [
    "FieldSatelliteFetchError",
    "PUNJAB_36_COORDS",
    "RAW_SATELLITE_DIR",
    "REGIONS_CONFIG_PATH",
    "REQUIRED_NDVI_COLUMNS",
    "REQUIRED_WEATHER_COLUMNS",
    "RegionConfig",
    "SatelliteDataNotFoundError",
    "SatelliteSchemaError",
    "build_district_mapping",
    "build_satellite_feature_table",
    "clear_satellite_yield_cache",
    "compare_duplicate_export_files",
    "compute_calibrated_field_metrics",
    "compute_season_date_bounds",
    "cutoff_window_bounds",
    "estimate_calibrated_field_yield",
    "fetch_sentinel2_field_snapshot",
    "get_region_config",
    "list_region_ids",
    "load_regions_config",
    "load_satellite_region_data",
    "nearest_punjab_district",
    "polygon_area_and_centroid",
    "predict_yield_satellite_or_fallback",
]
