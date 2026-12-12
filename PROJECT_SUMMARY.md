# Smart Farm Advisor — Project Summary

## Overview

**Smart Farm Advisor** is a student AI decision-support system for **wheat farmers in Punjab, Pakistan** (configurable pilot crop: `wheat`). It combines transfer-learning computer vision, historical district yield modeling, FAO-56 irrigation water-balance rules, and Punjab soil-test fertilizer recommendations behind a **FastAPI** backend and a bilingual **English / Urdu (RTL)** **Streamlit** interface.

---

## Module Architecture & Observed Metrics

### Module 1: Leaf Disease Detection + Treatment Knowledge Base (`modules/disease_detection/`)
- **Data**: **Real** 15-class wheat leaf & pest dataset in `data/raw/disease_images/` (`14,154` raw PNGs).
- **Leak-free curation**: Exact byte (`SHA-256`) + perceptual (`128-bit` 8-orientation dihedral `HV-dHash`, `hamming_threshold=4`) clustering grouped augmented/flipped copies strictly into single splits and excluded **`321` cross-class conflict groups (`911` images)**. Subset capped at `<= 300` train images/class: **`4,183` train / `862` valid / `862` test (`5,907` total)**.
- **Model & Training**: PyTorch `MobileNetV2` (ImageNet transfer learning, frozen backbone, `160x160`, `6` epochs on CPU, `is_synthetic: false`).
- **Observed Held-Out Test Results**:
  - **Overall Test Accuracy**: **`66.59%`** (`0.6659` on `862` unseen test images)
  - **Strongest classes (F1)**: `Fusarium Head Blight` (`0.9037`), `Yellow Rust` (`0.8525`), `Septoria` (`0.8182`), `Blast` (`0.7778`), `Brown Rust` (`0.7731`), `Healthy` (`0.7662`), `Mildew` (`0.7463`), `Common Root Rot` (`0.7259`).
  - **Weakest classes (F1)**: `Tan spot` (`0.3401`), `Leaf Blight` (`0.4000`, often confused with `Tan spot`), `Smut` (`0.4250`), `Black Rust` (`0.5000`), `Aphid` (`0.5149`), `Mite` (`0.5946`), and `Stem fly` (`0.5778`, **only `23` test images — statistically unreliable**).
- **Safety & UX**: Top-3 confidence display, low-confidence fallback (`"Not sure, consult an expert"` below `0.60`), caution note on `"Healthy"` predictions, bilingual treatments (`treatments.json`), and `"needs_expert_review": true` (general guidance, no chemical doses) on the 8 newly added classes.

### Module 2: District Wheat Yield Prediction (`modules/yield_prediction/`)
- **Data**: **Real** Kaggle Punjab district-wise wheat dataset (`data/raw/yield_data/yield dataset.csv`, source: `muhammadsohaib15/punjab-district-wise-wheat-yield-and-production`), `2000-01` to `2024-25` (`925` raw rows).
- **Territory & Cleaning (`36` Punjab districts)**: Excluded **`Islamabad`** (`25` rows) so only the **36 Punjab districts** remain. Excluded `14` rows with blank `Area`/`Production` (`Chiniot 2000-01..2008-09` and `Nankana Sahib 2000-01..2004-05`), and dropped the initial `72` rows lacking 2-year lags (`814` modeling rows, `is_synthetic: false`).
- **Delta-Target Formulation & Features**:
  - Target: year-over-year yield change `delta_yield_t_ha = yield_t_ha - lag1_yield_t_ha`, reconstructed at inference via `lag1_yield_t_ha + predicted_delta` so tree models can extrapolate above the training yield ceiling.
  - Features (strictly causal): `district`, `year_trend`, `area_thousand_acres`, `area_change_pct`, `lag1_yield_t_ha`, `lag2_yield_t_ha`, `rolling3_yield_t_ha`, and `district_mean_yield_t_ha` (up to prior year).
- **Leak-Free Chronological Tuning & Evaluation**:
  - Hyperparameters and model family selection were tuned strictly on the pre-test validation block (`2017–2019`, `108` rows, trained on `2002–2016`, `526` rows), then refit on `2002–2019` (`634` rows) and evaluated **once** on held-out `2020-21` to `2024-25` (`180` rows across `36` districts).

| Model / Baseline (Held-Out `2020-21` to `2024-25`) | RMSE (t/ha) | MAE (t/ha) | RMSE (md/ac) | MAE (md/ac) | R² |
|---|---:|---:|---:|---:|---:|
| Baseline: Previous Year's District Yield (`lag1`) | 0.2550 | 0.1978 | 2.5795 | 2.0016 | 0.8489 |
| Baseline: District Historical Mean (up to prior year) | 0.5810 | 0.5349 | 5.8779 | 5.4116 | 0.2157 |
| Delta-Target `RandomForestRegressor` | 0.2275 | 0.1767 | 2.3017 | 1.7873 | 0.8797 |
| Delta-Target `XGBRegressor` | **0.2243** | **0.1724** | **2.2689** | **1.7445** | **0.8831** |
| **Delta-Target `Ridge` (`alpha=10.0`, selected by `2017–2019` val RMSE)** | 0.2773 | 0.2355 | 2.8058 | 2.3823 | 0.8213 |

- **Honest Validation vs. Test Note**:
  - Because `2017–2019` was a temporary plateau/dip before the `2020–2024` surge, validation tuning (`2017–2019`) selected **`ridge_delta`** (`val RMSE = 0.2491 t/ha`, `R² = 0.8497`), which scored `RMSE = 0.2773 t/ha` (`R² = 0.8213`) on `2020–2024` and **did not beat** the previous-year persistence baseline (`0.2550 t/ha`).
  - Meanwhile, switching to the delta target enabled **`xgboost_delta`** (`RMSE = 0.2243 t/ha`, `R² = 0.8831`) and **`random_forest_delta`** (`RMSE = 0.2275 t/ha`, `R² = 0.8797`) to **outperform** the previous-year baseline on `2020–2024`, confirming that delta-target formulation solves the tree extrapolation limit. To preserve zero test-set leakage, the model selected strictly by validation (`ridge_delta`) is kept as the active saved model rather than retroactively picking on the test set.

### Module 2B: Region-Independent Satellite Yield Upgrade (`modules/satellite/`)
- **Satellite Data (`is_synthetic: false`)**:
  - **25 NDVI CSVs** (`MODIS/061/MOD13Q1`, 250 m, `SummaryQA <= 1`, cropland-masked to `ESA/WorldCover/v200` class `40`) and **25 Weather CSVs** (`UCSB-CHG/CHIRPS/DAILY` rainfall mm + `ECMWF/ERA5_LAND/MONTHLY_AGGR` `tmean_c`, `tmax_c`), seasons `2000-01` to `2024-25` in `data/raw/satellite/punjab_pakistan_wheat/`.
  - **Duplicate `(1)` Export Check**: All 20 `(1)` NDVI files (`2005-06` to `2024-25`) were excluded from training via pattern matching and compared against originals on `(district, date)` keys: `0` missing keys across 20 pairs, `max_abs_diff(ndvi_mean) = 1.1324e-14`, `max_abs_diff(valid_pixel_fraction) = 1.2212e-15` (numerically identical exports).
  - **District Matching & Boundary Mismatch (`34` vs `32` districts)**:
    - Exact alias mapping in `config/regions.json` (`"<Name> District" -> "<Name>"`) matched **`34` districts** cleanly.
    - **`Chiniot`** (carved from Jhang in 2009) and **`Nankana Sahib`** (carved from Sheikhupura in 2005) are absent from `FAO/GAUL/2015/level2`; they are **excluded from satellite training** and automatically routed by `predict_yield_satellite_or_fallback()` to the non-satellite district model.
    - Because those two newer districts are missing from 2015 boundaries, **`Jhang` and `Sheikhupura` polygons cover the pre-split undivided areas** while post-2005/2009 yield CSV rows cover only the smaller post-split districts. Both are flagged in config (`boundary_mismatch_warning` in UI/API), and test metrics are reported both with all `34` districts (`test=170` rows) and excluding those 2 (`32` districts, `test=160` rows).
  - **Time-Interpolated Features & Cloud Gap Filling**:
    - Built strictly causal calendar-month and daily time-interpolated (`np.interp` + `np.trapezoid`) NDVI features (`11` vs `12` composites handled identically without composite-index bias), within-`(district, season)` cloud-NaN interpolation (`24` NaNs across 9,962 rows: `2002-03`: 2, `2019-20`: 1, `2023-24`: 21), causal prior-season NDVI anomalies, seasonal rainfall, mean temperature, heat-stress threshold months (`Tmax >= 32.0 °C` in `[3, 4]`), and 5 lead times (`lead_m1`..`lead_m4`, `lead_full`).

#### Held-Out Test Comparison (`2020-21` to `2024-25`) — All Lead Times (34 Districts | 32 Excluding Jhang & Sheikhupura)

| Model / Lead Time | 34d RMSE (t/ha) | 34d MAE (t/ha) | 34d RMSE (md/ac) | 34d MAE (md/ac) | 34d R² | 32d RMSE (t/ha) | 32d R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline: Previous-Year Yield (`lag1`) | 0.2562 | 0.1978 | 2.5924 | 2.0007 | 0.8506 | 0.2585 | 0.8548 |
| Baseline: Historical Mean (prior yrs) | 0.5807 | 0.5336 | 5.8750 | 5.3984 | 0.2327 | 0.5833 | 0.2608 |
| Non-Satellite ML (val-sel `ridge`) | 0.2760 | 0.2335 | 2.7924 | 2.3619 | 0.8267 | 0.2779 | 0.8322 |
| `lead_m1` (Nov) — Val-sel `ridge` | 0.2594 | 0.2143 | 2.6240 | 2.1682 | 0.8469 | 0.2624 | 0.8504 |
| `lead_m1` (Nov) — `random_forest` | 0.2479 | 0.1924 | 2.5084 | 1.9464 | 0.8601 | 0.2514 | 0.8627 |
| `lead_m1` (Nov) — `xgboost` | 0.2364 | 0.1851 | 2.3916 | 1.8728 | 0.8728 | 0.2382 | 0.8767 |
| `lead_m2` (Nov–Dec) — Val-sel `ridge` | 0.2167 | 0.1703 | 2.1921 | 1.7226 | 0.8932 | 0.2184 | 0.8963 |
| `lead_m2` (Nov–Dec) — `random_forest` | 0.2455 | 0.1900 | 2.4837 | 1.9217 | 0.8629 | 0.2483 | 0.8660 |
| `lead_m2` (Nov–Dec) — `xgboost` | 0.2169 | 0.1711 | 2.1940 | 1.7307 | 0.8930 | 0.2184 | 0.8964 |
| `lead_m3` (Nov–Jan) — Val-sel `ridge` | 0.2198 | 0.1750 | 2.2235 | 1.7703 | 0.8901 | 0.2219 | 0.8930 |
| `lead_m3` (Nov–Jan) — `random_forest` | 0.2464 | 0.1979 | 2.4930 | 2.0026 | 0.8618 | 0.2496 | 0.8647 |
| `lead_m3` (Nov–Jan) — `xgboost` | 0.2226 | 0.1803 | 2.2523 | 1.8237 | 0.8872 | 0.2252 | 0.8898 |
| `lead_m4` (Nov–Feb) — Val-sel `ridge` | 0.2170 | 0.1744 | 2.1957 | 1.7640 | 0.8928 | 0.2193 | 0.8956 |
| `lead_m4` (Nov–Feb) — `random_forest` | 0.2349 | 0.1951 | 2.3764 | 1.9738 | 0.8745 | 0.2375 | 0.8775 |
| `lead_m4` (Nov–Feb) — `xgboost` | 0.2123 | 0.1751 | 2.1477 | 1.7719 | 0.8975 | 0.2136 | 0.9009 |
| **`lead_full` (Nov–Apr) — Val-sel `ridge` (Best)** | **0.2043** | **0.1616** | **2.0669** | **1.6354** | **0.9050** | **0.2064** | **0.9074** |
| `lead_full` (Nov–Apr) — `random_forest` | 0.2341 | 0.1926 | 2.3680 | 1.9482 | 0.8753 | 0.2365 | 0.8785 |
| `lead_full` (Nov–Apr) — `xgboost` | 0.2137 | 0.1705 | 2.1620 | 1.7249 | 0.8961 | 0.2150 | 0.8996 |

- **Key Result**: Adding MODIS NDVI + CHIRPS + ERA5-Land clearly helps. By Month 2 (`lead_m2`, Dec), validation-selected `ridge` drops test RMSE from `0.2562` (lag1 baseline) / `0.2760` (non-satellite ML) down to `0.2167 t/ha` (`R² = 0.8932`), reaching **`0.2043 t/ha` (`2.0669 md/ac`, `R² = 0.9050`)** at full season (`lead_full`). Feature importance (`models/yield_satellite_feature_importance.png`) confirms strong signal from `rain_total_mm`, `ndvi_auc_anomaly`, `ndvi_m4`, and `ndvi_m5` alongside district yield memory.

### Module 2C: Interactive Satellite Map Field Estimator (`modules/satellite/field_estimator.py`)
- **Interactive Polygon Draw UI**: Embedded `folium` / `streamlit-folium` Esri Satellite + OpenStreetMap switcher on the Yield page allowing users to zoom to any farmland in Punjab and outline a specific plot (`Polygon` or `Rectangle`).
- **Live 10 m Sentinel-2 Calibration (`POST /api/v1/yield/predict-field`)**: Computes WGS-84 geodesic area (`acres` & `ha`), auto-detects the nearest of all `36` Punjab districts, fetches real cloud-masked (`SCL`) 10 m `B04`/`B08` NDVI imagery from Microsoft Planetary Computer STAC (`Peak Rabi Jan–Mar` or `Recent 90 Days`), compares plot NDVI against surrounding cropland vegetation, adjusts the district satellite baseline within bounded `±20%` elasticity, renders an inline Sentinel-2 NDVI heatmap patch, and reports `maunds/acre` plus total expected plot `maunds` and `tonnes`. Transparently labeled as a **District-Calibrated Field Estimate** (no synthetic NDVI fallback if offline).

### Module 3: Rule-Based FAO-56 Irrigation Advisor (`modules/irrigation_advisor/`)
- **Method**: FAO-56 Hargreaves-Samani $ET_0$, interpolated wheat $K_c$ (`0.35 → 1.15 → 0.30`) and rooting depth $Z_r$ (`0.20 → 1.20 m`), soil texture TAW/RAW (`sandy_loam`, `loam`, `clay_loam`), effective rainfall, and Punjab critical growth stage alerts (CRI, tillering, booting/flowering, milking, maturity cutoff).
- **Weather Sources**: Supports both **live 7-day Open-Meteo forecasts** (`api.open-meteo.com`) and **offline manual 7-day forecast entry**.

### Module 4: Rule-Based Fertilizer Recommender (`modules/fertilizer_recommender/`)
- **Method**: Rule-based interpreter using `data/knowledge_base/soil_rules.json` for Organic Matter % / Available N, Olsen P, Exchangeable K, soil pH (calcareous alkaline & Zinc warning above pH 8.2), irrigated vs. rainfed targets, previous-crop adjustments (`rice`, `cotton`, `maize`, `legume`, `fallow`), 50 kg bag counts (`DAP 18-46-0`, `Urea 46-0-0`, `SOP 0-0-50`), and split-application schedules.

---

## Real vs. Synthetic Data Status

| Component | Real or Synthetic | Notes |
|---|---|---|
| Leaf Disease CNN (`models/disease_cnn.pt`) | **Real (`is_synthetic: false`)** | Trained on leak-free subset of Kaggle 15-class real dataset (`data/raw/disease_images/`). |
| Yield Regressor — District CSV (`models/yield_model.joblib`) | **Real (`is_synthetic: false`)** | Fallback for Chiniot & Nankana Sahib; trained on real Punjab district CSV (`2000-01` to `2024-25`). |
| Yield Regressor — Satellite (`models/yield_satellite_model.joblib`) | **Real (`is_synthetic: false`)** | MODIS `MOD13Q1` NDVI + `CHIRPS` rain + `ERA5-Land` temp + district CSV (`34` matched districts). |
| Irrigation Advisor | **Real Physics + Live/Manual Weather** | FAO-56 equations + Open-Meteo API or manual user entry; no synthetic ML weights. |
| Fertilizer Recommender | **Real Agronomic Rules** | Thresholds & product math from `soil_rules.json`; no synthetic ML weights. |
| Synthetic Generators (`synthetic_data.py`) | **Fallback only** | Used strictly when `data/raw/` is empty or during isolated unit tests; always labeled synthetic. |

---

## Cross-Module Feedback Links

- **Detected Disease → Yield**: Applies severity-based yield reduction (`-8%` to `-18%`).
- **Detected Disease → Irrigation**: Fungal detections advise morning-only irrigation and avoiding unnecessary canopy wetness.
- **Detected Disease → Fertilizer**: Fungal detections reduce Nitrogen recommendations by `20%`.
- **Water Stress → Yield**: Moderate/high/severe soil moisture stress reduces projected yield (`-8%` to `-22%`).
- **High Humidity → Disease Risk**: High forecast humidity triggers an early leaf-inspection warning.

---

## Known Limitations & Future Work

1. **Disease Confusion & Small Classes**: Frozen MobileNetV2 at 6 CPU epochs confuses visually similar foliar spots (`Tan spot` vs. `Leaf Blight`), and `Stem fly` has only `23` test samples. Fine-tuning upper CNN blocks on GPU with more verified field photos from Punjab would improve accuracy.
2. **Satellite Yield Limitations (Pilot Validation Scope)**:
   - **District-level only**: Ground-truth yields are aggregated district averages rather than field-level harvest measurements.
   - **Coarse spatial & mixed-crop resolution**: 250 m MODIS pixels masked by static `ESA WorldCover v200` class 40 capture all cropland inside a district (not wheat-only polygons).
   - **Cloud gaps**: `24` fully cloud-masked `ndvi_mean` values (`2023-24`: 21, `2002-03`: 2, `2019-20`: 1) required within-season linear interpolation.
   - **District & boundary coverage**: Only `34` of `36` Punjab districts match `FAO GAUL 2015`; `Chiniot` and `Nankana Sahib` fall back to the non-satellite model, while `Jhang` and `Sheikhupura` retain undivided pre-2005/2009 polygons.
   - **Short held-out test horizon & regional transferability**: Metrics reflect only `5` held-out test seasons (`2020-21` to `2024-25`) validated specifically for the `punjab_pakistan_wheat` pilot; other regions in `config/regions.json` require local validation before deployment.
3. **Soil & Farm Inputs**: Irrigation water balance estimates starting depletion when tensiometer data is absent; soil-test thresholds rely on general Punjab calcareous guidelines rather than field-specific soil electrical conductivity (EC) / salinity tests.
4. **Urdu Typography Check**: Local `Inter` and `Noto Nastaliq Urdu` `.woff2` fonts are bundled in `assets/fonts/` for offline consistency; field usability testing with farmers on low-end Android phones is recommended.
