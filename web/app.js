(() => {
  const PUNJAB_36_COORDS = {
    "Attock": [33.7680, 72.3607],
    "Bahawalnagar": [29.9987, 73.2536],
    "Bahawalpur": [29.3956, 71.6836],
    "Bhakkar": [31.6253, 71.0657],
    "Chakwal": [32.9328, 72.8630],
    "Chiniot": [31.7292, 72.9822],
    "Dera Ghazi Khan": [30.0489, 70.6455],
    "Faisalabad": [31.4504, 73.1350],
    "Gujranwala": [32.1877, 74.1945],
    "Gujrat": [32.5731, 74.0750],
    "Hafizabad": [32.0712, 73.6895],
    "Jhang": [31.2781, 72.3317],
    "Jhelum": [32.9425, 73.7257],
    "Kasur": [31.1179, 74.4408],
    "Khanewal": [30.3017, 71.9321],
    "Khushab": [32.2967, 72.3525],
    "Lahore": [31.5204, 74.3587],
    "Layyah": [30.9613, 70.9390],
    "Lodhran": [29.5405, 71.6336],
    "Mandi Bahauddin": [32.5870, 73.4912],
    "Mianwali": [32.5839, 71.5370],
    "Multan": [30.1575, 71.5249],
    "Muzaffargarh": [30.0736, 71.1805],
    "Nankana Sahib": [31.4492, 73.7125],
    "Narowal": [32.1014, 74.8730],
    "Okara": [30.8090, 73.4508],
    "Pakpattan": [30.3431, 73.3894],
    "Rahim Yar Khan": [28.4212, 70.2989],
    "Rajanpur": [29.1041, 70.3297],
    "Rawalpindi": [33.5651, 73.0169],
    "Sahiwal": [30.6682, 73.1114],
    "Sargodha": [32.0836, 72.6711],
    "Sheikhupura": [31.7167, 73.9850],
    "Sialkot": [32.4945, 74.5229],
    "Toba Tek Singh": [30.9709, 72.4827],
    "Vehari": [30.0442, 72.3441],
  };

  // Smaller Punjab agricultural towns, tehsils & rural belts for quick field zoom
  const PUNJAB_SUBAREAS = [
    { name: "Shujabad (Multan)", lat: 29.8786, lon: 71.2944 },
    { name: "Jalalpur Pirwala (Multan)", lat: 29.5067, lon: 71.2219 },
    { name: "Makhdoom Rasheed (Multan)", lat: 30.0886, lon: 71.6820 },
    { name: "Kabirwala (Khanewal)", lat: 30.4067, lon: 71.8667 },
    { name: "Mian Channu (Khanewal)", lat: 30.4397, lon: 72.3544 },
    { name: "Jahanian (Khanewal)", lat: 30.0369, lon: 71.8153 },
    { name: "Dunyapur (Lodhran)", lat: 29.8000, lon: 71.7417 },
    { name: "Kahror Pacca (Lodhran)", lat: 29.6244, lon: 71.9167 },
    { name: "Burewala (Vehari)", lat: 30.1667, lon: 72.6500 },
    { name: "Mailsi (Vehari)", lat: 29.8003, lon: 72.1756 },
    { name: "Arifwala (Pakpattan)", lat: 30.2906, lon: 73.0653 },
    { name: "Chichawatni (Sahiwal)", lat: 30.5333, lon: 72.6950 },
    { name: "Depalpur (Okara)", lat: 30.6700, lon: 73.6533 },
    { name: "Renala Khurd (Okara)", lat: 30.8789, lon: 73.5986 },
    { name: "Pattoki (Kasur)", lat: 31.0214, lon: 73.8528 },
    { name: "Chunian (Kasur)", lat: 30.9667, lon: 73.9833 },
    { name: "Jaranwala (Faisalabad)", lat: 31.3342, lon: 73.4194 },
    { name: "Samundri (Faisalabad)", lat: 31.0639, lon: 72.9611 },
    { name: "Tandlianwala (Faisalabad)", lat: 31.0333, lon: 73.1333 },
    { name: "Chak Jhumra (Faisalabad)", lat: 31.5681, lon: 73.1831 },
    { name: "Gojra (Toba Tek Singh)", lat: 31.1489, lon: 72.6836 },
    { name: "Kamalia (Toba Tek Singh)", lat: 30.7258, lon: 72.6447 },
    { name: "Pir Mahal (Toba Tek Singh)", lat: 30.7667, lon: 72.4333 },
    { name: "Shahkot (Nankana Sahib)", lat: 31.5709, lon: 73.4853 },
    { name: "Sangla Hill (Nankana Sahib)", lat: 31.7167, lon: 73.3833 },
    { name: "Muridke (Sheikhupura)", lat: 31.8025, lon: 74.2550 },
    { name: "Ferozewala (Sheikhupura)", lat: 31.7667, lon: 74.2833 },
    { name: "Shorkot (Jhang)", lat: 30.8261, lon: 72.0781 },
    { name: "Ahmedpur Sial (Jhang)", lat: 30.6778, lon: 71.7436 },
    { name: "Lalian (Chiniot)", lat: 31.8256, lon: 72.8011 },
    { name: "Bhalwal (Sargodha)", lat: 32.2653, lon: 72.9028 },
    { name: "Sillanwali (Sargodha)", lat: 31.8261, lon: 72.5403 },
    { name: "Kot Momin (Sargodha)", lat: 32.1892, lon: 73.0258 },
    { name: "Pindi Bhattian (Hafizabad)", lat: 31.8981, lon: 73.2719 },
    { name: "Phalia (Mandi Bahauddin)", lat: 32.4314, lon: 73.5794 },
    { name: "Malakwal (Mandi Bahauddin)", lat: 32.5544, lon: 73.2128 },
    { name: "Kamoke (Gujranwala)", lat: 31.9744, lon: 74.2236 },
    { name: "Wazirabad (Gujranwala)", lat: 32.4433, lon: 74.1200 },
    { name: "Daska (Sialkot)", lat: 32.3242, lon: 74.3500 },
    { name: "Pasrur (Sialkot)", lat: 32.2681, lon: 74.6636 },
    { name: "Sambrial (Sialkot)", lat: 32.4783, lon: 74.3533 },
    { name: "Shakargarh (Narowal)", lat: 32.2636, lon: 75.1583 },
    { name: "Kharian (Gujrat)", lat: 32.8117, lon: 73.8650 },
    { name: "Ahmedpur East (Bahawalpur)", lat: 29.1436, lon: 71.2611 },
    { name: "Hasilpur (Bahawalpur)", lat: 29.6922, lon: 72.5483 },
    { name: "Yazman (Bahawalpur)", lat: 29.1211, lon: 71.7444 },
    { name: "Chishtian (Bahawalnagar)", lat: 29.7958, lon: 72.8578 },
    { name: "Haroonabad (Bahawalnagar)", lat: 29.6100, lon: 73.1361 },
    { name: "Khanpur (Rahim Yar Khan)", lat: 28.6453, lon: 70.6567 },
    { name: "Sadiqabad (Rahim Yar Khan)", lat: 28.3089, lon: 70.1261 },
    { name: "Liaquatpur (Rahim Yar Khan)", lat: 28.9325, lon: 70.9522 },
    { name: "Kot Addu (Muzaffargarh)", lat: 30.4694, lon: 70.9672 },
    { name: "Alipur (Muzaffargarh)", lat: 29.3833, lon: 70.9117 },
    { name: "Jatoi (Muzaffargarh)", lat: 29.5186, lon: 70.8442 },
    { name: "Karor Lal Esan (Layyah)", lat: 31.2244, lon: 70.9506 },
    { name: "Taunsa Sharif (Dera Ghazi Khan)", lat: 30.7033, lon: 70.6506 },
    { name: "Jampur (Rajanpur)", lat: 29.6422, lon: 70.5950 },
    { name: "Darya Khan (Bhakkar)", lat: 31.7897, lon: 71.1019 },
    { name: "Jauharabad (Khushab)", lat: 32.2903, lon: 72.2819 },
    { name: "Piplan (Mianwali)", lat: 32.2669, lon: 71.3636 },
  ];

  const I18N = {
    en: {
      brand_title: "Smart Farm Advisor",
      brand_sub: "Building Production-Ready Agricultural AI Systems",
      nav_home: "Home",
      nav_disease: "Disease",
      nav_yield: "Yield Map",
      nav_irrigation: "Irrigation",
      nav_fertilizer: "Fertilizer",
      lbl_district: "District",
      lbl_pilot: "Pilot Crop",
      val_pilot: "Wheat (Rabi)",
      lbl_api: "Backend API",
      home_title: "Punjab Wheat Intelligence",
      home_desc: "Satellite 10 m yield forecasting, wheat leaf diagnostics, FAO-56 irrigation scheduling, and soil-test nutrient planning — built beyond prototypes.",
      hero_cta_yield: "Explore Yield Map",
      hero_cta_dis: "Scan Wheat Leaf",
      card_1_t: "1. Leaf Disease Detection",
      card_1_d: "Upload a wheat leaf photo to see top-3 disease matches and care guidance.",
      card_2_t: "2. Wheat Yield Prediction",
      card_2_d: "Estimate wheat yield in tonnes/ha and maunds/acre using satellite NDVI, weather, and stress links.",
      card_3_t: "3. FAO-56 Irrigation Advisor",
      card_3_d: "Plan watering from wheat growth stage, soil type, and live or manual 7-day weather.",
      card_4_t: "4. Soil-Test Fertilizer Plan",
      card_4_d: "Convert N, P, K, and soil pH lab results into 50 kg DAP, Urea, and SOP bags.",
      open_btn: "Open Module",
      data_sources_h: "Data Sources",
      dis_title: "Leaf Disease Detection",
      dis_desc: "Upload a clear, well-lit close-up photo of a wheat leaf. The advisor shows the top 3 matches and treatment guidance.",
      lbl_upload_leaf: "Upload wheat leaf photo",
      btn_analyze_leaf: "Analyze Leaf",
      yield_title: "Satellite Wheat Yield Prediction",
      yield_instr: "Search any small town, chak, or village (or click My GPS) to zoom onto your fields, then click Freehand Draw (Move Cursor) and drag around the field boundary.",
      lbl_center_dist: "District",
      lbl_subarea: "Small Area / Tehsil / Town",
      lbl_search_place: "Search Village, Chak, or Location (Google Maps style)",
      btn_find: "Find",
      btn_gps: "My GPS",
      opt_settings: "Optional Settings (District, Imagery Window & Stress Links)",
      lbl_dist_confirm: "Confirm Calibration District",
      lbl_img_window: "Sentinel-2 Imagery Window",
      lbl_det_disease: "Detected Leaf Disease",
      lbl_water_stress: "Water Stress Level",
      btn_refresh_yield: "Refresh Satellite Yield Forecast",
      btn_predict_enter: "Predict Field Yield (Enter)",
      yield_empty: "No field drawn yet. Search your village/tehsil above or zoom in on Google Hybrid imagery, then click Freehand Draw (Move Cursor) and trace your field boundary.",
      irr_title: "FAO-56 Irrigation Advisor",
      irr_desc: "Calculate exact watering timing, depth in inches, and tubewell runtime hours using live Open-Meteo history + 7-day forecast (or offline manual entry).",
      lbl_sowing_date: "Sowing Date (auto-sets DAS)",
      lbl_das: "Days After Sowing (DAS)",
      lbl_soil_tex: "Soil Texture",
      lbl_days_since: "Days Since Last Irrigation",
      lbl_irr_area: "Field Area (Acres)",
      lbl_irr_method: "Irrigation Method",
      lbl_tubewell: "Tubewell Delivery Size",
      lbl_wx_mode: "Weather Data Source",
      btn_fetch_wx: "Preview 7-Day Weather Table",
      btn_run_irr: "Get Irrigation Plan",
      fert_title: "Soil-Test Fertilizer Recommender",
      fert_desc: "Enter your soil lab report OR pick a Punjab soil type to get exact DAP, Urea, and SOP bags per stage and cost estimate.",
      lbl_fert_preset: "Soil Profile (Lab or Preset)",
      lbl_fert_sowing: "Wheat Sowing Timing",
      fert_prices_sum: "Optional: Local Bag Prices (PKR per 50 kg bag)",
      lbl_om: "Organic Matter (%)",
      lbl_p: "Olsen Phosphorus (ppm)",
      lbl_k: "Exchangeable K (ppm)",
      lbl_ph: "Soil pH",
      lbl_system: "Farming System",
      lbl_prev: "Previous Crop",
      lbl_area: "Field Area",
      lbl_unit: "Area Unit",
      btn_run_fert: "Generate Fertilizer Plan",
    },
    ur: {
      brand_title: "اسمارٹ فارم ایڈوائزر",
      brand_sub: "پنجاب گندم زرعی مشاورتی نظام",
      nav_home: "ڈیش بورڈ (ہوم)",
      nav_disease: "پتوں کی بیماری کی تشخیص",
      nav_yield: "گندم کی پیداوار کا اندازہ",
      nav_irrigation: "آبپاشی کا مشورہ",
      nav_fertilizer: "کھاد کا منصوبہ",
      lbl_district: "ضلع",
      lbl_pilot: "فصل",
      val_pilot: "گندم (Wheat)",
      lbl_api: "API حالت",
      home_title: "پنجاب گندم زرعی انٹیلیجنس",
      home_desc: "یہ نظام پنجاب کے گندم کے کاشتکاروں کو پتوں کی بیماری، 10 میٹر سیٹلائٹ پیداوار، آبپاشی اور کھاد کی منصوبہ بندی میں عملی رہنمائی فراہم کرتا ہے۔",
      hero_cta_yield: "سیٹلائٹ نقشہ کھولیں",
      hero_cta_dis: "پتے کی بیماری چیک کریں",
      card_1_t: "1. پتوں کی بیماری کی تشخیص",
      card_1_d: "گندم کے پتے کی تصویر سے بیماری پہچانیں اور علاج کی رہنمائی دیکھیں۔",
      card_2_t: "2. گندم کی پیداوار کا اندازہ",
      card_2_d: "سیٹلائٹ (NDVI، بارش، درجہ حرارت) اور ضلعی ریکارڈ کے مطابق فی ایکڑ من پیداوار کا اندازہ لگائیں۔",
      card_3_t: "3. آبپاشی کا مشورہ (FAO-56)",
      card_3_d: "فصل کے مرحلے، زمین کی قسم اور 7 دن کے موسم کے مطابق پانی لگانے کا وقت جانیں۔",
      card_4_t: "4. کھاد کی سفارش",
      card_4_d: "مٹی کے ٹیسٹ کے مطابق ڈی اے پی، یوریا اور پوٹاش کے تھیلوں کا حساب لگائیں۔",
      open_btn: "ماڈیول کھولیں",
      data_sources_h: "ڈیٹا کے ذرائع",
      dis_title: "پتوں کی بیماری کی تشخیص",
      dis_desc: "گندم کے پتے کی واضح تصویر اپ لوڈ کریں۔ سسٹم تین ممکنہ نتائج اور رہنمائی دکھائے گا۔",
      lbl_upload_leaf: "گندم کے پتے کی تصویر منتخب کریں",
      btn_analyze_leaf: "تجزیہ کریں",
      yield_title: "گندم کی سیٹلائٹ پیداوار کا اندازہ",
      yield_instr: "اوپر کسی بھی چھوٹے شہر، چک یا گاؤں کو منتخب کریں، پھر نقشے پر آزاد لکیر (Freehand Draw) دبا کر اپنے کھیت کی حد بنائیں۔",
      lbl_center_dist: "ضلع",
      lbl_subarea: "چھوٹا علاقہ / تحصیل / قصبہ",
      lbl_search_place: "گاؤں، چک یا علاقہ تلاش کریں",
      btn_find: "تلاش",
      btn_gps: "میری لوکیشن",
      opt_settings: "اختیاری ترتیبات (ضلع، سیٹلائٹ وقت اور کھیت کے دباؤ کے لنکس)",
      lbl_dist_confirm: "ضلعی بنیاد کی تصدیق",
      lbl_img_window: "سیٹلائٹ تصویر کا وقت",
      lbl_det_disease: "پتوں کی بیماری کی کیفیت",
      lbl_water_stress: "پانی کے دباؤ کی کیفیت",
      btn_refresh_yield: "تازہ ترین سیٹلائٹ پیشگوئی حاصل کریں",
      btn_predict_enter: "پیداوار معلوم کریں (Enter)",
      yield_empty: "ابھی کوئی کھیت منتخب نہیں ہوا۔ اوپر گاؤں یا تحصیل تلاش کریں، پھر آزاد لکیر بٹن سے کھیت کی حد بنائیں۔",
      irr_title: "آبپاشی کی رہنمائی (FAO-56)",
      irr_desc: "لائیو موسمی ریکارڈ اور 7 دن کی پیشگوئی سے پانی کا درست وقت، انچ اور ٹیوب ویل چلانے کے گھنٹے معلوم کریں۔",
      lbl_sowing_date: "بوائی کی تاریخ",
      lbl_das: "بوائی کے بعد دن (DAS)",
      lbl_soil_tex: "زمین کی قسم",
      lbl_days_since: "آخری پانی کے بعد دن",
      lbl_irr_area: "رقبہ (ایکڑ)",
      lbl_irr_method: "آبپاشی کا طریقہ",
      lbl_tubewell: "ٹیوب ویل کا سائز",
      lbl_wx_mode: "موسمی ڈیٹا کا ذریعہ",
      btn_fetch_wx: "7 دن کا موسم دیکھیں",
      btn_run_irr: "آبپاشی کا منصوبہ بنائیں",
      fert_title: "زمین کے ٹیسٹ کے مطابق کھاد کا منصوبہ",
      fert_desc: "مٹی کی لیب رپورٹ درج کریں یا پنجاب کی زمین کی قسم منتخب کریں تاکہ ہر مرحلے کے تھیلے اور خرچ کا تخمینہ ملے۔",
      lbl_fert_preset: "زمین کی قسم (لیب رپورٹ یا اندازہ)",
      lbl_fert_sowing: "گندم کی کاشت کا وقت",
      fert_prices_sum: "اختیاری: مقامی کھاد کی قیمت (روپے فی 50 کلو تھیلا)",
      lbl_om: "نامیاتی مادہ (%)",
      lbl_p: "فاسفورس — اولسن P (ppm)",
      lbl_k: "پوٹاشیم K (ppm)",
      lbl_ph: "زمین کی پی ایچ (pH)",
      lbl_system: "نظامِ آبپاشی",
      lbl_prev: "پچھلی فصل",
      lbl_area: "رقبہ",
      lbl_unit: "اکائی",
      btn_run_fert: "کھاد کا منصوبہ بنائیں",
    },
  };

  const state = {
    lang: "en",
    detectedDisease: null,
    diseaseConfidence: null,
    waterStress: "none",
    humidityWarning: null,
    activeRing: null,
    fieldCentroid: null,
    fieldAreaAcres: null,
    forecastDays: buildDefaultForecast(),
    map: null,
    drawnItems: null,
    freehandBtn: null,
    districts: [],
    charts: {},
  };

  function buildDefaultForecast() {
    const out = [];
    const now = new Date();
    for (let i = 0; i < 7; i++) {
      const d = new Date(now.getTime() + i * 86400000);
      out.push({
        date: d.toISOString().slice(0, 10),
        t_min_c: 10 + (i % 3),
        t_max_c: 23 + (i % 4),
        rainfall_mm: 0,
        humidity_pct: 62,
      });
    }
    return out;
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function destroyChart(id) {
    if (state.charts[id]) {
      state.charts[id].destroy();
      delete state.charts[id];
    }
  }

  function applyLanguage() {
    const dict = I18N[state.lang];
    document.body.classList.toggle("rtl", state.lang === "ur");
    document.getElementById("lang-en").classList.toggle("active", state.lang === "en");
    document.getElementById("lang-ur").classList.toggle("active", state.lang === "ur");
    document.getElementById("brand-title").textContent = dict.brand_title;
    document.getElementById("brand-sub").textContent = dict.brand_sub;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    if (state.freehandBtn) {
      state.freehandBtn.textContent = state.lang === "ur" ? "آزاد لکیر (ماؤس گھمائیں)" : "Freehand Draw (Move Cursor)";
    }
  }

  function updateContextBanner() {
    const banner = document.getElementById("home-context-banner");
    const isUr = state.lang === "ur";
    const lines = [];
    if (state.detectedDisease) {
      lines.push(`• ${isUr ? "تشخیص شدہ بیماری" : "Active leaf check"}: <strong>${escapeHtml(state.detectedDisease)}</strong>`);
    }
    if (state.waterStress && state.waterStress !== "none") {
      lines.push(`• ${isUr ? "پانی کا دباؤ" : "Water stress"}: <strong>${escapeHtml(state.waterStress)}</strong>`);
    }
    if (state.humidityWarning) {
      lines.push(`• ${escapeHtml(state.humidityWarning)}`);
    }
    if (lines.length) {
      banner.innerHTML = `<strong>${isUr ? "مربوط کھیت کی صورتحال" : "Linked Farm Context (Active Across Modules)"}</strong><br/>${lines.join("<br/>")}`;
      banner.classList.remove("hidden");
    } else {
      banner.classList.add("hidden");
    }
  }

  function switchTab(tabId) {
    document.querySelectorAll(".sfa-nav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === tabId);
    });
    document.querySelectorAll(".sfa-panel").forEach((p) => {
      p.classList.toggle("active", p.id === `panel-${tabId}`);
    });
    document.getElementById("sfa-sidebar").classList.remove("open");
    if (tabId === "yield") {
      initMapOnce();
      setTimeout(() => state.map && state.map.invalidateSize(), 120);
    }
  }

  async function apiFetch(url, options = {}) {
    const resp = await fetch(url, options);
    const text = await resp.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      throw new Error(`Unexpected response (${resp.status}): ${text.slice(0, 180)}`);
    }
    if (!resp.ok) {
      throw new Error(data.detail || `Request failed (${resp.status})`);
    }
    return data;
  }

  async function loadSystemInfo() {
    const badge = document.getElementById("backend-status");
    const isUr = state.lang === "ur";
    try {
      const [status, districts] = await Promise.all([
        apiFetch(`/api/v1/system/status?lang=${state.lang}`),
        apiFetch(`/api/v1/system/districts?lang=${state.lang}`),
      ]);
      badge.className = "sfa-status-ok";
      badge.textContent = isUr ? "فعال (FastAPI) ✓" : "Connected (FastAPI) ✓";

      const mods = status.modules || {};
      const dis = mods.disease_detection || {};
      const yld = mods.yield_prediction || {};

      const accTxt = dis.test_accuracy != null
        ? `${(dis.test_accuracy * 100).toFixed(1)}% test acc (${dis.num_classes || 0} classes)`
        : "Ready";
      document.getElementById("card-1-status").textContent =
        `${isUr ? "حالت" : "Status"}: ${!dis.is_synthetic ? (isUr ? "حقیقی ڈیٹا ماڈل" : "Real dataset model") : "Demo"} — ${accTxt}`;

      const ym = yld.metrics || {};
      const yldTxt = ym.r2 != null
        ? `${yld.best_model || "satellite"} — R² ${Number(ym.r2).toFixed(3)}, RMSE ${Number(ym.rmse_t_ha).toFixed(3)} t/ha`
        : "Ready";
      document.getElementById("card-2-status").textContent =
        `${isUr ? "حالت" : "Status"}: ${yld.satellite_enabled ? (isUr ? "حقیقی ضلعی اور سیٹلائٹ ڈیٹا" : "Real satellite + district model") : "District model"} — ${yldTxt}`;

      const srcUl = document.getElementById("home-data-sources");
      const srcs = status.data_sources || [];
      srcUl.innerHTML = srcs.length
        ? srcs.map((s) => `<li><strong>${escapeHtml(s.module)}</strong> (<code>${s.is_real ? "Real data" : "Fallback"}</code>): ${escapeHtml(s.source)}</li>`).join("")
        : "<li>Verified backend models active.</li>";

      state.districts = Array.isArray(districts) ? districts : [];
      ["sidebar-district", "irr-district"].forEach((id) => {
        const sel = document.getElementById(id);
        const prev = sel.value || "multan";
        sel.innerHTML = "";
        state.districts.forEach((d) => {
          const opt = document.createElement("option");
          opt.value = d.id;
          opt.textContent = d.name || d.name_en || d.id;
          if (d.id === prev) opt.selected = true;
          sel.appendChild(opt);
        });
      });
    } catch (err) {
      badge.className = "sfa-status-err";
      badge.textContent = `Offline (${err.message})`;
    }
  }

  function populateMapLocations() {
    const names = Object.keys(PUNJAB_36_COORDS).sort();
    ["map-district", "yield-dist-override"].forEach((id) => {
      const sel = document.getElementById(id);
      sel.innerHTML = "";
      if (id === "yield-dist-override") {
        const autoOpt = document.createElement("option");
        autoOpt.value = "";
        autoOpt.textContent = "Auto-detect nearest district";
        sel.appendChild(autoOpt);
      }
      names.forEach((n) => {
        const opt = document.createElement("option");
        opt.value = n;
        opt.textContent = n;
        if (id === "map-district" && n === "Multan") opt.selected = true;
        sel.appendChild(opt);
      });
    });

    const subSel = document.getElementById("map-subarea");
    subSel.innerHTML = `<option value="">-- Select small town / tehsil --</option>`;
    PUNJAB_SUBAREAS.slice()
      .sort((a, b) => a.name.localeCompare(b.name))
      .forEach((item, idx) => {
        const opt = document.createElement("option");
        opt.value = `${item.lat},${item.lon}`;
        opt.textContent = item.name;
        subSel.appendChild(opt);
      });
  }

  function initMapOnce() {
    if (state.map) return;
    const initDist = document.getElementById("map-district").value || "Multan";
    const [lat, lon] = PUNJAB_36_COORDS[initDist] || PUNJAB_36_COORDS["Multan"];
    const map = L.map("field-map", { center: [lat, lon], zoom: 13, maxZoom: 20 });
    state.map = map;

    // Google Hybrid gives crisp rural roads, chak names, and farm parcels up to zoom 20
    const googleHybrid = L.tileLayer("https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", {
      attribution: "Google Hybrid Imagery",
      maxZoom: 20,
    }).addTo(map);

    const esriSat = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri World Imagery", maxZoom: 19 }
    );

    const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "OpenStreetMap",
      maxZoom: 19,
    });

    const places = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri Places", maxZoom: 19 }
    );

    const roads = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri Transportation", maxZoom: 19 }
    );

    L.control.layers(
      {
        "Google Hybrid (Satellite + Villages)": googleHybrid,
        "Esri Satellite Imagery": esriSat,
        "Street Map (OSM)": osm,
      },
      {
        "Esri Area Names Overlay": places,
        "Esri Roads Overlay": roads,
      }
    ).addTo(map);

    const drawnItems = new L.FeatureGroup().addTo(map);
    state.drawnItems = drawnItems;

    const drawControl = new L.Control.Draw({
      edit: { featureGroup: drawnItems, edit: true, remove: true },
      draw: {
        polyline: false,
        circle: false,
        circlemarker: false,
        marker: false,
        polygon: { allowIntersection: false, shapeOptions: { color: "#111827" } },
        rectangle: { shapeOptions: { color: "#111827" } },
      },
    });
    map.addControl(drawControl);

    addFreehandControl(map, drawnItems);

    map.on(L.Draw.Event.CREATED, (e) => {
      drawnItems.clearLayers();
      drawnItems.addLayer(e.layer);
      const latlngs = e.layer.getLatLngs()[0] || [];
      if (latlngs.length < 3) return;
      onPolygonSelected(latlngs.map((pt) => [pt.lng, pt.lat]));
    });

    map.on(L.Draw.Event.EDITED, (e) => {
      let updatedRing = null;
      e.layers.eachLayer((layer) => {
        const latlngs = layer.getLatLngs()[0] || [];
        if (latlngs.length >= 3) {
          updatedRing = latlngs.map((pt) => [pt.lng, pt.lat]);
        }
      });
      if (updatedRing) onPolygonSelected(updatedRing);
    });

    map.on(L.Draw.Event.DELETED, () => {
      if (drawnItems.getLayers().length === 0) {
        state.activeRing = null;
        document.getElementById("yield-ready-bar").classList.add("hidden");
        document.getElementById("yield-results").classList.add("hidden");
        document.getElementById("yield-empty").classList.remove("hidden");
      }
    });
  }

  function addFreehandControl(map, drawnItems) {
    let active = false;
    let drawing = false;
    let latlngs = [];
    let lastPx = null;
    let preview = null;

    const Ctrl = L.Control.extend({
      options: { position: "topleft" },
      onAdd() {
        const div = L.DomUtil.create("div", "leaflet-bar leaflet-control");
        const a = L.DomUtil.create("a", "freehand-btn", div);
        a.href = "#";
        a.textContent = state.lang === "ur" ? "آزاد لکیر (ماؤس گھمائیں)" : "Freehand Draw (Move Cursor)";
        state.freehandBtn = a;
        L.DomEvent.disableClickPropagation(div);
        L.DomEvent.on(a, "click", (ev) => {
          L.DomEvent.preventDefault(ev);
          setMode(!active);
        });
        return div;
      },
    });
    map.addControl(new Ctrl());

    function setMode(on) {
      active = on;
      drawing = false;
      latlngs = [];
      lastPx = null;
      if (preview) {
        map.removeLayer(preview);
        preview = null;
      }
      state.freehandBtn.classList.toggle("active", on);
      if (on) {
        map.dragging.disable();
        map.doubleClickZoom.disable();
        map.getContainer().style.cursor = "crosshair";
      } else {
        map.dragging.enable();
        map.doubleClickZoom.enable();
        map.getContainer().style.cursor = "";
      }
    }

    function ptOf(ev) {
      return (ev.touches && ev.touches[0]) || (ev.changedTouches && ev.changedTouches[0]) || ev;
    }

    function start(ev) {
      if (!active) return;
      if (ev.target && ev.target.closest && ev.target.closest(".leaflet-control-container")) return;
      if (ev.button !== undefined && ev.button !== 0) return;
      if (ev.cancelable) ev.preventDefault();
      drawing = true;
      const p = ptOf(ev);
      const rect = map.getContainer().getBoundingClientRect();
      lastPx = L.point(p.clientX - rect.left, p.clientY - rect.top);
      latlngs = [map.containerPointToLatLng(lastPx)];
      preview = L.polyline(latlngs, { color: "#111827", weight: 3, dashArray: "6,4" }).addTo(map);
    }

    function move(ev) {
      if (!active || !drawing) return;
      if (ev.cancelable) ev.preventDefault();
      const p = ptOf(ev);
      const rect = map.getContainer().getBoundingClientRect();
      const px = L.point(p.clientX - rect.left, p.clientY - rect.top);
      if (lastPx && px.distanceTo(lastPx) < 6) return;
      lastPx = px;
      latlngs.push(map.containerPointToLatLng(px));
      if (preview) preview.setLatLngs(latlngs);
    }

    function end(ev) {
      if (!active || !drawing) return;
      if (ev.cancelable) ev.preventDefault();
      const pts = latlngs.slice();
      setMode(false);
      if (pts.length < 3) return;
      const poly = L.polygon(pts, { color: "#111827", weight: 3, fillColor: "#FFFFFF", fillOpacity: 0.2 });
      drawnItems.clearLayers();
      drawnItems.addLayer(poly);
      onPolygonSelected(pts.map((ll) => [ll.lng, ll.lat]));
    }

    const el = map.getContainer();
    el.addEventListener("mousedown", start);
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", end);
    el.addEventListener("touchstart", start, { passive: false });
    el.addEventListener("touchmove", move, { passive: false });
    window.addEventListener("touchend", end, { passive: false });
  }

  function classifyWheatParcelCrop(res, snap) {
    const isUr = state.lang === "ur";
    const ndvi = snap.plot_ndvi_mean;
    const vegFrac = snap.plot_vegetated_fraction ?? 0;
    const reliable = Boolean(res.field_ndvi_reliable);

    if (!reliable || ndvi == null || ndvi < 0.20 || vegFrac < 0.25) {
      return {
        cropTitle: isUr ? "کم ہریالی / خالی زمین" : "Low / Non-Crop Cover",
        cropSub: isUr
          ? "گندم کی فعال فصل کی تصدیق نہیں ہوئی (خالی زمین یا عمارت)"
          : "NDVI too low for active wheat (likely bare soil, fallow, or urban)",
        summaryText: isUr
          ? `منتخب رقبے پر ہریالی بہت کم ہے (NDVI ${ndvi != null ? Number(ndvi).toFixed(2) : "N/A"}) — ممکن ہے یہ خالی زمین ہو؛ ضلعی گندم کا اوسط: ${Number(res.field_yield_maunds_acre).toFixed(1)} من/ایکڑ۔`
          : `Low vegetation cover detected (NDVI ${ndvi != null ? Number(ndvi).toFixed(2) : "N/A"}) — cannot confirm active wheat; showing district baseline wheat estimate: ${Number(res.field_yield_maunds_acre).toFixed(1)} md/ac.`,
      };
    }

    const density = ndvi >= 0.45
      ? (isUr ? "گھنی فعال ربیع گندم کی فصل" : "Dense active Rabi wheat canopy")
      : (isUr ? "ابتدائی / درمیانی گندم کی فصل" : "Moderate / early Rabi wheat canopy");

    return {
      cropTitle: isUr ? "گندم (Wheat)" : "Wheat (گندم)",
      cropSub: `${density} · NDVI ${Number(ndvi).toFixed(2)}`,
      summaryText: isUr
        ? `فصل: گندم (پائلٹ ماڈل دائرہ) — متوقع پیداوار: ${Number(res.field_yield_maunds_acre).toFixed(1)} من/ایکڑ (${Number(res.field_yield_t_ha).toFixed(2)} ٹن/ہیکٹر)۔`
        : `Parcel Crop Scope: Wheat (Rabi Pilot Crop, ${density}) — Expected Yield: ${Number(res.field_yield_maunds_acre).toFixed(1)} md/ac (${Number(res.field_yield_t_ha).toFixed(2)} t/ha).`,
    };
  }

  function onPolygonSelected(ring) {
    state.activeRing = ring;
    const isUr = state.lang === "ur";
    document.getElementById("yield-empty").classList.add("hidden");
    document.getElementById("yield-error").classList.add("hidden");
    document.getElementById("yield-results").classList.add("hidden");
    const readyText = document.getElementById("yield-ready-text");
    readyText.innerHTML = isUr
      ? "کھیت منتخب ہو گیا ہے۔ نتیجہ دیکھنے کے لیے <strong>Enter</strong> دبائیں یا بٹن پر کلک کریں۔"
      : "Field selected. Press <strong>Enter</strong> or click to get crop &amp; yield result.";
    const bar = document.getElementById("yield-ready-bar");
    bar.classList.remove("hidden");
    const btn = document.getElementById("btn-predict-selected");
    if (btn) btn.focus({ preventScroll: true });
  }

  async function runFieldPrediction() {
    if (!state.activeRing) return;
    const readyBar = document.getElementById("yield-ready-bar");
    const emptyBox = document.getElementById("yield-empty");
    const loading = document.getElementById("yield-loading");
    const errBox = document.getElementById("yield-error");
    const resBox = document.getElementById("yield-results");
    readyBar.classList.add("hidden");
    emptyBox.classList.add("hidden");
    loading.classList.remove("hidden");
    errBox.classList.add("hidden");

    const overrideDist = document.getElementById("yield-dist-override").value || null;
    const disVal = document.getElementById("yield-disease").value || state.detectedDisease || null;
    const stressVal = document.getElementById("yield-stress").value || state.waterStress || "none";
    const windowMode = document.getElementById("yield-window").value;

    try {
      const res = await apiFetch("/api/v1/yield/predict-field", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          polygon_lon_lat: state.activeRing,
          district_override: overrideDist,
          window_mode: windowMode,
          crop: "wheat",
          detected_disease: disVal,
          disease_confidence: state.diseaseConfidence,
          water_stress_level: stressVal,
          lang: state.lang,
        }),
      });
      renderYieldResults(res);
      resBox.classList.remove("hidden");
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      loading.classList.add("hidden");
    }
  }

  function renderYieldResults(res) {
    const resBox = document.getElementById("yield-results");
    const isUr = state.lang === "ur";
    const geom = res.field_geometry || {};
    const areaAc = Number(geom.area_acres ?? res.field_area_acres ?? 0);
    const areaHa = Number(geom.area_ha ?? res.field_area_ha ?? 0);
    const distName = res.district_used || res.district || "Punjab";
    if (areaAc > 0) {
      state.fieldAreaAcres = Number(areaAc.toFixed(2));
      const irrArea = document.getElementById("irr-area");
      const fertArea = document.getElementById("fert-area");
      if (irrArea) irrArea.value = state.fieldAreaAcres;
      if (fertArea) fertArea.value = state.fieldAreaAcres;
    }
    if (geom.centroid_lat != null && geom.centroid_lon != null) {
      state.fieldCentroid = { lat: Number(geom.centroid_lat), lon: Number(geom.centroid_lon) };
    }
    const snap = res.sentinel2_snapshot || {};
    const cropInfo = classifyWheatParcelCrop(res, snap);

    const imgHtml = snap.ndvi_preview_png_b64
      ? `<img class="preview-img" src="data:image/png;base64,${snap.ndvi_preview_png_b64}" alt="Sentinel-2 NDVI Heatmap" />
         <div class="sfa-metric-sub" style="color:var(--sfa-muted);font-weight:400;">${escapeHtml(snap.scene_id)} | Date: ${escapeHtml(snap.scene_date)} | Cloud: ${snap.scene_cloud_cover_pct}%</div>`
      : "";

    const warns = (res.field_warnings || []).concat(
      res.district_boundary_warning ? [res.district_boundary_warning] : []
    );
    const stressMsgs = (res.stress_adjustments || []).map((a) => a.message);

    resBox.innerHTML = `
      <div class="sfa-info-box"><strong>${escapeHtml(cropInfo.summaryText)}</strong></div>
      <div class="sfa-info-box">${escapeHtml(res.calibration_note)}</div>
      ${warns.map((w) => `<div class="sfa-warning-box">${escapeHtml(w)}</div>`).join("")}

      <div class="sfa-grid-4" style="margin:0.85rem 0;">
        <div class="sfa-metric">
          <div class="sfa-metric-label">${isUr ? "شناخت شدہ فصل" : "Parcel Crop Scope"}</div>
          <div class="sfa-metric-val">${escapeHtml(cropInfo.cropTitle)}</div>
          <div class="sfa-metric-sub">${escapeHtml(cropInfo.cropSub)}</div>
        </div>
        <div class="sfa-metric">
          <div class="sfa-metric-label">${isUr ? "منتخب رقبہ اور ضلع" : "Field Area & District"}</div>
          <div class="sfa-metric-val">${areaAc.toFixed(2)} ac</div>
          <div class="sfa-metric-sub">${escapeHtml(distName)} (${areaHa.toFixed(2)} ha)</div>
        </div>
        <div class="sfa-metric">
          <div class="sfa-metric-label">${isUr ? "متوقع پیداوار (من/ایکڑ)" : "Field Yield (maunds/acre)"}</div>
          <div class="sfa-metric-val">${Number(res.field_yield_maunds_acre).toFixed(1)} md/ac</div>
          <div class="sfa-metric-sub">${Number(res.vigor_adjustment_applied_pct) >= 0 ? "+" : ""}${Number(res.vigor_adjustment_applied_pct).toFixed(1)}% NDVI adj</div>
        </div>
        <div class="sfa-metric">
          <div class="sfa-metric-label">${isUr ? "کل متوقع پیداوار" : "Total Expected Harvest"}</div>
          <div class="sfa-metric-val">${Number(res.total_expected_maunds).toFixed(0)} md</div>
          <div class="sfa-metric-sub">${Number(res.total_expected_tonnes).toFixed(2)} t (${Number(res.field_yield_t_ha).toFixed(2)} t/ha)</div>
        </div>
      </div>

      <div class="sfa-grid-2" style="margin-top:0.75rem;">
        <div>${imgHtml}</div>
        <div>
          <div class="sfa-grid-2" style="margin-bottom:0.65rem;">
            <div class="sfa-metric">
              <div class="sfa-metric-label">${isUr ? "منتخب کھیت NDVI" : "Plot Mean NDVI"}</div>
              <div class="sfa-metric-val">${snap.plot_ndvi_mean != null ? Number(snap.plot_ndvi_mean).toFixed(3) : "N/A"}</div>
            </div>
            <div class="sfa-metric">
              <div class="sfa-metric-label">${isUr ? "قریبی کھیت NDVI" : "Surrounding Cropland NDVI"}</div>
              <div class="sfa-metric-val">${snap.surrounding_cropland_ndvi_mean != null ? Number(snap.surrounding_cropland_ndvi_mean).toFixed(3) : "N/A"}</div>
            </div>
          </div>
          <div class="chart-box">
            <canvas id="chart-yield" height="170"></canvas>
          </div>
          <div class="sfa-metric-sub" style="color:var(--sfa-muted);margin-top:0.4rem;">
            ${isUr ? "ممکنہ حد" : "Uncertainty range"}: ${Number(res.field_range_t_ha[0]).toFixed(2)}–${Number(res.field_range_t_ha[1]).toFixed(2)} t/ha
            (${Number(res.field_range_maunds_acre[0]).toFixed(1)}–${Number(res.field_range_maunds_acre[1]).toFixed(1)} md/ac)
          </div>
          ${stressMsgs.map((m) => `<div class="sfa-warning-box">${escapeHtml(m)}</div>`).join("")}
        </div>
      </div>
    `;

    destroyChart("yield");
    const ctx = document.getElementById("chart-yield");
    if (ctx && window.Chart) {
      state.charts["yield"] = new Chart(ctx, {
        type: "bar",
        data: {
          labels: [
            isUr ? "ضلعی بنیادی اندازہ" : "District Baseline (t/ha)",
            isUr ? "منتخب زمین کا اندازہ" : "Calibrated Field (t/ha)",
          ],
          datasets: [{
            data: [Number(res.district_baseline_t_ha), Number(res.field_yield_t_ha)],
            backgroundColor: ["#9CA3AF", "#111827"],
            borderRadius: 2,
          }],
        },
        options: {
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true } },
        },
      });
    }
  }

  async function searchPlace() {
    const q = document.getElementById("map-search").value.trim();
    const listBox = document.getElementById("map-search-results");
    const status = document.getElementById("map-place-status");
    listBox.classList.add("hidden");
    listBox.innerHTML = "";
    if (!q) return;

    status.className = "sfa-info-box";
    status.textContent = state.lang === "ur" ? "تلاش جاری ہے..." : "Searching Punjab places...";
    status.classList.remove("hidden");

    try {
      const resp = await fetch(
        `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q + ", Punjab, Pakistan")}&countrycodes=pk&format=json&limit=6`
      );
      let hits = await resp.json();
      if (!hits || !hits.length) {
        const resp2 = await fetch(
          `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q + ", Pakistan")}&countrycodes=pk&format=json&limit=6`
        );
        hits = await resp2.json();
      }
      if (!hits || !hits.length) {
        status.className = "sfa-warning-box";
        status.textContent = "Location not found. Try a nearby village, chak number, or tehsil name.";
        return;
      }

      const first = hits[0];
      state.map.setView([parseFloat(first.lat), parseFloat(first.lon)], 16);
      status.textContent = `Centered on: ${first.display_name}`;

      if (hits.length > 1) {
        listBox.innerHTML = hits
          .map(
            (h) =>
              `<button class="sfa-search-item" type="button" data-lat="${h.lat}" data-lon="${h.lon}" data-name="${escapeHtml(h.display_name)}">${escapeHtml(h.display_name)}</button>`
          )
          .join("");
        listBox.querySelectorAll(".sfa-search-item").forEach((btn) => {
          btn.addEventListener("click", () => {
            const lat = parseFloat(btn.dataset.lat);
            const lon = parseFloat(btn.dataset.lon);
            state.map.setView([lat, lon], 16);
            status.textContent = `Centered on: ${btn.dataset.name}`;
            listBox.classList.add("hidden");
          });
        });
        listBox.classList.remove("hidden");
      }
    } catch (err) {
      status.className = "sfa-warning-box";
      status.textContent = `Search error: ${err.message}`;
    }
  }

  function locateUserGps() {
    const status = document.getElementById("map-place-status");
    if (!navigator.geolocation) {
      status.className = "sfa-warning-box";
      status.textContent = "GPS geolocation is not supported in this browser.";
      status.classList.remove("hidden");
      return;
    }
    status.className = "sfa-info-box";
    status.textContent = "Detecting your GPS location...";
    status.classList.remove("hidden");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        state.map.setView([latitude, longitude], 17);
        status.textContent = `Centered on your GPS (${latitude.toFixed(5)}, ${longitude.toFixed(5)}).`;
      },
      (err) => {
        status.className = "sfa-warning-box";
        status.textContent = `Could not get GPS (${err.message}). Use Search or Small Area dropdown instead.`;
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  async function analyzeDisease() {
    const fileInput = document.getElementById("disease-file");
    const errBox = document.getElementById("disease-error");
    const loading = document.getElementById("disease-loading");
    const resWrap = document.getElementById("disease-results");
    const out = document.getElementById("disease-output");
    errBox.classList.add("hidden");
    if (!fileInput.files || !fileInput.files[0]) {
      errBox.textContent = "Please choose a wheat leaf photo first.";
      errBox.classList.remove("hidden");
      return;
    }
    const file = fileInput.files[0];
    document.getElementById("disease-preview").src = URL.createObjectURL(file);
    loading.classList.remove("hidden");

    const form = new FormData();
    form.append("file", file);
    try {
      const res = await apiFetch(`/api/v1/disease/predict?lang=${state.lang}`, {
        method: "POST",
        body: form,
      });
      if (!res.is_uncertain) {
        state.detectedDisease = res.predicted_class;
        state.diseaseConfidence = res.confidence;
      } else {
        state.detectedDisease = null;
        state.diseaseConfidence = null;
      }
      updateContextBanner();
      document.getElementById("fert-disease-lbl").textContent =
        `Include active detected disease feedback (${state.detectedDisease || "None"})`;

      const tr = res.treatment || {};
      const prevList = (tr.cultural_and_preventive || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("");

      out.innerHTML = res.is_uncertain
        ? `<div class="sfa-warning-box"><strong>Low Confidence — Consult an Expert</strong><br/>${escapeHtml(res.fallback_message)}</div>
           <div class="chart-box"><canvas id="chart-disease" height="160"></canvas></div>`
        : `<div class="sfa-card" style="margin-bottom:0.65rem;">
             <div class="sfa-card-title">${escapeHtml(tr.display_name)} (${(res.confidence * 100).toFixed(1)}%)</div>
             <div class="sfa-metric-sub" style="color:var(--sfa-muted);font-weight:400;">Agent: ${escapeHtml(tr.pathogen || "-")}</div>
           </div>
           ${res.healthy_caution_note ? `<div class="sfa-info-box">${escapeHtml(res.healthy_caution_note)}</div>` : ""}
           <div class="chart-box"><canvas id="chart-disease" height="160"></canvas></div>
           <p style="margin-top:0.75rem;"><strong>Symptoms:</strong> ${escapeHtml(tr.symptoms || "")}</p>
           <p><strong>Management Guidance:</strong> ${escapeHtml(tr.treatment_guidance || "")}</p>
           ${prevList ? `<ul>${prevList}</ul>` : ""}`;

      resWrap.classList.remove("hidden");

      const top3 = res.top_predictions || [];
      destroyChart("disease");
      const ctx = document.getElementById("chart-disease");
      if (ctx && top3.length && window.Chart) {
        state.charts["disease"] = new Chart(ctx, {
          type: "bar",
          data: {
            labels: top3.map((i) => i.display_name),
            datasets: [{
              data: top3.map((i) => Number((i.confidence * 100).toFixed(1))),
              backgroundColor: ["#111827", "#4B5563", "#9CA3AF"],
              borderRadius: 2,
            }],
          },
          options: {
            indexAxis: "y",
            plugins: { legend: { display: false } },
            scales: { x: { min: 0, max: 100 } },
          },
        });
      }
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      loading.classList.add("hidden");
    }
  }

  function renderForecastTable() {
    const wrap = document.getElementById("irr-forecast-wrap");
    const rows = state.forecastDays
      .map(
        (d, idx) => `
        <tr>
          <td>${escapeHtml(d.date)}</td>
          <td><input type="number" step="0.5" value="${d.t_min_c}" data-f="${idx}" data-k="t_min_c" /></td>
          <td><input type="number" step="0.5" value="${d.t_max_c}" data-f="${idx}" data-k="t_max_c" /></td>
          <td><input type="number" step="0.5" min="0" value="${d.rainfall_mm}" data-f="${idx}" data-k="rainfall_mm" /></td>
          <td><input type="number" step="1" min="5" max="100" value="${d.humidity_pct}" data-f="${idx}" data-k="humidity_pct" /></td>
        </tr>`
      )
      .join("");
    wrap.innerHTML = `<table><thead><tr><th>Date</th><th>Tmin (°C)</th><th>Tmax (°C)</th><th>Rain (mm)</th><th>Humidity (%)</th></tr></thead><tbody>${rows}</tbody></table>`;
    wrap.querySelectorAll("input").forEach((inp) => {
      inp.addEventListener("change", () => {
        state.forecastDays[Number(inp.dataset.f)][inp.dataset.k] = Number(inp.value);
      });
    });
  }

  function formatHoursHm(hoursVal, isUr) {
    const minsTotal = Math.max(0, Math.round(Number(hoursVal || 0) * 60));
    const hrs = Math.floor(minsTotal / 60);
    const mins = minsTotal % 60;
    if (isUr) return hrs > 0 ? `${hrs} گھنٹے ${mins} منٹ` : `${mins} منٹ`;
    return hrs > 0 ? `${hrs} hr ${mins} min` : `${mins} min`;
  }

  function syncSowingDateFromDas() {
    const dasEl = document.getElementById("irr-das");
    const dateEl = document.getElementById("irr-sowing-date");
    if (!dasEl || !dateEl) return;
    const das = Math.max(0, Math.min(160, Number(dasEl.value || 45)));
    const d = new Date(Date.now() - das * 86400000);
    dateEl.value = d.toISOString().slice(0, 10);
  }

  function syncDasFromSowingDate() {
    const dasEl = document.getElementById("irr-das");
    const dateEl = document.getElementById("irr-sowing-date");
    if (!dasEl || !dateEl || !dateEl.value) return;
    const diffDays = Math.round((Date.now() - new Date(dateEl.value).getTime()) / 86400000);
    dasEl.value = Math.max(0, Math.min(160, diffDays));
  }

  async function fetchLiveWeather() {
    const errBox = document.getElementById("irr-error");
    const wrap = document.getElementById("irr-forecast-wrap");
    errBox.classList.add("hidden");
    const distId = document.getElementById("irr-district").value || "multan";
    const coords = state.fieldCentroid
      ? `&latitude=${state.fieldCentroid.lat}&longitude=${state.fieldCentroid.lon}`
      : "";
    try {
      const data = await apiFetch(
        `/api/v1/irrigation/forecast?district_id=${encodeURIComponent(distId)}&days=7${coords}`
      );
      if (Array.isArray(data.days) && data.days.length) {
        state.forecastDays = data.days;
        renderForecastTable();
        wrap.classList.remove("hidden");
      }
    } catch (err) {
      errBox.textContent = `Live weather unavailable: ${err.message}`;
      errBox.classList.remove("hidden");
    }
  }

  async function runIrrigation() {
    const errBox = document.getElementById("irr-error");
    const loading = document.getElementById("irr-loading");
    const resBox = document.getElementById("irr-results");
    const isUr = state.lang === "ur";
    errBox.classList.add("hidden");
    loading.classList.remove("hidden");

    const mode = document.getElementById("irr-wx-mode").value;
    const isLive = mode === "live";
    const payload = {
      district_id: document.getElementById("irr-district").value || "multan",
      days_after_sowing: Number(document.getElementById("irr-das").value),
      soil_texture: document.getElementById("irr-soil").value,
      days_since_last_irrigation: Number(document.getElementById("irr-days-since").value),
      use_live_weather: isLive,
      forecast_days: isLive ? null : state.forecastDays,
      field_area_acres: Number(document.getElementById("irr-area").value || 1),
      tubewell_lps: Number(document.getElementById("irr-tubewell").value || 28.3),
      irrigation_method: document.getElementById("irr-method").value || "flood",
      latitude: state.fieldCentroid ? state.fieldCentroid.lat : null,
      longitude: state.fieldCentroid ? state.fieldCentroid.lon : null,
      crop: "wheat",
      detected_disease: state.detectedDisease,
      lang: state.lang,
    };

    try {
      let res;
      try {
        res = await apiFetch("/api/v1/irrigation/advise", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
      } catch (liveErr) {
        if (isLive) {
          payload.use_live_weather = false;
          payload.forecast_days = state.forecastDays;
          res = await apiFetch("/api/v1/irrigation/advise", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
          errBox.textContent = isUr
            ? "لائیو موسم دستیاب نہیں؛ دستی موسمی جدول استعمال کیا گیا۔"
            : `Live weather unavailable (${liveErr.message}); used manual forecast table.`;
          errBox.classList.remove("hidden");
        } else {
          throw liveErr;
        }
      }

      state.waterStress = res.water_stress_level || "none";
      state.humidityWarning = res.disease_risk_warning || null;
      updateContextBanner();

      const del = res.delivery || {};
      const checklist = (res.farmer_checklist || []).map((c) => `<li>${escapeHtml(c)}</li>`).join("");
      const bal = res.daily_balance || [];
      if (isLive && bal.length) {
        state.forecastDays = bal.map((b) => ({
          date: b.date,
          t_min_c: 10,
          t_max_c: 24,
          rainfall_mm: b.rainfall_mm,
          humidity_pct: b.humidity_pct,
          wind_speed_kmh: b.wind_speed_kmh,
          et0_fao_mm: b.et0_mm,
        }));
      }

      const depthVal = res.recommended_depth_mm > 0
        ? `${Number(del.net_depth_inches ?? (res.recommended_depth_mm / 25.4)).toFixed(1)} in (${Number(res.recommended_depth_mm).toFixed(0)} mm)`
        : "0 mm";
      const pumpTime = res.recommended_depth_mm > 0
        ? formatHoursHm(del.tubewell_hours_total, isUr)
        : (isUr ? "0 منٹ" : "0 min");
      const pumpSub = res.recommended_depth_mm > 0
        ? `${formatHoursHm(del.tubewell_hours_per_acre, isUr)} / ${isUr ? "ایکڑ" : "acre"} (${del.tubewell_cusec || 1} cusec)`
        : (del.best_time_of_day || "");

      resBox.innerHTML = `
        <div class="sfa-card" style="margin-top:0.85rem;">
          <div class="sfa-card-title">${escapeHtml(res.headline)}</div>
          <p class="sfa-card-desc">${escapeHtml(res.explanation)}</p>
          <div class="sfa-card-status">
            ${isUr ? "مرحلہ" : "Stage"}: ${escapeHtml(res.growth_stage?.stage_name)} (Kc = ${res.growth_stage?.kc})
            &nbsp;|&nbsp; ${isUr ? "پانی کا دباؤ" : "Water Stress"}: ${escapeHtml(res.water_stress_level)}
            &nbsp;|&nbsp; ET0: ${escapeHtml(res.et0_method || "FAO-56")}
          </div>
        </div>

        <div class="sfa-grid-4">
          <div class="sfa-metric">
            <div class="sfa-metric-label">${isUr ? "تجویز کردہ پانی" : "Water Depth"}</div>
            <div class="sfa-metric-val">${escapeHtml(depthVal)}</div>
            <div class="sfa-metric-sub">${del.standard_pani_fraction != null ? `${Number(del.standard_pani_fraction).toFixed(2)}x pani` : ""}</div>
          </div>
          <div class="sfa-metric">
            <div class="sfa-metric-label">${isUr ? "ٹیوب ویل چلانے کا وقت" : "Tubewell Runtime"}</div>
            <div class="sfa-metric-val">${escapeHtml(pumpTime)}</div>
            <div class="sfa-metric-sub">${escapeHtml(pumpSub)}</div>
          </div>
          <div class="sfa-metric">
            <div class="sfa-metric-label">${isUr ? "موجودہ کمی بمقابلہ حد" : "Depletion / RAW"}</div>
            <div class="sfa-metric-val">${Number(res.starting_depletion_mm).toFixed(1)} / ${Number(res.raw_threshold_mm).toFixed(1)} mm</div>
            <div class="sfa-metric-sub">${res.history_mode === "open_meteo_past_weather" ? (isUr ? "حالیہ موسم سے حساب" : "Past weather tracked") : (isUr ? "اندازہ" : "Estimated")}</div>
          </div>
          <div class="sfa-metric">
            <div class="sfa-metric-label">${isUr ? "بارش (گزشتہ + 7 دن)" : "Rain (Past + 7d)"}</div>
            <div class="sfa-metric-val">${Number(res.past_rain_mm || 0).toFixed(1)} + ${Number(res.forecast_total_rain_mm).toFixed(1)} mm</div>
            <div class="sfa-metric-sub">${del.field_area_acres ? `${del.field_area_acres} ac` : ""}</div>
          </div>
        </div>

        ${checklist ? `<div class="sfa-card" style="margin-top:0.75rem;"><div class="sfa-card-title">${isUr ? "کاشتکار کے لیے عملی ہدایات" : "Farmer Action Plan"}</div><ul style="margin:0.4rem 0 0;padding-inline-start:1.25rem;">${checklist}</ul></div>` : ""}
        ${res.critical_stage_alert ? `<div class="sfa-info-box">${escapeHtml(res.critical_stage_alert)}</div>` : ""}
        ${res.lodging_warning ? `<div class="sfa-warning-box">${escapeHtml(res.lodging_warning)}</div>` : ""}
        ${res.disease_risk_warning ? `<div class="sfa-warning-box">${escapeHtml(res.disease_risk_warning)}</div>` : ""}
        ${res.disease_irrigation_note ? `<div class="sfa-warning-box">${escapeHtml(res.disease_irrigation_note)}</div>` : ""}
        <div class="chart-box"><canvas id="chart-irrigation" height="140"></canvas></div>
      `;
      resBox.classList.remove("hidden");

      destroyChart("irrigation");
      const ctx = document.getElementById("chart-irrigation");
      if (ctx && bal.length && window.Chart) {
        state.charts["irrigation"] = new Chart(ctx, {
          type: "line",
          data: {
            labels: bal.map((b) => b.date),
            datasets: [
              {
                label: isUr ? "نمی کی کمی (mm)" : "Soil Depletion (mm)",
                data: bal.map((b) => Number(b.depletion_mm)),
                borderColor: "#111827",
                backgroundColor: "rgba(17,24,39,0.06)",
                tension: 0.15,
              },
              {
                label: isUr ? "حدِ آبپاشی RAW (mm)" : "RAW Trigger (mm)",
                data: bal.map((b) => Number(b.raw_threshold_mm)),
                borderColor: "#6B7280",
                borderDash: [5, 4],
                pointRadius: 0,
              },
              {
                type: "bar",
                label: isUr ? "بارش (mm)" : "Rainfall (mm)",
                data: bal.map((b) => Number(b.rainfall_mm)),
                backgroundColor: "#D1D5DB",
              },
            ],
          },
          options: { scales: { y: { beginAtZero: true } } },
        });
      }
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      loading.classList.add("hidden");
    }
  }

  const SOIL_PRESETS_VALUES = {
    weak_sandy: { om: 0.55, p: 4.5, k: 70, ph: 8.0 },
    medium_loam: { om: 0.75, p: 6.5, k: 110, ph: 8.1 },
    fertile_clay: { om: 1.15, p: 11.0, k: 170, ph: 7.8 },
    kallar_alkaline: { om: 0.50, p: 4.0, k: 95, ph: 8.6 },
  };

  async function runFertilizer() {
    const errBox = document.getElementById("fert-error");
    const resBox = document.getElementById("fert-results");
    const isUr = state.lang === "ur";
    errBox.classList.add("hidden");
    const applyDis = document.getElementById("fert-apply-disease").checked;
    const presetVal = document.getElementById("fert-preset").value || null;
    try {
      const res = await apiFetch("/api/v1/fertilizer/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          organic_matter_pct: Number(document.getElementById("fert-om").value),
          olsen_p_ppm: Number(document.getElementById("fert-p").value),
          exchangeable_k_ppm: Number(document.getElementById("fert-k").value),
          soil_ph: Number(document.getElementById("fert-ph").value),
          soil_preset: presetVal,
          sowing_timing: document.getElementById("fert-sowing").value || "timely",
          dap_price_pkr: Number(document.getElementById("fert-price-dap").value || 12200),
          urea_price_pkr: Number(document.getElementById("fert-price-urea").value || 4600),
          sop_price_pkr: Number(document.getElementById("fert-price-sop").value || 11500),
          farming_system: document.getElementById("fert-sys").value,
          previous_crop: document.getElementById("fert-prev").value,
          area_value: Number(document.getElementById("fert-area").value),
          area_unit: document.getElementById("fert-unit").value,
          crop: "wheat",
          detected_disease: applyDis ? state.detectedDisease : null,
          lang: state.lang,
        }),
      });
      const p = res.fertilizer_products;
      const ss = res.soil_status || {};
      const cost = res.cost_estimate_pkr || {};
      const stages = res.stage_bag_plan || [];
      const checklist = (res.farmer_checklist || []).map((c) => `<li>${escapeHtml(c)}</li>`).join("");
      const stageRows = stages
        .map(
          (st) => `
          <tr>
            <td style="text-align:start;font-weight:600;">${escapeHtml(st.stage)}</td>
            <td>${Number(st.dap_bags).toFixed(1)} (${Number(st.dap_kg).toFixed(0)} kg)</td>
            <td>${Number(st.urea_bags).toFixed(1)} (${Number(st.urea_kg).toFixed(0)} kg)</td>
            <td>${Number(st.sop_bags).toFixed(1)} (${Number(st.sop_kg).toFixed(0)} kg)</td>
            <td style="text-align:start;">${escapeHtml(st.note)}</td>
          </tr>`
        )
        .join("");

      const bagLbl = isUr ? "تھیلے" : "bags";
      const buyLbl = isUr ? "خریدیں" : "Buy";

      resBox.innerHTML = `
        <div class="sfa-info-box" style="margin-top:0.85rem;">
          <strong>${isUr ? "زمین کی غذائی حالت" : "Soil Nutrient Status"}:</strong>
          N: <strong>${escapeHtml(ss.nitrogen_label || ss.nitrogen)}</strong> &nbsp;|&nbsp;
          P: <strong>${escapeHtml(ss.phosphorus_label || ss.phosphorus)}</strong> &nbsp;|&nbsp;
          K: <strong>${escapeHtml(ss.potassium_label || ss.potassium)}</strong> &nbsp;|&nbsp;
          pH: <strong>${Number(ss.ph).toFixed(1)}</strong>
          &nbsp;|&nbsp; <strong>${isUr ? "تخمینہ خرچ" : "Est. Cost"}:</strong> Rs ${Number(cost.total_pkr || 0).toLocaleString()}
          (Rs ${Number(cost.per_acre_pkr || 0).toLocaleString()} / ${isUr ? "ایکڑ" : "acre"})
        </div>
        ${res.sowing_note ? `<div class="sfa-info-box">${escapeHtml(res.sowing_note)}</div>` : ""}
        ${res.disease_nitrogen_note ? `<div class="sfa-warning-box">${escapeHtml(res.disease_nitrogen_note)}</div>` : ""}
        ${(res.ph_warnings || []).map((w) => `<div class="sfa-warning-box">${escapeHtml(w)}</div>`).join("")}
        ${res.micronutrient_note ? `<div class="sfa-info-box">${escapeHtml(res.micronutrient_note)}</div>` : ""}
        <div class="sfa-info-box">${escapeHtml(res.previous_crop_note)}</div>

        <div class="sfa-grid-3" style="margin:0.75rem 0;">
          <div class="sfa-metric">
            <div class="sfa-metric-label">${escapeHtml(p.DAP.name)}</div>
            <div class="sfa-metric-val">${buyLbl}: ${Number(p.DAP.rounded_bags_to_buy).toFixed(1)} ${bagLbl}</div>
            <div class="sfa-metric-sub">${Number(p.DAP.kg_per_acre).toFixed(1)} kg/ac · Rs ${Number(p.DAP.estimated_cost_pkr || 0).toLocaleString()}</div>
          </div>
          <div class="sfa-metric">
            <div class="sfa-metric-label">${escapeHtml(p.Urea.name)}</div>
            <div class="sfa-metric-val">${buyLbl}: ${Number(p.Urea.rounded_bags_to_buy).toFixed(1)} ${bagLbl}</div>
            <div class="sfa-metric-sub">${Number(p.Urea.kg_per_acre).toFixed(1)} kg/ac · Rs ${Number(p.Urea.estimated_cost_pkr || 0).toLocaleString()}</div>
          </div>
          <div class="sfa-metric">
            <div class="sfa-metric-label">${escapeHtml(p.SOP.name)}</div>
            <div class="sfa-metric-val">${buyLbl}: ${Number(p.SOP.rounded_bags_to_buy).toFixed(1)} ${bagLbl}</div>
            <div class="sfa-metric-sub">${Number(p.SOP.kg_per_acre).toFixed(1)} kg/ac · Rs ${Number(p.SOP.estimated_cost_pkr || 0).toLocaleString()}</div>
          </div>
        </div>

        ${checklist ? `<div class="sfa-card"><div class="sfa-card-title">${isUr ? "کاشتکار کے لیے عملی ہدایات" : "Farmer Action Plan"}</div><ul style="margin:0.4rem 0 0;padding-inline-start:1.25rem;">${checklist}</ul></div>` : ""}

        <h3>${isUr ? "مرحلہ وار کھاد کے تھیلے" : "Stage-by-Stage Bag Plan"} (${res.area_acres} ${isUr ? "ایکڑ" : "acres"})</h3>
        <table>
          <thead>
            <tr>
              <th>${isUr ? "مرحلہ" : "Stage"}</th>
              <th>DAP</th>
              <th>${isUr ? "یوریا" : "Urea"}</th>
              <th>SOP</th>
              <th>${isUr ? "طریقہ" : "Application"}</th>
            </tr>
          </thead>
          <tbody>${stageRows}</tbody>
        </table>

        <div class="chart-box"><canvas id="chart-fertilizer" height="125"></canvas></div>
      `;
      resBox.classList.remove("hidden");

      destroyChart("fertilizer");
      const ctx = document.getElementById("chart-fertilizer");
      if (ctx && window.Chart) {
        state.charts["fertilizer"] = new Chart(ctx, {
          type: "bar",
          data: {
            labels: [p.DAP.name, p.Urea.name, p.SOP.name],
            datasets: [{
              label: `${isUr ? "50 کلو تھیلے" : "50 kg Bags"} (${res.area_acres} ${isUr ? "ایکڑ" : "acres"})`,
              data: [Number(p.DAP.rounded_bags_to_buy), Number(p.Urea.rounded_bags_to_buy), Number(p.SOP.rounded_bags_to_buy)],
              backgroundColor: ["#111827", "#4B5563", "#9CA3AF"],
              borderRadius: 2,
            }],
          },
          options: { scales: { y: { beginAtZero: true } } },
        });
      }
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    populateMapLocations();
    renderForecastTable();
    loadSystemInfo();

    document.getElementById("btn-mobile-menu").addEventListener("click", () => {
      document.getElementById("sfa-sidebar").classList.toggle("open");
    });
    document.querySelectorAll(".sfa-nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    document.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jump));
    });
    document.getElementById("lang-en").addEventListener("click", () => {
      state.lang = "en";
      applyLanguage();
      loadSystemInfo();
    });
    document.getElementById("lang-ur").addEventListener("click", () => {
      state.lang = "ur";
      applyLanguage();
      loadSystemInfo();
    });
    document.getElementById("sidebar-district").addEventListener("change", (e) => {
      const hit = state.districts.find((d) => d.id === e.target.value);
      if (hit) {
        document.getElementById("irr-district").value = hit.id;
        if (PUNJAB_36_COORDS[hit.name_en]) {
          document.getElementById("map-district").value = hit.name_en;
          if (state.map) state.map.setView(PUNJAB_36_COORDS[hit.name_en], 13);
        }
      }
    });
    document.getElementById("map-district").addEventListener("change", (e) => {
      const coords = PUNJAB_36_COORDS[e.target.value];
      if (coords && state.map) state.map.setView(coords, 13);
    });
    document.getElementById("map-subarea").addEventListener("change", (e) => {
      if (!e.target.value || !state.map) return;
      const [lat, lon] = e.target.value.split(",").map(Number);
      state.map.setView([lat, lon], 15);
      const status = document.getElementById("map-place-status");
      status.className = "sfa-info-box";
      status.textContent = `Zoomed into ${e.target.options[e.target.selectedIndex].text}. Zoom in closer or click Freehand Draw to trace your field.`;
      status.classList.remove("hidden");
    });
    document.getElementById("map-search").addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        searchPlace();
      }
    });
    document.getElementById("btn-find-place").addEventListener("click", searchPlace);
    document.getElementById("btn-gps-locate").addEventListener("click", locateUserGps);
    document.getElementById("btn-predict-selected").addEventListener("click", runFieldPrediction);
    document.getElementById("btn-refresh-yield").addEventListener("click", runFieldPrediction);
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      const yieldPanel = document.getElementById("panel-yield");
      if (!yieldPanel || !yieldPanel.classList.contains("active") || !state.activeRing) return;
      const tag = e.target && e.target.tagName ? e.target.tagName.toUpperCase() : "";
      if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
      if (e.target && e.target.id === "btn-predict-selected") return;
      e.preventDefault();
      runFieldPrediction();
    });
    document.getElementById("btn-analyze-leaf").addEventListener("click", analyzeDisease);
    syncSowingDateFromDas();
    document.getElementById("irr-sowing-date").addEventListener("change", syncDasFromSowingDate);
    document.getElementById("irr-das").addEventListener("change", syncSowingDateFromDas);
    document.getElementById("irr-wx-mode").addEventListener("change", (e) => {
      const wrap = document.getElementById("irr-forecast-wrap");
      if (e.target.value === "manual") wrap.classList.remove("hidden");
      else wrap.classList.add("hidden");
    });
    document.getElementById("btn-fetch-weather").addEventListener("click", fetchLiveWeather);
    document.getElementById("btn-run-irr").addEventListener("click", runIrrigation);
    document.getElementById("fert-preset").addEventListener("change", (e) => {
      const vals = SOIL_PRESETS_VALUES[e.target.value];
      if (!vals) return;
      document.getElementById("fert-om").value = vals.om;
      document.getElementById("fert-p").value = vals.p;
      document.getElementById("fert-k").value = vals.k;
      document.getElementById("fert-ph").value = vals.ph;
    });
    ["fert-om", "fert-p", "fert-k", "fert-ph"].forEach((id) => {
      document.getElementById(id).addEventListener("input", () => {
        document.getElementById("fert-preset").value = "";
      });
    });
    document.getElementById("btn-run-fert").addEventListener("click", runFertilizer);
  });
})();
