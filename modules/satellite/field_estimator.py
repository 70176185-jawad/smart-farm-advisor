"""Interactive field-polygon Sentinel-2 L2A fetching & district-calibrated yield estimator.

Strictly uses real Copernicus/Planetary Computer Sentinel-2 L2A bands (never synthetic NDVI)
combined with the trained district satellite model as a regional baseline. Results are labeled
explicitly as district-calibrated field estimates rather than field-trained ground truth.
"""

from __future__ import annotations

import base64
import io
import math
from datetime import date, timedelta
from typing import Any

import matplotlib
import numpy as np
import requests
from rasterio.enums import Resampling
from rasterio.env import Env as RasterioEnv
from rasterio.features import geometry_mask
from rasterio.warp import transform_bounds, transform_geom
from rasterio.windows import from_bounds

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from modules.satellite.predict_satellite import predict_yield_satellite_or_fallback  # noqa: E402
from shared.config import DEFAULT_CROP, TONNES_PER_HA_TO_MAUNDS_PER_ACRE  # noqa: E402
from shared.districts import PUNJAB_DISTRICTS  # noqa: E402
from shared.i18n import normalize_lang  # noqa: E402

STAC_SEARCH_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS_SIGN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/sign"
EARTH_RADIUS_M = 6_378_137.0
SQM_PER_HA = 10_000.0
SQM_PER_ACRE = 4_046.8564224

# Calibration bounds: relative Sentinel-2 NDVI elasticity around district forecast
VIGOR_ELASTICITY = 0.45
MAX_REL_ADJUSTMENT = 0.20

# All 36 Punjab districts for GPS centroid matching (reusing shared/districts.py where defined)
_EXTRA_PUNJAB_COORDS: dict[str, tuple[float, float]] = {
    "Attock": (33.7680, 72.3607),
    "Bhakkar": (31.6253, 71.0657),
    "Chakwal": (32.9328, 72.8630),
    "Chiniot": (31.7292, 72.9822),
    "Gujrat": (32.5731, 74.0750),
    "Hafizabad": (32.0712, 73.6895),
    "Jhang": (31.2781, 72.3317),
    "Jhelum": (32.9425, 73.7257),
    "Kasur": (31.1179, 74.4408),
    "Khanewal": (30.3017, 71.9321),
    "Khushab": (32.2967, 72.3525),
    "Layyah": (30.9613, 70.9390),
    "Lodhran": (29.5405, 71.6336),
    "Mandi Bahauddin": (32.5870, 73.4912),
    "Mianwali": (32.5839, 71.5370),
    "Muzaffargarh": (30.0736, 71.1805),
    "Nankana Sahib": (31.4492, 73.7125),
    "Narowal": (32.1014, 74.8730),
    "Okara": (30.8090, 73.4508),
    "Pakpattan": (30.3431, 73.3894),
    "Rahim Yar Khan": (28.4212, 70.2989),
    "Rajanpur": (29.1041, 70.3297),
    "Sheikhupura": (31.7167, 73.9850),
    "Sialkot": (32.4945, 74.5229),
    "Toba Tek Singh": (30.9709, 72.4827),
    "Vehari": (30.0442, 72.3441),
}

PUNJAB_36_COORDS: dict[str, tuple[float, float]] = {
    **{d.name_en: (d.latitude, d.longitude) for d in PUNJAB_DISTRICTS.values()},
    **_EXTRA_PUNJAB_COORDS,
}


class FieldSatelliteFetchError(RuntimeError):
    """Raised when live Sentinel-2 STAC imagery cannot be retrieved for a field."""


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    rlat1, rlon1, rlat2, rlon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2.0 * math.asin(min(1.0, math.sqrt(a)))


def nearest_punjab_district(lat: float, lon: float) -> dict[str, Any]:
    """Match a GPS coordinate to the closest of Punjab's 36 districts."""
    best_name = "Multan"
    best_dist = float("inf")
    for name, (dlat, dlon) in PUNJAB_36_COORDS.items():
        dist = _haversine_km(lat, lon, dlat, dlon)
        if dist < best_dist:
            best_dist = dist
            best_name = name
    in_punjab_box = (27.5 <= lat <= 34.2) and (69.2 <= lon <= 75.6)
    return {
        "district": best_name,
        "distance_km": round(best_dist, 1),
        "within_punjab_bounds": bool(in_punjab_box and best_dist <= 120.0),
    }


def _normalize_ring(ring_lon_lat: list[list[float]] | list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not ring_lon_lat or len(ring_lon_lat) < 3:
        raise ValueError("Draw a polygon with at least 3 vertices on the map.")
    pts = [(float(p[0]), float(p[1])) for p in ring_lon_lat]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    if len(pts) < 4:
        raise ValueError("Polygon must contain at least 3 distinct vertices.")
    return pts


def polygon_area_and_centroid(
    ring_lon_lat: list[list[float]] | list[tuple[float, float]],
) -> dict[str, float]:
    """Compute WGS-84 geodesic polygon area (acres, ha, m2) and centroid."""
    pts = _normalize_ring(ring_lon_lat)
    area_sum = 0.0
    for i in range(len(pts) - 1):
        lon1, lat1 = pts[i]
        lon2, lat2 = pts[i + 1]
        area_sum += math.radians(lon2 - lon1) * (
            2.0 + math.sin(math.radians(lat1)) + math.sin(math.radians(lat2))
        )
    area_m2 = abs(area_sum * (EARTH_RADIUS_M**2) / 2.0)
    area_ha = area_m2 / SQM_PER_HA
    area_acres = area_m2 / SQM_PER_ACRE

    if area_acres < 0.05:
        raise ValueError(
            f"Drawn field is too small ({area_acres:.3f} acres). Please draw at least 0.05 acres."
        )
    if area_acres > 50_000.0:
        raise ValueError(
            f"Drawn polygon is too large ({area_acres:.0f} acres). Please select an individual farm or estate (<= 50,000 acres)."
        )

    ring_unique = pts[:-1]
    centroid_lon = sum(p[0] for p in ring_unique) / len(ring_unique)
    centroid_lat = sum(p[1] for p in ring_unique) / len(ring_unique)
    return {
        "area_m2": round(area_m2, 1),
        "area_ha": round(area_ha, 3),
        "area_acres": round(area_acres, 2),
        "centroid_lat": round(centroid_lat, 6),
        "centroid_lon": round(centroid_lon, 6),
    }


def select_stac_search_windows(
    window_mode: str = "peak_rabi",
    reference_date: date | None = None,
) -> list[tuple[str, str]]:
    """Return ordered ISO date-interval candidates for Planetary Computer STAC search."""
    ref = reference_date or date.today()
    mode = window_mode.strip().lower()
    if mode == "recent_live":
        w90 = (ref - timedelta(days=90)).isoformat() + "T00:00:00Z/" + ref.isoformat() + "T23:59:59Z"
        w180 = (ref - timedelta(days=180)).isoformat() + "T00:00:00Z/" + ref.isoformat() + "T23:59:59Z"
        return [(w90, "Recent 90 days (Live)"), (w180, "Recent 180 days (Fallback)")]

    # Latest completed/active Peak Rabi vegetative stage (Jan 15 - Mar 10)
    top_year = ref.year if ref >= date(ref.year, 2, 10) else ref.year - 1
    windows: list[tuple[str, str]] = []
    for yr in (top_year, top_year - 1):
        end_dt = min(ref, date(yr, 3, 15))
        if end_dt >= date(yr, 1, 15):
            windows.append(
                (
                    f"{yr}-01-15T00:00:00Z/{end_dt.isoformat()}T23:59:59Z",
                    f"Peak Rabi {yr - 1}-{str(yr)[-2:]} (Jan–Mar)",
                )
            )
    return windows


def _render_ndvi_heatmap_png(
    ndvi: np.ndarray,
    plot_mask: np.ndarray,
    ring_px_xy: list[tuple[float, float]],
    scene_date: str,
    plot_ndvi_mean: float,
) -> str:
    """Render a crisp base64-encoded PNG of the 10 m Sentinel-2 NDVI patch + drawn plot."""
    fig, ax = plt.subplots(figsize=(4.4, 3.8), dpi=130)
    disp = np.clip(ndvi, -0.05, 0.85)
    im = ax.imshow(disp, cmap="RdYlGn", vmin=0.0, vmax=0.80, interpolation="nearest")
    if ring_px_xy:
        xs = [p[0] for p in ring_px_xy]
        ys = [p[1] for p in ring_px_xy]
        ax.plot(xs, ys, color="#FFFFFF", linewidth=2.4)
        ax.plot(xs, ys, color="#1E2A22", linewidth=1.1, linestyle="--")

    # Highlight plot centroid
    yy, xx = np.where(plot_mask)
    if len(yy) > 0:
        ax.scatter([float(np.mean(xx))], [float(np.mean(yy))], c="#C9A227", s=36, edgecolors="#1E2A22", zorder=5)

    ax.set_title(
        f"Sentinel-2 10m NDVI ({scene_date})\nSelected Plot Mean NDVI = {plot_ndvi_mean:.3f}",
        fontsize=9.5,
        color="#1E2A22",
        pad=8,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("NDVI", fontsize=8.5, color="#1E2A22")
    cbar.ax.tick_params(labelsize=7.5)
    fig.patch.set_facecolor("#FAF7F0")
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _sign_pc_asset(href: str, timeout: int = 15) -> str:
    resp = requests.get(SAS_SIGN_URL, params={"href": href}, timeout=timeout)
    resp.raise_for_status()
    signed = resp.json().get("href")
    if not signed:
        raise FieldSatelliteFetchError("Planetary Computer SAS token signing returned an empty href.")
    return str(signed)


def fetch_sentinel2_field_snapshot(
    ring_lon_lat: list[list[float]] | list[tuple[float, float]],
    window_mode: str = "peak_rabi",
    stac_timeout: int = 20,
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Fetch real 10 m Sentinel-2 L2A B04/B08/SCL around the polygon from Planetary Computer."""
    pts = _normalize_ring(ring_lon_lat)
    geojson_poly = {"type": "Polygon", "coordinates": [[list(p) for p in pts]]}
    lons = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)

    # Surrounding ~3 km reference box (never narrower than 0.028 deg across)
    pad_lon = max(0.014, (max_lon - min_lon) * 1.2)
    pad_lat = max(0.014, (max_lat - min_lat) * 1.2)
    ctx_bounds = (
        min_lon - pad_lon,
        min_lat - pad_lat,
        max_lon + pad_lon,
        max_lat + pad_lat,
    )

    search_windows = select_stac_search_windows(window_mode=window_mode, reference_date=reference_date)
    chosen_item: dict[str, Any] | None = None
    chosen_window_label = search_windows[0][1]

    try:
        for cc_limit in (20, 40):
            for dt_range, win_label in search_windows:
                resp = requests.post(
                    STAC_SEARCH_URL,
                    json={
                        "collections": ["sentinel-2-l2a"],
                        "intersects": {"type": "Point", "coordinates": [sum(lons) / len(lons), sum(lats) / len(lats)]},
                        "datetime": dt_range,
                        "query": {"eo:cloud_cover": {"lt": cc_limit}},
                        "limit": 6,
                    },
                    timeout=stac_timeout,
                )
                resp.raise_for_status()
                feats = resp.json().get("features", [])
                if feats:
                    # Prefer lowest scene cloud cover, breaking ties toward newest date
                    feats.sort(
                        key=lambda it: (
                            round(float(it.get("properties", {}).get("eo:cloud_cover", 100.0)), 1),
                            -(int(it.get("properties", {}).get("datetime", "2000-01-01")[:10].replace("-", ""))),
                        )
                    )
                    chosen_item = feats[0]
                    chosen_window_label = win_label
                    break
            if chosen_item is not None:
                break
    except requests.RequestException as exc:
        raise FieldSatelliteFetchError(
            f"Unable to reach Microsoft Planetary Computer Sentinel-2 STAC API: {exc}"
        ) from exc

    if chosen_item is None:
        raise FieldSatelliteFetchError(
            "No low-cloud (<40%) Sentinel-2 L2A scene was found for this location and season window."
        )

    props = chosen_item.get("properties", {})
    assets = chosen_item.get("assets", {})
    scene_id = str(chosen_item.get("id", "unknown"))
    scene_date = str(props.get("datetime", ""))[:10]
    scene_cloud_pct = float(props.get("eo:cloud_cover", 0.0))

    try:
        b04_url = _sign_pc_asset(assets["B04"]["href"], timeout=stac_timeout)
        b08_url = _sign_pc_asset(assets["B08"]["href"], timeout=stac_timeout)
        scl_url = _sign_pc_asset(assets["SCL"]["href"], timeout=stac_timeout)

        with RasterioEnv(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            CPL_VSIL_CURL_USE_HEAD="NO",
        ):
            with requests.Session(), rasterio_open(b04_url) as s4, rasterio_open(b08_url) as s8, rasterio_open(scl_url) as sscl:
                wb = transform_bounds("EPSG:4326", s4.crs, *ctx_bounds)
                win4 = from_bounds(*wb, transform=s4.transform).round_offsets().round_lengths()
                wt = s4.window_transform(win4)

                red = s4.read(1, window=win4).astype("float32")
                nir = s8.read(1, window=win4).astype("float32")
                winscl = from_bounds(*wb, transform=sscl.transform)
                scl = sscl.read(1, window=winscl, out_shape=red.shape, resampling=Resampling.nearest)

                poly_crs = transform_geom("EPSG:4326", s4.crs, geojson_poly)
                inside_mask = geometry_mask([poly_crs], out_shape=red.shape, transform=wt, invert=True)

                # Convert polygon vertices into pixel coordinates for overlay plotting
                inv_wt = ~wt
                ring_crs_coords = poly_crs["coordinates"][0]
                ring_px_xy = [inv_wt * (xy[0], xy[1]) for xy in ring_crs_coords]
    except Exception as exc:
        raise FieldSatelliteFetchError(
            f"Failed reading Sentinel-2 10 m COG window for scene '{scene_id}': {exc}"
        ) from exc

    denom = nir + red
    ndvi = np.where(denom <= 0.0, np.nan, (nir - red) / denom)
    ndvi = np.clip(ndvi, -1.0, 1.0)

    clear_mask = (~np.isin(scl, [0, 1, 3, 6, 8, 9, 10])) & (~np.isnan(ndvi))
    plot_pixels = int(inside_mask.sum())
    if plot_pixels == 0:
        raise FieldSatelliteFetchError(
            "Drawn polygon was smaller than one 10 m Sentinel-2 pixel inside the tile."
        )

    plot_clear = inside_mask & clear_mask
    plot_valid_fraction = float(plot_clear.sum() / plot_pixels)
    plot_ndvi_vals = ndvi[plot_clear]
    plot_ndvi_mean = float(np.mean(plot_ndvi_vals)) if plot_ndvi_vals.size > 0 else float("nan")
    plot_ndvi_p90 = float(np.percentile(plot_ndvi_vals, 90)) if plot_ndvi_vals.size > 0 else float("nan")
    plot_vegetated_fraction = (
        float((plot_ndvi_vals >= 0.25).mean()) if plot_ndvi_vals.size > 0 else 0.0
    )

    surr_veg = (~inside_mask) & clear_mask & ((scl == 4) | (ndvi >= 0.25))
    if int(surr_veg.sum()) < 25:
        surr_veg = (~inside_mask) & clear_mask & (ndvi >= 0.15)
    surr_vals = ndvi[surr_veg]
    surr_ndvi_mean = float(np.mean(surr_vals)) if surr_vals.size > 0 else plot_ndvi_mean

    png_b64 = _render_ndvi_heatmap_png(
        ndvi=ndvi,
        plot_mask=inside_mask,
        ring_px_xy=ring_px_xy,
        scene_date=scene_date,
        plot_ndvi_mean=0.0 if math.isnan(plot_ndvi_mean) else plot_ndvi_mean,
    )

    return {
        "source": "Microsoft Planetary Computer (Sentinel-2 L2A 10m)",
        "window_label": chosen_window_label,
        "scene_id": scene_id,
        "scene_date": scene_date,
        "scene_cloud_cover_pct": round(scene_cloud_pct, 2),
        "plot_pixel_count": plot_pixels,
        "plot_valid_fraction": round(plot_valid_fraction, 3),
        "plot_vegetated_fraction": round(plot_vegetated_fraction, 3),
        "plot_ndvi_mean": round(plot_ndvi_mean, 4) if not math.isnan(plot_ndvi_mean) else None,
        "plot_ndvi_p90": round(plot_ndvi_p90, 4) if not math.isnan(plot_ndvi_p90) else None,
        "surrounding_cropland_ndvi_mean": (
            round(surr_ndvi_mean, 4) if not math.isnan(surr_ndvi_mean) else None
        ),
        "ndvi_preview_png_b64": png_b64,
    }


def rasterio_open(url: str):
    """Thin wrapper around rasterio.open for clean test mocking."""
    import rasterio

    return rasterio.open(url)


def compute_calibrated_field_metrics(
    district_res: dict[str, Any],
    field_geom: dict[str, float],
    sat_snapshot: dict[str, Any],
    code: str = "en",
) -> dict[str, Any]:
    """Combine district forecast baseline with real Sentinel-2 plot vigor (pure calculation)."""
    base_dist_t_ha = float(district_res["adjusted_yield_t_ha"])
    plot_ndvi = sat_snapshot.get("plot_ndvi_mean")
    surr_ndvi = sat_snapshot.get("surrounding_cropland_ndvi_mean")
    valid_frac = float(sat_snapshot.get("plot_valid_fraction", 0.0))
    veg_frac = float(sat_snapshot.get("plot_vegetated_fraction", 0.0))

    warnings: list[str] = []
    reliable = True
    rel_vigor_pct = 0.0
    applied_adj_pct = 0.0

    if valid_frac < 0.30 or plot_ndvi is None:
        reliable = False
        warnings.append(
            "Over 70% of the drawn plot was masked by clouds/shadows in this Sentinel-2 scene; showing unadjusted district baseline."
            if code == "en"
            else "اس سیٹلائٹ تصویر میں منتخب زمین کا بڑا حصہ بادلوں سے ڈھکا تھا؛ اس لیے ضلعی بنیادی اندازہ دکھایا جا رہا ہے۔"
        )
    elif veg_frac < 0.25 or float(plot_ndvi) < 0.20:
        reliable = False
        warnings.append(
            f"Low green cover detected (mean NDVI = {plot_ndvi:.2f}, vegetated pixels = {veg_frac*100:.0f}%). The drawn area may be bare soil, urban land, water, or outside the wheat growing stage."
            if code == "en"
            else f"منتخب زمین پر ہریالی بہت کم ہے (NDVI = {plot_ndvi:.2f})۔ ممکن ہے یہ خالی زمین، آبادی یا بغیر فصل کا رقبہ ہو۔"
        )
    else:
        denom = max(float(surr_ndvi) if surr_ndvi is not None else float(plot_ndvi), 0.25)
        raw_rel = (float(plot_ndvi) - denom) / denom
        rel_vigor_pct = round(raw_rel * 100.0, 1)
        bounded = max(-MAX_REL_ADJUSTMENT, min(MAX_REL_ADJUSTMENT, raw_rel * VIGOR_ELASTICITY))
        applied_adj_pct = round(bounded * 100.0, 1)

    calibrated_t_ha = max(0.25, base_dist_t_ha * (1.0 + applied_adj_pct / 100.0))
    calibrated_md_ac = calibrated_t_ha * TONNES_PER_HA_TO_MAUNDS_PER_ACRE

    # Scale district uncertainty bounds proportionally for transparent field range
    dist_range = district_res.get("yield_range_t_ha") or [base_dist_t_ha * 0.9, base_dist_t_ha * 1.1]
    scale_ratio = calibrated_t_ha / max(base_dist_t_ha, 0.1)
    low_t = round(max(0.2, float(dist_range[0]) * scale_ratio), 3)
    high_t = round(float(dist_range[1]) * scale_ratio, 3)

    area_ha = float(field_geom["area_ha"])
    area_acres = float(field_geom["area_acres"])
    total_tonnes = round(calibrated_t_ha * area_ha, 2)
    total_maunds = round(calibrated_md_ac * area_acres, 1)

    calibration_note = (
        "District-Calibrated Field Estimate: Combines the real 25-year district satellite ML forecast with live 10 m Sentinel-2 NDVI vigor relative to surrounding cropland (±20% bounded). Exact farm-level ML requires local crop-cutting harvest labels."
        if code == "en"
        else "ضلعی ماڈل اور لائیو سیٹلائٹ اندازہ: یہ تخمینہ 25 سالہ ضلعی سیٹلائٹ ماڈل اور منتخب زمین کی تازہ 10 میٹر Sentinel-2 NDVI ہریالی کے فرق پر مبنی ہے۔"
    )

    return {
        "estimation_type": "district_calibrated_field_estimate",
        "calibration_note": calibration_note,
        "field_geometry": field_geom,
        "district_used": district_res["district"],
        "district_baseline_t_ha": round(base_dist_t_ha, 3),
        "district_baseline_maunds_acre": round(
            base_dist_t_ha * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2
        ),
        "field_yield_t_ha": round(calibrated_t_ha, 3),
        "field_yield_maunds_acre": round(calibrated_md_ac, 2),
        "field_range_t_ha": [low_t, high_t],
        "field_range_maunds_acre": [
            round(low_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
            round(high_t * TONNES_PER_HA_TO_MAUNDS_PER_ACRE, 2),
        ],
        "total_expected_tonnes": total_tonnes,
        "total_expected_maunds": total_maunds,
        "relative_vigor_vs_surrounding_pct": rel_vigor_pct,
        "vigor_adjustment_applied_pct": applied_adj_pct,
        "field_ndvi_reliable": reliable,
        "field_warnings": warnings,
        "sentinel2_snapshot": sat_snapshot,
        "district_prediction_mode": district_res.get("prediction_mode"),
        "district_boundary_warning": district_res.get("boundary_mismatch_warning"),
        "district_fallback_reason": district_res.get("fallback_reason"),
        "stress_adjustments": district_res.get("adjustments", []),
        "is_synthetic_model": bool(district_res.get("is_synthetic_model", False)),
        "language": code,
    }


def estimate_calibrated_field_yield(
    polygon_lon_lat: list[list[float]] | list[tuple[float, float]],
    district_override: str | None = None,
    window_mode: str = "peak_rabi",
    crop: str = DEFAULT_CROP,
    detected_disease: str | None = None,
    disease_confidence: float | None = None,
    water_stress_level: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute field area, nearest district, live 10 m Sentinel-2 NDVI, and calibrated field yield."""
    code = normalize_lang(lang)
    field_geom = polygon_area_and_centroid(polygon_lon_lat)
    detected_loc = nearest_punjab_district(
        field_geom["centroid_lat"], field_geom["centroid_lon"]
    )
    chosen_district = (
        district_override.strip() if district_override else detected_loc["district"]
    )

    district_res = predict_yield_satellite_or_fallback(
        district=chosen_district,
        lead_time="auto",
        crop=crop,
        detected_disease=detected_disease,
        disease_confidence=disease_confidence,
        water_stress_level=water_stress_level,
        lang=code,
    )
    sat_snapshot = fetch_sentinel2_field_snapshot(
        ring_lon_lat=polygon_lon_lat,
        window_mode=window_mode,
    )
    result = compute_calibrated_field_metrics(
        district_res=district_res,
        field_geom=field_geom,
        sat_snapshot=sat_snapshot,
        code=code,
    )
    result["auto_detected_location"] = detected_loc
    if not detected_loc["within_punjab_bounds"] and not district_override:
        result["field_warnings"].append(
            "Drawn polygon is outside Punjab, Pakistan boundaries; matched to the nearest Punjab district for demo calibration only."
            if code == "en"
            else "منتخب زمین پنجاب، پاکستان کی حدود سے باہر ہے؛ صرف آزمائش کے لیے قریبی ضلع استعمال کیا گیا ہے۔"
        )
    return result
