# Smart Farm Advisor — Punjab Wheat

An AI and agronomic decision-support system for **wheat farmers in Punjab, Pakistan**, featuring a **FastAPI** backend, a custom-themed **Streamlit** web interface, and a full **English / Urdu (اردو, RTL)** toggle.

---

## Modules & Data Provenance

| # | Module | Method | Data Source | Status |
|---|---|---|---|---|
| 1 | **Leaf Disease Detection** | PyTorch `MobileNetV2` transfer learning (`160x160`) + bilingual KB (`treatments.json`) | **Real**: 15-class wheat leaf & pest dataset (`data/raw/disease_images/`, leak-free deduplicated split of 5,907 images) | `is_synthetic: false` |
| 2 | **Yield Prediction** | Interactive Sentinel-2 10 m Map Field Selector + Region-independent satellite delta-target (`yield - lag1`) lead-time models (`lead_m1`..`lead_full`) + district-CSV fallback | **Real**: Live Planetary Computer Sentinel-2 L2A (10 m field NDVI) + MODIS `MOD13Q1` NDVI, `CHIRPS` rain, `ERA5-Land` temp (`34` districts) + Kaggle district CSV (`2000-01`–`2024-25`) | `is_synthetic: false` |
| 3 | **Irrigation Advisor** | Rule-based FAO-56 Hargreaves-Samani $ET_0$, wheat $K_c$, soil water balance | **Real / Live or Manual**: `crop_coefficients.json` + Open-Meteo 7-day forecast API (or offline manual entry) | Rule-based |
| 4 | **Fertilizer Recommender** | Rule-based Punjab calcareous soil N/P/K/pH interpreter & 50 kg bag math | **Real**: `soil_rules.json` (Olsen-P, Organic Matter %, Exchangeable K, pH, previous crop) | Rule-based |

> **Synthetic Fallback Policy**: Synthetic generators exist in `modules/disease_detection/synthetic_data.py` and `modules/yield_prediction/synthetic_data.py` **only** as an automatic fallback if real data is absent from `data/raw/`. Whenever synthetic data is active, `is_synthetic: true` is recorded in model metadata and a red-bordered **SYNTHETIC DATA** banner is displayed in the UI.

---

## Cross-Module Feedback Links

1. **Detected Disease → Yield**: Active leaf disease applies a severity-based yield reduction factor.
2. **Detected Disease → Irrigation**: Active fungal disease triggers morning-only watering guidance and discourages non-urgent irrigation.
3. **Detected Disease → Fertilizer**: Active fungal disease reduces recommended Nitrogen by 20% to limit lush, susceptible foliage.
4. **Water Stress → Yield**: Moderate/high/severe water stress from the FAO-56 water balance lowers projected yield.
5. **High Forecast Humidity → Disease Risk**: High forecast humidity (`>= 75%` avg or `>= 85%` peak) triggers a foliar disease inspection alert.

---

## Folder Structure

```text
a:\Ai\
├── .streamlit/config.toml            # Custom restrained agricultural theme
├── assets/
│   ├── logo_wheat.svg                # Custom wheat stalk brand logo & favicon
│   ├── styles.css                    # Custom CSS + RTL Urdu + responsive rules
│   └── fonts/                        # Bundled Inter & Noto Nastaliq Urdu (.woff2)
├── shared/                           # Config, i18n (EN/UR), districts, KB loader, data resolver, advisory service
├── config/
│   └── regions.json                  # Region-independent crop calendars, heat thresholds & district aliases
├── data/
│   ├── knowledge_base/               # treatments.json, crop_coefficients.json, soil_rules.json
│   ├── raw/
│   │   ├── disease_images/           # Real 15-class wheat disease dataset (train/valid/test)
│   │   ├── satellite/                # Earth Engine per-season NDVI & weather CSV exports (no synthetic fallback)
│   │   └── yield_data/               # Real Punjab district wheat CSV (2000-01 to 2024-25)
│   └── sample/                       # Synthetic fallback datasets (only used if raw/ is empty)
├── models/                           # Trained checkpoints, joblib models, satellite bundle, charts & metadata JSONs
├── modules/
│   ├── disease_detection/            # Module 1: MobileNetV2, dataset_prep, train, evaluate, predict
│   ├── satellite/                    # Region-independent loader, causal NDVI/weather features & lead-time yield trainer
│   ├── yield_prediction/             # Module 2: District-only delta-target baseline / fallback trainer & predictor
│   ├── irrigation_advisor/           # Module 3: FAO-56 water balance & Open-Meteo / manual forecasts
│   └── fertilizer_recommender/       # Module 4: Soil-test interpreter & DAP/Urea/SOP bag calculator
├── backend/                          # FastAPI REST API + Pydantic schemas
├── frontend/                         # Multi-page Streamlit app (Home, Disease, Yield, Irrigation, Fertilizer)
├── tests/                            # Unit & FastAPI integration tests
├── docs/screenshots/                 # UI screenshots (when captured)
├── README.md
├── PROJECT_SUMMARY.md
└── requirements.txt
```

---

## Setup & Run Instructions

### 1. Create and activate the Python 3.12 virtual environment
*(Python 3.11 or 3.12 is required for PyTorch compatibility.)*

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision
pip install -r requirements.txt
```

### 2. Local Offline Fonts (`assets/fonts/`)
Local font files are loaded via `@font-face` in `frontend/ui_helpers.py` with system font fallbacks if absent:
- `assets/fonts/Inter-Regular.woff2` and `Inter-Bold.woff2` (English UI)
- `assets/fonts/NotoNastaliqUrdu-Regular.woff2` and `NotoNastaliqUrdu-Bold.woff2` (Urdu RTL UI)

### 3. Train / Retrain Models (if needed)
```powershell
# Module 1 (real 15-class leak-free subset, CPU-friendly)
python -m modules.disease_detection.train --epochs 6 --image-size 160 --batch-size 16 --max-train-per-class 300

# Module 2 (district-only fallback, real Punjab CSV)
python -m modules.yield_prediction.train --test-years 5 --val-years 3 --crop wheat

# Module 2B (satellite NDVI + CHIRPS + ERA5-Land lead-time models: lead_m1..lead_full)
python -m modules.satellite.train_satellite_yield --region punjab_pakistan_wheat
```

#### Satellite Yield Performance (`2020-21` to `2024-25` Held-Out Test, `34` Matched Districts)
- **Previous-year baseline (`lag1`)**: `RMSE = 0.2562 t/ha (2.5924 md/ac)`, `R² = 0.8506`
- **Non-satellite ML (`ridge`, val-selected)**: `RMSE = 0.2760 t/ha (2.7924 md/ac)`, `R² = 0.8267`
- **Satellite `lead_m2` (Nov–Dec, `ridge`)**: `RMSE = 0.2167 t/ha (2.1921 md/ac)`, `R² = 0.8932`
- **Satellite `lead_full` (Nov–Apr, best by val, `ridge`)**: **`RMSE = 0.2043 t/ha (2.0669 md/ac)`**, `MAE = 0.1616 t/ha (1.6354 md/ac)`, **`R² = 0.9050`** (`32` districts excluding boundary-flagged `Jhang`/`Sheikhupura`: `RMSE = 0.2064 t/ha`, `R² = 0.9074`).
- Full tables and limitations (district-level ground truth, 250 m resolution, 24 cloud-filled NaNs, 34/36 districts, `Chiniot`/`Nankana Sahib` non-satellite fallback, 5 test seasons) are documented in [PROJECT_SUMMARY.md](file:///a:/Ai/PROJECT_SUMMARY.md).

### 4. Start the Backend and Streamlit App
Open two terminals inside `A:\Ai` with `.venv` activated:

**Terminal 1 — FastAPI Backend** (Swagger docs at `http://127.0.0.1:8000/docs`):
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Streamlit Interface** (opens at `http://localhost:8501`):
```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

*(If Streamlit is launched standalone without Terminal 1, `frontend/api_client.py` automatically falls back to the local `shared.advisory_service`.)*

### 5. Run Unit & API Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Adding or Replacing Real Data

- **Disease images**: Place class folders (or `train/`, `valid/`, `test/` splits) inside `data/raw/disease_images/`. `shared/data_resolver.py` and `modules/disease_detection/train.py` automatically detect real images, deduplicate across splits, and set `is_synthetic: false`.
- **District yield CSV**: Place a CSV with `District`, `Year`, `Area('000 acres)`, `Production('000 tonns)`, `Yield(tonnes_per_acre)` inside `data/raw/yield_data/`. `modules/yield_prediction/train.py` automatically prefers it over synthetic fallback data.
- **Pilot crop parameter**: Controlled via `DEFAULT_CROP` in `shared/config.py` (currently `"wheat"`).
