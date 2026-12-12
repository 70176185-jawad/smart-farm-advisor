# Google Earth Engine Export Guide (Satellite NDVI & Weather)

This guide explains how to export **MODIS 250 m cropland-masked NDVI** (`ndvi_timeseries_*.csv`) and **CHIRPS + ERA5-Land monthly weather** (`weather_monthly_*.csv`) for any region configured in `config/regions.json` (pilot: `punjab_pakistan_wheat`, seasons `2000-01` to `2024-25`).

---

## Step 1: Create a Free Earth Engine Account & Cloud Project

Google Earth Engine now requires linking every account to a **Google Cloud Project** (free for noncommercial academic/student projects):

1. Open [https://code.earthengine.google.com/register](https://code.earthengine.google.com/register) and sign in with your Google account.
2. Choose **Register a Noncommercial or Commercial Cloud Project**.
3. Select **Unpaid usage** (free tier for students, research, and education).
4. Choose **Academia & Research** (or **Individual / Personal**), then click **Next**.
5. Keep the suggested Cloud Project ID (or enter a name like `smart-farm-advisor-ee`) and click **Continue to Summary**.
6. Accept the Terms of Service and click **Confirm**, then click **Enable API** if prompted to activate the Earth Engine API.
7. Open the **Earth Engine Code Editor** at [https://code.earthengine.google.com/](https://code.earthengine.google.com/).

---

## Step 2: Verify Catalog Asset IDs Before Exporting

In the Earth Engine Code Editor top search bar, confirm these assets resolve in your catalog:
1. **District Boundaries** (choose one):
   - Primary: `FAO/GAUL/2015/level2`
   - Alternative (if FAO GAUL is unavailable or missing newer districts): `WM/geoLab/geoBoundaries/600/ADM2` (paired with `WM/geoLab/geoBoundaries/600/ADM1`)
2. **MODIS NDVI**: `MODIS/061/MOD13Q1`
3. **Cropland Mask**: `ESA/WorldCover/v200` (class `40` = Cropland)
4. **Rainfall**: `UCSB-CHG/CHIRPS/DAILY`
5. **Temperature**: `ECMWF/ERA5_LAND/MONTHLY_AGGR`

---

## Step 3: Paste & Run the Export Script in Batches

1. Open [export_features.js](file:///a:/Ai/docs/earth_engine/export_features.js) and copy its entire contents into the Earth Engine Code Editor center pane.
2. Check the configuration block at the top:
   - `REGION_CONFIG.region_id`: `'punjab_pakistan_wheat'` (or your custom region ID)
   - `BOUNDARY_SOURCE`: `'FAO_GAUL'` (or switch to `'GEOBOUNDARIES'` if preferred)
   - `BATCH_START_YEAR` / `BATCH_END_YEAR`: keep at 5 seasons per batch so exports stay well inside Earth Engine limits:
     - Batch 1: `2000` to `2004`
     - Batch 2: `2005` to `2009`
     - Batch 3: `2010` to `2014`
     - Batch 4: `2015` to `2019`
     - Batch 5: `2020` to `2024`
3. Click **Run** (top toolbar).
   - Check the **Console** tab (right side) to confirm the district count and names look right.
4. Switch to the **Tasks** tab (top-right):
   - You will see `ndvi_<region_id>_<season>` and `weather_<region_id>_<season>` tasks listed.
   - Click **Run** next to each task (keep default Drive folder `smart_farm_advisor_<region_id>`).
   - Wait for the tasks to turn blue/completed, then update `BATCH_START_YEAR` / `BATCH_END_YEAR` for the next 5-year batch.

---

## Step 4: Download CSVs from Google Drive & Place Locally

1. Open [Google Drive](https://drive.google.com/) and open the folder `smart_farm_advisor_punjab_pakistan_wheat` (or your `region_id` folder).
2. Download all exported `.csv` files (`ndvi_timeseries_*.csv` and `weather_monthly_*.csv`).
3. Place them inside:
   ```text
   A:\Ai\data\raw\satellite\punjab_pakistan_wheat\
   ```
   *(The loader accepts either per-season batch files like `ndvi_timeseries_punjab_pakistan_wheat_2000-01.csv` or merged `ndvi_timeseries.csv` and `weather_monthly.csv` files.)*

---

## Step 5: Validate Loaded Files in Python

Run the satellite loader check from `A:\Ai`:

```powershell
.\.venv\Scripts\python.exe -m modules.satellite.loader --region punjab_pakistan_wheat
```

It will validate every CSV schema, report any missing seasons or months, exclude non-target territories (e.g. `Islamabad`) and incomplete records per `config/regions.json`, and print any unmatched boundary-vs-yield district names so you can add exact aliases to `config/regions.json` if needed.
