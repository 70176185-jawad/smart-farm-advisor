/**
 * Smart Farm Advisor — Region-Independent Satellite Feature Exporter (Google Earth Engine)
 *
 * BEFORE RUNNING:
 * 1. Verify your district boundary asset exists in the Earth Engine Data Catalog search bar:
 *    - Option A (default): 'FAO/GAUL/2015/level2'
 *    - Option B (alternative): 'WM/geoLab/geoBoundaries/600/ADM2' (with ADM1 filter 'WM/geoLab/geoBoundaries/600/ADM1')
 *    If FAO/GAUL/2015/level2 is unavailable or outdated for your region, switch BOUNDARY_SOURCE to 'GEOBOUNDARIES'.
 * 2. Verify cropland mask & MODIS/CHIRPS/ERA5-Land assets exist:
 *    - 'MODIS/061/MOD13Q1'
 *    - 'ESA/WorldCover/v200'
 *    - 'UCSB-CHG/CHIRPS/DAILY'
 *    - 'ECMWF/ERA5_LAND/MONTHLY_AGGR'
 * 3. Adjust REGION_CONFIG (matching config/regions.json) and BATCH_START_YEAR / BATCH_END_YEAR
 *    to export in small batches (e.g., 5 seasons at a time) so tasks stay within GEE limits.
 */

// ===================== 1. CONFIGURE REGION & BATCH =====================
var REGION_CONFIG = {
  region_id: 'punjab_pakistan_wheat',
  crop: 'wheat',
  country_name: 'Pakistan',       // Used when BOUNDARY_SOURCE === 'FAO_GAUL'
  country_iso3: 'PAK',            // Used when BOUNDARY_SOURCE === 'GEOBOUNDARIES'
  admin1_name: 'Punjab',          // Province/state filter (set null for whole country)
  sowing_month: 11,               // November
  harvest_month: 4,               // April
  crosses_calendar_year: true,    // Nov (year Y) -> Apr (year Y+1)
  season_window_months: [11, 12, 1, 2, 3, 4],
  cropland_class_value: 40        // ESA WorldCover class 40 = Cropland
};

// Boundary catalog switch: 'FAO_GAUL' or 'GEOBOUNDARIES'
var BOUNDARY_SOURCE = 'FAO_GAUL';

// Export in 5-season batches (run 2000..2004, then 2005..2009, ..., 2020..2024)
var BATCH_START_YEAR = 2000;
var BATCH_END_YEAR = 2004;

var DRIVE_FOLDER = 'smart_farm_advisor_' + REGION_CONFIG.region_id;


// ===================== 2. LOAD DISTRICT BOUNDARIES =====================
function loadDistrictBoundaries() {
  if (BOUNDARY_SOURCE === 'FAO_GAUL') {
    var gaul = ee.FeatureCollection('FAO/GAUL/2015/level2')
      .filter(ee.Filter.eq('ADM0_NAME', REGION_CONFIG.country_name));
    if (REGION_CONFIG.admin1_name) {
      gaul = gaul.filter(ee.Filter.eq('ADM1_NAME', REGION_CONFIG.admin1_name));
    }
    return gaul.map(function(f) {
      return f.set('district_name', f.get('ADM2_NAME'));
    });
  }

  if (BOUNDARY_SOURCE === 'GEOBOUNDARIES') {
    var adm2 = ee.FeatureCollection('WM/geoLab/geoBoundaries/600/ADM2')
      .filter(ee.Filter.eq('shapeGroup', REGION_CONFIG.country_iso3));
    if (REGION_CONFIG.admin1_name) {
      var adm1 = ee.FeatureCollection('WM/geoLab/geoBoundaries/600/ADM1')
        .filter(ee.Filter.eq('shapeGroup', REGION_CONFIG.country_iso3))
        .filter(ee.Filter.eq('shapeName', REGION_CONFIG.admin1_name));
      var adm1Geom = adm1.geometry();
      // Filter districts whose centroid falls inside the target province/state
      adm2 = adm2.filter(ee.Filter.bounds(adm1Geom)).filter(
        ee.Filter.eq('inside_adm1', 1)
      );
      // Re-attach centroid check cleanly:
      adm2 = ee.FeatureCollection('WM/geoLab/geoBoundaries/600/ADM2')
        .filter(ee.Filter.eq('shapeGroup', REGION_CONFIG.country_iso3))
        .filterBounds(adm1Geom)
        .map(function(f) {
          var isInside = adm1Geom.contains(f.geometry().centroid(100), 100);
          return f.set('inside_adm1', isInside);
        })
        .filter(ee.Filter.eq('inside_adm1', true));
    }
    return adm2.map(function(f) {
      return f.set('district_name', f.get('shapeName'));
    });
  }

  throw new Error('Unknown BOUNDARY_SOURCE: ' + BOUNDARY_SOURCE);
}

var districts = loadDistrictBoundaries();
print('District count loaded (' + BOUNDARY_SOURCE + '):', districts.size());
print('Sample district names:', districts.aggregate_array('district_name').slice(0, 15));
Map.centerObject(districts, 6);
Map.addLayer(districts, {color: '1F5130'}, 'District Boundaries');


// ===================== 3. CROPLAND MASK (ESA WorldCover) =====================
var worldCover = ee.ImageCollection('ESA/WorldCover/v200').first();
var croplandMask = worldCover.select('Map')
  .eq(REGION_CONFIG.cropland_class_value)
  .selfMask();


// ===================== 4. PER-SEASON EXPORT HELPERS =====================
function formatSeasonLabel(startYear) {
  if (!REGION_CONFIG.crosses_calendar_year) {
    return '' + startYear;
  }
  var nextTwo = ('0' + ((startYear + 1) % 100)).slice(-2);
  return startYear + '-' + nextTwo;
}

function getSeasonDateRange(startYear) {
  var startMonth = REGION_CONFIG.sowing_month;
  var endMonth = REGION_CONFIG.harvest_month;
  var endYear = REGION_CONFIG.crosses_calendar_year ? (startYear + 1) : startYear;
  var startDate = ee.Date.fromYMD(startYear, startMonth, 1);
  // Exclusive end date = 1st day of month after harvest_month
  var endDate = ee.Date.fromYMD(endYear, endMonth, 1).advance(1, 'month');
  return {start: startDate, end: endDate};
}

function buildSeasonNdviTable(startYear, seasonLabel, range) {
  var modis = ee.ImageCollection('MODIS/061/MOD13Q1')
    .filterDate(range.start, range.end)
    .filterBounds(districts);

  var perImageTables = modis.map(function(img) {
    var qaGood = img.select('SummaryQA').lte(1).unmask(0);
    var ndviScaled = img.select('NDVI').multiply(0.0001)
      .updateMask(croplandMask)
      .updateMask(qaGood)
      .rename('ndvi_mean');
    var validFracBand = qaGood
      .updateMask(croplandMask)
      .rename('valid_pixel_fraction');

    var combined = ndviScaled.addBands(validFracBand);
    var imgDate = img.date().format('YYYY-MM-dd');

    var reduced = combined.reduceRegions({
      collection: districts,
      reducer: ee.Reducer.mean(),
      scale: 250,
      tileScale: 4
    });

    return reduced.map(function(feat) {
      return ee.Feature(null, {
        region_id: REGION_CONFIG.region_id,
        district: feat.get('district_name'),
        season: seasonLabel,
        date: imgDate,
        ndvi_mean: feat.get('ndvi_mean'),
        valid_pixel_fraction: feat.get('valid_pixel_fraction')
      });
    });
  });

  return perImageTables.flatten();
}

function buildSeasonWeatherTable(startYear, seasonLabel) {
  var months = REGION_CONFIG.season_window_months;
  var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY');
  var era5 = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR');

  var perMonthTables = ee.List(months).map(function(m) {
    var monthNum = ee.Number(m);
    var calYear = ee.Number(
      REGION_CONFIG.crosses_calendar_year
        ? ee.Algorithms.If(monthNum.gte(REGION_CONFIG.sowing_month), startYear, startYear + 1)
        : startYear
    );
    var mStart = ee.Date.fromYMD(calYear, monthNum, 1);
    var mEnd = mStart.advance(1, 'month');

    var rainImg = chirps.filterDate(mStart, mEnd)
      .select('precipitation')
      .sum()
      .rename('rain_mm');

    var eraImg = era5.filterDate(mStart, mEnd).first();
    var tmeanImg = eraImg.select('temperature_2m').subtract(273.15).rename('tmean_c');
    var tmaxImg = eraImg.select('temperature_2m_max').subtract(273.15).rename('tmax_c');

    var weatherImg = rainImg.addBands(tmeanImg).addBands(tmaxImg);

    var reduced = weatherImg.reduceRegions({
      collection: districts,
      reducer: ee.Reducer.mean(),
      scale: 5000,
      tileScale: 2
    });

    return reduced.map(function(feat) {
      return ee.Feature(null, {
        region_id: REGION_CONFIG.region_id,
        district: feat.get('district_name'),
        season: seasonLabel,
        year: calYear,
        month: monthNum,
        rain_mm: feat.get('rain_mm'),
        tmean_c: feat.get('tmean_c'),
        tmax_c: feat.get('tmax_c')
      });
    });
  });

  return ee.FeatureCollection(perMonthTables).flatten();
}


// ===================== 5. QUEUE PER-SEASON EXPORTS =====================
for (var yr = BATCH_START_YEAR; yr <= BATCH_END_YEAR; yr++) {
  var seasonLabel = formatSeasonLabel(yr);
  var range = getSeasonDateRange(yr);

  var ndviTable = buildSeasonNdviTable(yr, seasonLabel, range);
  Export.table.toDrive({
    collection: ndviTable,
    description: 'ndvi_' + REGION_CONFIG.region_id + '_' + seasonLabel,
    folder: DRIVE_FOLDER,
    fileNamePrefix: 'ndvi_timeseries_' + REGION_CONFIG.region_id + '_' + seasonLabel,
    fileFormat: 'CSV',
    selectors: ['region_id', 'district', 'season', 'date', 'ndvi_mean', 'valid_pixel_fraction']
  });

  var weatherTable = buildSeasonWeatherTable(yr, seasonLabel);
  Export.table.toDrive({
    collection: weatherTable,
    description: 'weather_' + REGION_CONFIG.region_id + '_' + seasonLabel,
    folder: DRIVE_FOLDER,
    fileNamePrefix: 'weather_monthly_' + REGION_CONFIG.region_id + '_' + seasonLabel,
    fileFormat: 'CSV',
    selectors: ['region_id', 'district', 'season', 'year', 'month', 'rain_mm', 'tmean_c', 'tmax_c']
  });
}

print(
  'Queued tasks for seasons ' + formatSeasonLabel(BATCH_START_YEAR) +
  ' to ' + formatSeasonLabel(BATCH_END_YEAR) +
  '. Open the Tasks tab on the right and click Run.'
);
