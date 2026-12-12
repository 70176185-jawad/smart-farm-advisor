"""Causal, calendar-driven satellite NDVI and weather feature engineering."""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any

import numpy as np
import pandas as pd

from modules.satellite.regions import RegionConfig, parse_season_start_year


def cutoff_window_bounds(
    region: RegionConfig,
    season_label: str,
    cutoff_month_count: int,
) -> tuple[date, date, tuple[int, ...]]:
    """Return (start_date, cutoff_end_date, active_months) for a lead-time cutoff."""
    max_months = len(region.season_window_months)
    if not 1 <= cutoff_month_count <= max_months:
        raise ValueError(
            f"cutoff_month_count must be between 1 and {max_months}, got {cutoff_month_count}."
        )

    active_months = region.season_window_months[:cutoff_month_count]
    start_year = parse_season_start_year(season_label)

    def _cal_year(m: int) -> int:
        if region.crosses_calendar_year and m < region.sowing_month:
            return start_year + 1
        return start_year

    start_dt = date(start_year, active_months[0], 1)
    end_m = active_months[-1]
    end_y = _cal_year(end_m)
    end_dt = date(end_y, end_m, calendar.monthrange(end_y, end_m)[1])
    return start_dt, end_dt, active_months


def _season_month_position_map(region: RegionConfig) -> dict[int, int]:
    """Map calendar month (1..12) to 1-based position inside the crop season window."""
    return {m: idx + 1 for idx, m in enumerate(region.season_window_months)}


def build_satellite_feature_table(
    ndvi_df: pd.DataFrame,
    weather_df: pd.DataFrame,
    yield_df: pd.DataFrame,
    region: RegionConfig,
    boundary_to_yield: dict[str, str],
    cutoff_month_count: int,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build strictly causal per-(district, season) satellite + weather + yield features.

    Never uses composites or weather months after ``cutoff_month_count``, never relies
    on fixed composite positions (handles 11 vs 12 composites via daily time interpolation),
    and computes NDVI anomalies strictly from prior seasons (< t).
    """
    max_months = len(region.season_window_months)
    if not 1 <= cutoff_month_count <= max_months:
        raise ValueError(
            f"cutoff_month_count must be 1..{max_months}, got {cutoff_month_count}."
        )

    active_months = region.season_window_months[:cutoff_month_count]
    month_pos_map = _season_month_position_map(region)

    # Map boundary district names -> yield district names, dropping unmatched districts
    ndvi = ndvi_df.copy()
    ndvi["yield_district"] = ndvi["district"].map(boundary_to_yield)
    ndvi = ndvi.dropna(subset=["yield_district"]).copy()
    ndvi["date"] = pd.to_datetime(ndvi["date"])

    weather = weather_df.copy()
    weather["yield_district"] = weather["district"].map(boundary_to_yield)
    weather = weather.dropna(subset=["yield_district"]).copy()

    # Filter each season strictly to <= cutoff_end_date BEFORE any interpolation
    season_bounds = {
        s: cutoff_window_bounds(region, s, cutoff_month_count)
        for s in sorted(set(ndvi["season"].unique()) | set(weather["season"].unique()))
    }

    ndvi_keep_mask = pd.Series(False, index=ndvi.index)
    for s, (s_start, s_end, _) in season_bounds.items():
        mask = (
            (ndvi["season"] == s)
            & (ndvi["date"] >= pd.Timestamp(s_start))
            & (ndvi["date"] <= pd.Timestamp(s_end))
        )
        ndvi_keep_mask |= mask
    ndvi = ndvi.loc[ndvi_keep_mask].sort_values(["yield_district", "season", "date"]).copy()

    active_month_set = set(active_months)
    weather = weather.loc[weather["month"].isin(active_month_set)].copy()

    # Interpolate cloud-masked NaNs strictly within (yield_district, season) by date
    interpolated_per_season: dict[str, int] = {}
    interpolated_total = 0
    ndvi_rows: list[dict[str, Any]] = []

    for (dist, season_lbl), grp in ndvi.groupby(["yield_district", "season"], sort=True):
        grp_s = grp.sort_values("date").copy()
        s_start, s_end, _ = season_bounds[str(season_lbl)]

        # Aggregate duplicate same-date entries if any, then interpolate by timestamp
        grp_s = grp_s.groupby("date", as_index=False).agg(
            {"ndvi_mean": "mean", "valid_pixel_fraction": "mean"}
        )
        na_before = int(grp_s["ndvi_mean"].isna().sum())
        if na_before > 0:
            ts = pd.Series(grp_s["ndvi_mean"].to_numpy(), index=pd.DatetimeIndex(grp_s["date"]))
            ts = ts.interpolate(method="time", limit_area="inside")
            # If leading/trailing NaNs remain within this season cutoff, fill within-season only
            ts = ts.bfill().ffill()
            filled_now = na_before - int(ts.isna().sum())
            grp_s["ndvi_mean"] = ts.to_numpy()
            if filled_now > 0:
                interpolated_total += filled_now
                interpolated_per_season[str(season_lbl)] = (
                    interpolated_per_season.get(str(season_lbl), 0) + filled_now
                )

        valid_obs = grp_s.dropna(subset=["ndvi_mean"])
        if valid_obs.empty:
            continue

        obs_dates = pd.DatetimeIndex(valid_obs["date"])
        obs_vals = valid_obs["ndvi_mean"].to_numpy(dtype=float)

        # Build continuous daily NDVI curve by calendar date (invariant to 11 vs 12 composites)
        day_offsets = (obs_dates - pd.Timestamp(s_start)).days.to_numpy(dtype=float)
        full_days = np.arange(0, (pd.Timestamp(s_end) - pd.Timestamp(s_start)).days + 1, dtype=float)
        daily_dates = pd.date_range(pd.Timestamp(s_start), pd.Timestamp(s_end), freq="D")
        daily_ndvi = np.interp(full_days, day_offsets, obs_vals)

        # Peak NDVI and season-relative month of peak
        peak_idx = int(np.argmax(obs_vals))
        ndvi_peak = float(obs_vals[peak_idx])
        peak_cal_month = int(obs_dates[peak_idx].month)
        peak_month_pos = float(month_pos_map.get(peak_cal_month, 1))

        # Date-based trapezoidal AUC (normalized by days so 11- vs 12-composite & leap years align)
        if len(obs_vals) >= 2:
            raw_auc = float(np.trapezoid(daily_ndvi, full_days))
            auc_daily_mean = raw_auc / max(1.0, float(full_days[-1] - full_days[0]))
        else:
            raw_auc = float(obs_vals[0])
            auc_daily_mean = float(obs_vals[0])

        row_feat: dict[str, Any] = {
            "district": dist,
            "season": str(season_lbl),
            "year_start": parse_season_start_year(str(season_lbl)),
            "ndvi_peak": ndvi_peak,
            "ndvi_peak_month_pos": peak_month_pos,
            "ndvi_auc_daily_mean": auc_daily_mean,
            "ndvi_auc_integral": raw_auc,
            "ndvi_mean_valid_frac": float(grp_s["valid_pixel_fraction"].mean()),
            "ndvi_obs_count": int(len(obs_vals)),
        }

        # Monthly mean NDVI from the daily time-interpolated curve for each active calendar month
        daily_series = pd.Series(daily_ndvi, index=daily_dates)
        month_means: list[float] = []
        for m_idx, cal_m in enumerate(active_months, start=1):
            m_vals = daily_series.loc[daily_series.index.month == cal_m]
            m_mean = float(m_vals.mean()) if not m_vals.empty else float(np.mean(daily_ndvi))
            row_feat[f"ndvi_m{m_idx}"] = m_mean
            month_means.append(m_mean)

        # Growth-stage NDVI summaries derived from season calendar positions
        row_feat["ndvi_stage_early"] = month_means[0]
        if cutoff_month_count >= 2:
            veg_slice = month_means[1 : min(3, cutoff_month_count)]
            row_feat["ndvi_stage_vegetative"] = float(np.mean(veg_slice))
        if cutoff_month_count >= 4:
            head_slice = month_means[3 : min(5, cutoff_month_count)]
            row_feat["ndvi_stage_heading"] = float(np.mean(head_slice))
        if cutoff_month_count >= 6:
            row_feat["ndvi_stage_ripening"] = month_means[5]

        ndvi_rows.append(row_feat)

    ndvi_feat_df = pd.DataFrame(ndvi_rows)

    # Aggregate weather strictly up to cutoff_month_count
    hs_months = set(region.heat_stress.months)
    hs_thresh = float(region.heat_stress.tmax_threshold_c)
    weather_rows: list[dict[str, Any]] = []
    for (dist, season_lbl), grp in weather.groupby(["yield_district", "season"], sort=True):
        hs_grp = grp.loc[grp["month"].isin(hs_months)]
        hs_count = int((hs_grp["tmax_c"] >= hs_thresh).sum()) if not hs_grp.empty else 0
        hs_excess = (
            float(np.maximum(0.0, hs_grp["tmax_c"] - hs_thresh).sum())
            if not hs_grp.empty
            else 0.0
        )
        weather_rows.append(
            {
                "district": dist,
                "season": str(season_lbl),
                "rain_total_mm": float(grp["rain_mm"].sum()),
                "tmean_avg_c": float(grp["tmean_c"].mean()),
                "tmax_max_c": float(grp["tmax_c"].max()),
                "heat_stress_months": hs_count,
                "heat_stress_excess_c": hs_excess,
            }
        )
    weather_feat_df = pd.DataFrame(weather_rows)

    # Prepare clean yield table for matched districts only, with causal lags & area change
    y_cfg = region.yield_csv
    ydf = yield_df.copy()
    matched_districts = sorted(set(boundary_to_yield.values()))
    ydf = ydf.loc[ydf["__district"].isin(matched_districts)].copy()
    ydf["district"] = ydf["__district"]
    ydf["season"] = ydf["__season"]
    ydf["year_start"] = ydf["season"].apply(parse_season_start_year)
    ydf["year_trend"] = ydf["year_start"] - 2000
    ydf["yield_t_ha"] = ydf["__yield_t_ha"]
    if y_cfg.area_col and y_cfg.area_col in ydf.columns:
        ydf["area_thousand_acres"] = pd.to_numeric(ydf[y_cfg.area_col], errors="coerce")
    else:
        ydf["area_thousand_acres"] = 1.0

    ydf = ydf.sort_values(["district", "year_start"]).reset_index(drop=True)
    grp_y = ydf.groupby("district")["yield_t_ha"]
    grp_a = ydf.groupby("district")["area_thousand_acres"]

    ydf["lag1_yield_t_ha"] = grp_y.shift(1)
    ydf["lag2_yield_t_ha"] = grp_y.shift(2)
    ydf["rolling3_yield_t_ha"] = grp_y.transform(
        lambda s: s.shift(1).rolling(window=3, min_periods=1).mean()
    )
    ydf["district_mean_yield_t_ha"] = grp_y.transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    prev_area = grp_a.shift(1)
    ydf["area_change_pct"] = np.where(
        prev_area > 0, (ydf["area_thousand_acres"] - prev_area) / prev_area, np.nan
    )
    ydf["delta_yield_t_ha"] = ydf["yield_t_ha"] - ydf["lag1_yield_t_ha"]

    # Merge NDVI + Weather + Yield strictly on (district, season)
    merged = ydf.merge(ndvi_feat_df, on=["district", "season", "year_start"], how="inner")
    merged = merged.merge(weather_feat_df, on=["district", "season"], how="inner")
    merged = merged.sort_values(["district", "year_start"]).reset_index(drop=True)

    # Strictly causal NDVI anomalies: season t minus mean of seasons < t for same district
    prior_auc_mean = merged.groupby("district")["ndvi_auc_daily_mean"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    prior_peak_mean = merged.groupby("district")["ndvi_peak"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    merged["ndvi_auc_anomaly"] = (merged["ndvi_auc_daily_mean"] - prior_auc_mean).fillna(0.0)
    merged["ndvi_peak_anomaly"] = (merged["ndvi_peak"] - prior_peak_mean).fillna(0.0)

    # Drop first 2 seasons per district lacking lag1/lag2
    modeling_df = merged.dropna(
        subset=[
            "lag1_yield_t_ha",
            "lag2_yield_t_ha",
            "rolling3_yield_t_ha",
            "district_mean_yield_t_ha",
            "area_change_pct",
            "delta_yield_t_ha",
        ]
    ).reset_index(drop=True)

    sat_feature_cols = [
        c
        for c in modeling_df.columns
        if c.startswith("ndvi_")
        or c in (
            "rain_total_mm",
            "tmean_avg_c",
            "tmax_max_c",
            "heat_stress_months",
            "heat_stress_excess_c",
        )
    ]
    non_sat_numeric_cols = [
        "year_trend",
        "area_thousand_acres",
        "area_change_pct",
        "lag1_yield_t_ha",
        "lag2_yield_t_ha",
        "rolling3_yield_t_ha",
        "district_mean_yield_t_ha",
    ]

    info = {
        "cutoff_month_count": cutoff_month_count,
        "active_months": list(active_months),
        "interpolated_ndvi_total": interpolated_total,
        "interpolated_ndvi_per_season": interpolated_per_season,
        "district_count": int(modeling_df["district"].nunique()),
        "modeling_rows": int(len(modeling_df)),
        "satellite_feature_columns": sat_feature_cols,
        "non_satellite_numeric_columns": non_sat_numeric_cols,
    }
    return modeling_df, info
