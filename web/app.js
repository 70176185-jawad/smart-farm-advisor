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

  const I18N = {
    en: {
      brand_title: "Smart Farm Advisor",
      brand_sub: "Wheat Decision Support System — Punjab, Pakistan",
      tab_home: "Home",
      tab_yield: "Satellite Yield Map",
      tab_disease: "Disease Detection",
      tab_irrigation: "Irrigation Advisor",
      tab_fertilizer: "Fertilizer Plan",
      home_welcome: "Welcome to Smart Farm Advisor",
      home_desc: "Select a module below for Punjab wheat farmers: 10 m Sentinel-2 field yield estimation, leaf disease detection, FAO-56 irrigation scheduling, and soil-test fertilizer planning.",
      card_yield_t: "Satellite Wheat Yield Map",
      card_yield_d: "Outline any field parcel with your cursor over hybrid satellite imagery to fetch 10 m Sentinel-2 NDVI and district-calibrated yield.",
      card_dis_t: "Leaf Disease Detection",
      card_dis_d: "Upload a wheat leaf photo for MobileNetV2 classification, top-3 confidence scores, and treatment guidance.",
      card_irr_t: "FAO-56 Irrigation Advisor",
      card_irr_d: "Compute 7-day crop water balance using live Open-Meteo forecasts or offline manual weather inputs.",
      card_fert_t: "Soil-Test Fertilizer Planner",
      card_fert_d: "Calculate N-P2O5-K2O and practical 50 kg bags of DAP, Urea, and SOP from soil lab results.",
      open_btn: "Open Module",
      yield_title: "Satellite Wheat Yield Prediction",
      yield_instr: "Click the green Freehand Draw (Move Cursor) button on the top-left of the map, then hold & drag around any wheat field boundary (or use the Polygon/Rectangle tools).",
      lbl_center_dist: "Center District",
      lbl_search_place: "Search Village, Chak, or Town",
      btn_find: "Find",
      opt_settings: "Optional Settings (District, Imagery Window & Stress Links)",
      lbl_dist_confirm: "Confirm Calibration District",
      lbl_img_window: "Sentinel-2 Imagery Window",
      lbl_det_disease: "Detected Leaf Disease",
      lbl_water_stress: "Water Stress Level",
      btn_refresh_yield: "Refresh Satellite Yield Forecast",
      dis_title: "Leaf Disease Detection",
      dis_desc: "Upload a clear close-up photo of a wheat leaf. The MobileNetV2 classifier returns the top 3 matches and treatment guidance.",
      lbl_upload_leaf: "Upload wheat leaf photo",
      btn_analyze_leaf: "Analyze Leaf",
      irr_title: "FAO-56 Irrigation Advisor",
      irr_desc: "Calculate wheat water balance (ET0 × Kc) using live Open-Meteo 7-day weather forecasts or manual inputs.",
      lbl_district: "District",
      lbl_das: "Days After Sowing (DAS)",
      lbl_soil_tex: "Soil Texture",
      lbl_days_since: "Days Since Last Irrigation",
      btn_fetch_wx: "Fetch Live 7-Day Open-Meteo Forecast",
      btn_run_irr: "Get Irrigation Advice",
      fert_title: "Soil-Test Fertilizer Recommender",
      fert_desc: "Enter soil lab values to calculate wheat nutrient targets and practical 50 kg bags of DAP, Urea, and SOP.",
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
      tab_home: "ہوم",
      tab_yield: "سیٹلائٹ پیداوار نقشہ",
      tab_disease: "پتوں کی بیماری",
      tab_irrigation: "آبپاشی مشیر",
      tab_fertilizer: "کھاد کا منصوبہ",
      home_welcome: "اسمارٹ فارم ایڈوائزر میں خوش آمدید",
      home_desc: "پنجاب کے گندم کے کاشتکاروں کے لیے سیٹلائٹ پیداوار کا اندازہ، بیماری کی تشخیص، آبپاشی اور کھاد کا نظام۔",
      card_yield_t: "گندم کی سیٹلائٹ پیداوار کا نقشہ",
      card_yield_d: "سیٹلائٹ نقشے پر ماؤس گھما کر اپنا کھیت منتخب کریں اور 10 میٹر Sentinel-2 پیداوار حاصل کریں۔",
      card_dis_t: "پتوں کی بیماری کی تشخیص",
      card_dis_d: "گندم کے پتے کی تصویر اپ لوڈ کریں اور سرفہرست 3 ممکنہ بیماریوں اور علاج کی رہنمائی دیکھیں۔",
      card_irr_t: "آبپاشی کی رہنمائی (FAO-56)",
      card_irr_d: "لائیو موسمی پیشگوئی یا دستی اندراج سے 7 دن کا زمینی نمی کا حساب لگائیں۔",
      card_fert_t: "زمین کے ٹیسٹ کے مطابق کھاد",
      card_fert_d: "مٹی کی رپورٹ سے ڈی اے پی، یوریا اور پوٹاش کے 50 کلو تھیلوں کی درست تعداد نکالیں۔",
      open_btn: "ماڈیول کھولیں",
      yield_title: "گندم کی سیٹلائٹ پیداوار کا اندازہ",
      yield_instr: "نقشے پر آزاد لکیر (Freehand Draw) بٹن دبا کر ماؤس گھمائیں اور اپنے کھیت کی حد بنائیں۔",
      lbl_center_dist: "ضلع",
      lbl_search_place: "گاؤں / علاقہ / تحصیل تلاش کریں",
      btn_find: "تلاش",
      opt_settings: "اختیاری ترتیبات (ضلع، سیٹلائٹ وقت اور کھیت کے دباؤ کے لنکس)",
      lbl_dist_confirm: "ضلعی بنیاد کی تصدیق",
      lbl_img_window: "سیٹلائٹ تصویر کا وقت",
      lbl_det_disease: "پتوں کی بیماری کی کیفیت",
      lbl_water_stress: "پانی کے دباؤ کی کیفیت",
      btn_refresh_yield: "تازہ ترین سیٹلائٹ پیشگوئی حاصل کریں",
      dis_title: "پتوں کی بیماری کی تشخیص",
      dis_desc: "گندم کے پتے کی واضح تصویر اپ لوڈ کریں۔ سسٹم تین ممکنہ نتائج اور رہنمائی دکھائے گا۔",
      lbl_upload_leaf: "گندم کے پتے کی تصویر منتخب کریں",
      btn_analyze_leaf: "تجزیہ کریں",
      irr_title: "آبپاشی کی رہنمائی (FAO-56)",
      irr_desc: "گندم کی عمر، زمین کی قسم اور 7 دن کے موسم سے پانی کی ضرورت کا حساب لگائیں۔",
      lbl_district: "ضلع",
      lbl_das: "بوائی کے بعد دن (DAS)",
      lbl_soil_tex: "زمین کی قسم",
      lbl_days_since: "آخری پانی کے بعد دن",
      btn_fetch_wx: "لائیو 7 دن کی پیشگوئی حاصل کریں",
      btn_run_irr: "آبپاشی کا مشورہ حاصل کریں",
      fert_title: "زمین کے ٹیسٹ کے مطابق کھاد کا منصوبہ",
      fert_desc: "مٹی کی رپورٹ درج کریں تاکہ ڈی اے پی، یوریا اور پوٹاش کے تھیلوں کی تعداد معلوم ہو سکے۔",
      lbl_om: "نامیاتی مادہ (%)",
      lbl_p: "فاسفورس P (ppm)",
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
    activeRing: null,
    forecastDays: buildDefaultForecast(),
    map: null,
    drawnItems: null,
    freehandBtn: null,
    districts: [],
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

  function applyLanguage() {
    const dict = I18N[state.lang];
    document.body.classList.toggle("rtl", state.lang === "ur");
    document.getElementById("brand-title").textContent = dict.brand_title;
    document.getElementById("brand-sub").textContent = dict.brand_sub;
    document.getElementById("btn-lang").textContent = state.lang === "en" ? "اردو" : "English";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    if (state.freehandBtn) {
      state.freehandBtn.textContent = state.lang === "ur" ? "آزاد لکیر (ماؤس گھمائیں)" : "Freehand Draw (Move Cursor)";
    }
  }

  function switchTab(tabId) {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === tabId);
    });
    document.querySelectorAll(".panel").forEach((p) => {
      p.classList.toggle("active", p.id === `panel-${tabId}`);
    });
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
    const summary = document.getElementById("home-status-summary");
    try {
      const [status, districts] = await Promise.all([
        apiFetch(`/api/v1/system/status?lang=${state.lang}`),
        apiFetch(`/api/v1/system/districts?lang=${state.lang}`),
      ]);
      badge.textContent = "API Connected ✓";
      const yld = status.modules?.yield_prediction || {};
      const dis = status.modules?.disease_detection || {};
      summary.innerHTML =
        `<strong>Pilot Crop:</strong> ${escapeHtml(status.pilot_crop || "wheat").toUpperCase()} &nbsp;|&nbsp; ` +
        `<strong>Disease CNN:</strong> ${dis.ready ? "Ready" : "Unavailable"} &nbsp;|&nbsp; ` +
        `<strong>Satellite Yield Model:</strong> ${yld.ready ? escapeHtml(yld.model_name || "Ready") : "Unavailable"}`;

      state.districts = Array.isArray(districts) ? districts : [];
      const irrSelect = document.getElementById("irr-district");
      irrSelect.innerHTML = "";
      state.districts.forEach((d) => {
        const opt = document.createElement("option");
        opt.value = d.id;
        opt.textContent = d.name || d.name_en || d.id;
        if (d.id === "multan") opt.selected = true;
        irrSelect.appendChild(opt);
      });
    } catch (err) {
      badge.textContent = "API Offline";
      summary.className = "err-box";
      summary.textContent = `Could not reach backend API: ${err.message}`;
    }
  }

  function populate36Districts() {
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
  }

  function initMapOnce() {
    if (state.map) return;
    const [lat, lon] = PUNJAB_36_COORDS["Multan"];
    const map = L.map("field-map", { center: [lat, lon], zoom: 12 });
    state.map = map;

    const esriSat = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri World Imagery", maxZoom: 19 }
    ).addTo(map);

    const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "OpenStreetMap",
      maxZoom: 19,
    });

    const places = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri Places", maxZoom: 19 }
    ).addTo(map);

    const roads = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}",
      { attribution: "Esri Transportation", maxZoom: 19 }
    ).addTo(map);

    L.control.layers(
      { "Satellite Imagery": esriSat, "Street Map": osm },
      { "Area & Village Names": places, "Roads & Canals": roads }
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
        polygon: { allowIntersection: false, shapeOptions: { color: "#1F5130" } },
        rectangle: { shapeOptions: { color: "#1F5130" } },
      },
    });
    map.addControl(drawControl);

    addFreehandControl(map, drawnItems);

    map.on(L.Draw.Event.CREATED, (e) => {
      drawnItems.clearLayers();
      drawnItems.addLayer(e.layer);
      const latlngs = e.layer.getLatLngs()[0] || [];
      if (latlngs.length < 3) return;
      state.activeRing = latlngs.map((pt) => [pt.lng, pt.lat]);
      runFieldPrediction();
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
        a.textContent = "Freehand Draw (Move Cursor)";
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
      preview = L.polyline(latlngs, { color: "#C9A227", weight: 3, dashArray: "6,4" }).addTo(map);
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
      const poly = L.polygon(pts, { color: "#1F5130", weight: 3, fillColor: "#C9A227", fillOpacity: 0.25 });
      drawnItems.clearLayers();
      drawnItems.addLayer(poly);
      state.activeRing = pts.map((ll) => [ll.lng, ll.lat]);
      runFieldPrediction();
    }

    const el = map.getContainer();
    el.addEventListener("mousedown", start);
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", end);
    el.addEventListener("touchstart", start, { passive: false });
    el.addEventListener("touchmove", move, { passive: false });
    window.addEventListener("touchend", end, { passive: false });
  }

  async function runFieldPrediction() {
    if (!state.activeRing) return;
    const loading = document.getElementById("yield-loading");
    const errBox = document.getElementById("yield-error");
    const resBox = document.getElementById("yield-results");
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
    const snap = res.sentinel2_snapshot || {};
    const imgHtml = snap.ndvi_preview_png_b64
      ? `<img class="preview-img" src="data:image/png;base64,${snap.ndvi_preview_png_b64}" alt="Sentinel-2 NDVI Heatmap" />
         <div class="metric-sub">${escapeHtml(snap.scene_id)} | ${escapeHtml(snap.scene_date)} | Cloud: ${snap.scene_cloud_cover_pct}%</div>`
      : "";

    const warns = (res.field_warnings || []).concat(
      res.district_boundary_warning ? [res.district_boundary_warning] : []
    );
    const stressMsgs = (res.stress_adjustments || []).map((a) => a.message);

    resBox.innerHTML = `
      <div class="info-box">${escapeHtml(res.calibration_note)}</div>
      ${warns.map((w) => `<div class="warn-box">${escapeHtml(w)}</div>`).join("")}
      <div class="grid-4" style="margin:12px 0;">
        <div class="metric-card">
          <div class="metric-label">Field Area & District</div>
          <div class="metric-value">${Number(res.field_area_acres).toFixed(2)} ac</div>
          <div class="metric-sub">${escapeHtml(res.district)} (${Number(res.field_area_ha).toFixed(2)} ha)</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">Field Yield (maunds/acre)</div>
          <div class="metric-value">${Number(res.field_yield_maunds_acre).toFixed(1)} md/ac</div>
          <div class="metric-sub">${Number(res.vigor_adjustment_applied_pct) >= 0 ? "+" : ""}${Number(res.vigor_adjustment_applied_pct).toFixed(1)}% NDVI adj</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">Field Yield (t/ha)</div>
          <div class="metric-value">${Number(res.field_yield_t_ha).toFixed(2)} t/ha</div>
          <div class="metric-sub">Baseline: ${Number(res.district_baseline_t_ha).toFixed(2)} t/ha</div>
        </div>
        <div class="metric-card">
          <div class="metric-label">Total Expected Harvest</div>
          <div class="metric-value">${Number(res.total_expected_maunds).toFixed(0)} md</div>
          <div class="metric-sub">${Number(res.total_expected_tonnes).toFixed(2)} tonnes</div>
        </div>
      </div>
      <div class="grid-2" style="margin-top:10px;">
        <div>${imgHtml}</div>
        <div>
          <div class="metric-card" style="margin-bottom:10px;">
            <div class="metric-label">10 m Sentinel-2 NDVI Comparison</div>
            <div class="metric-sub"><strong>Plot Mean NDVI:</strong> ${snap.plot_ndvi_mean != null ? Number(snap.plot_ndvi_mean).toFixed(3) : "N/A"}</div>
            <div class="metric-sub"><strong>Surrounding Cropland NDVI:</strong> ${snap.surrounding_cropland_ndvi_mean != null ? Number(snap.surrounding_cropland_ndvi_mean).toFixed(3) : "N/A"}</div>
            <div class="metric-sub" style="margin-top:6px;">
              <strong>Range:</strong> ${Number(res.field_range_t_ha[0]).toFixed(2)}–${Number(res.field_range_t_ha[1]).toFixed(2)} t/ha
              (${Number(res.field_range_maunds_acre[0]).toFixed(1)}–${Number(res.field_range_maunds_acre[1]).toFixed(1)} md/ac)
            </div>
          </div>
          ${stressMsgs.map((m) => `<div class="warn-box">${escapeHtml(m)}</div>`).join("")}
        </div>
      </div>
    `;
  }

  async function searchPlace() {
    const q = document.getElementById("map-search").value.trim();
    const status = document.getElementById("map-place-status");
    if (!q) return;
    status.className = "info-box";
    status.textContent = "Searching...";
    status.classList.remove("hidden");
    try {
      for (const query of [`${q}, Punjab, Pakistan`, `${q}, Pakistan`]) {
        const resp = await fetch(
          `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(query)}&format=json&limit=1`
        );
        const hits = await resp.json();
        if (hits && hits.length > 0) {
          const hit = hits[0];
          state.map.setView([parseFloat(hit.lat), parseFloat(hit.lon)], 14);
          status.textContent = `Centered on: ${hit.display_name}`;
          return;
        }
      }
      status.className = "warn-box";
      status.textContent = "Location not found. Try a nearby town or tehsil name.";
    } catch (err) {
      status.className = "err-box";
      status.textContent = `Search error: ${err.message}`;
    }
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
      document.getElementById("fert-disease-lbl").textContent =
        `Include active detected disease feedback (${state.detectedDisease || "None"})`;

      const top3 = (res.top_predictions || [])
        .map(
          (item) => `
          <div class="bar-row">
            <div class="bar-label"><span>${escapeHtml(item.display_name)}</span><span>${(item.confidence * 100).toFixed(1)}%</span></div>
            <div class="bar-track"><div class="bar-fill" style="width:${(item.confidence * 100).toFixed(1)}%"></div></div>
          </div>`
        )
        .join("");

      const tr = res.treatment || {};
      const prevList = (tr.cultural_and_preventive || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("");

      out.innerHTML = res.is_uncertain
        ? `<div class="warn-box"><strong>Low Confidence</strong><br/>${escapeHtml(res.fallback_message)}</div>${top3}`
        : `<div class="info-box"><strong>${escapeHtml(tr.display_name)}</strong> (${(res.confidence * 100).toFixed(1)}%)<br/><small>Agent: ${escapeHtml(tr.pathogen || "-")}</small></div>
           ${res.healthy_caution_note ? `<div class="warn-box">${escapeHtml(res.healthy_caution_note)}</div>` : ""}
           ${top3}
           <p><strong>Symptoms:</strong> ${escapeHtml(tr.symptoms || "")}</p>
           <p><strong>Guidance:</strong> ${escapeHtml(tr.treatment_guidance || "")}</p>
           ${prevList ? `<ul>${prevList}</ul>` : ""}`;
      resWrap.classList.remove("hidden");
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
        const i = Number(inp.dataset.f);
        const k = inp.dataset.k;
        state.forecastDays[i][k] = Number(inp.value);
      });
    });
  }

  async function fetchLiveWeather() {
    const errBox = document.getElementById("irr-error");
    errBox.classList.add("hidden");
    const distId = document.getElementById("irr-district").value || "multan";
    try {
      const data = await apiFetch(`/api/v1/irrigation/forecast?district_id=${encodeURIComponent(distId)}&days=7`);
      if (Array.isArray(data.days) && data.days.length) {
        state.forecastDays = data.days;
        renderForecastTable();
      }
    } catch (err) {
      errBox.textContent = `Live weather unavailable: ${err.message}`;
      errBox.classList.remove("hidden");
    }
  }

  async function runIrrigation() {
    const errBox = document.getElementById("irr-error");
    const resBox = document.getElementById("irr-results");
    errBox.classList.add("hidden");
    try {
      const res = await apiFetch("/api/v1/irrigation/advise", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          district_id: document.getElementById("irr-district").value || "multan",
          days_after_sowing: Number(document.getElementById("irr-das").value),
          soil_texture: document.getElementById("irr-soil").value,
          days_since_last_irrigation: Number(document.getElementById("irr-days-since").value),
          use_live_weather: false,
          forecast_days: state.forecastDays,
          crop: "wheat",
          detected_disease: state.detectedDisease,
          lang: state.lang,
        }),
      });
      state.waterStress = res.water_stress_level || "none";
      const balRows = (res.daily_balance || [])
        .map(
          (b) => `<tr><td>${escapeHtml(b.date)}</td><td>${Number(b.et0_mm).toFixed(1)}</td><td>${Number(b.etc_mm).toFixed(1)}</td><td>${Number(b.rainfall_mm).toFixed(1)}</td><td>${Number(b.depletion_mm).toFixed(1)}</td><td>${Number(b.raw_threshold_mm).toFixed(1)}</td></tr>`
        )
        .join("");
      resBox.innerHTML = `
        <div class="info-box"><strong>${escapeHtml(res.headline)}</strong><br/>${escapeHtml(res.explanation)}</div>
        <div class="grid-4">
          <div class="metric-card"><div class="metric-label">Recommended Depth</div><div class="metric-value">${Number(res.recommended_depth_mm).toFixed(0)} mm</div></div>
          <div class="metric-card"><div class="metric-label">Current Depletion</div><div class="metric-value">${Number(res.starting_depletion_mm).toFixed(1)} mm</div></div>
          <div class="metric-card"><div class="metric-label">RAW Threshold</div><div class="metric-value">${Number(res.raw_threshold_mm).toFixed(1)} mm</div></div>
          <div class="metric-card"><div class="metric-label">7-Day Rain</div><div class="metric-value">${Number(res.forecast_total_rain_mm).toFixed(1)} mm</div></div>
        </div>
        ${res.critical_stage_alert ? `<div class="info-box">${escapeHtml(res.critical_stage_alert)}</div>` : ""}
        ${res.disease_risk_warning ? `<div class="warn-box">${escapeHtml(res.disease_risk_warning)}</div>` : ""}
        <table><thead><tr><th>Date</th><th>ET0</th><th>ETc</th><th>Rain</th><th>Depletion</th><th>RAW</th></tr></thead><tbody>${balRows}</tbody></table>
      `;
      resBox.classList.remove("hidden");
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    }
  }

  async function runFertilizer() {
    const errBox = document.getElementById("fert-error");
    const resBox = document.getElementById("fert-results");
    errBox.classList.add("hidden");
    const applyDis = document.getElementById("fert-apply-disease").checked;
    try {
      const res = await apiFetch("/api/v1/fertilizer/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          organic_matter_pct: Number(document.getElementById("fert-om").value),
          olsen_p_ppm: Number(document.getElementById("fert-p").value),
          exchangeable_k_ppm: Number(document.getElementById("fert-k").value),
          soil_ph: Number(document.getElementById("fert-ph").value),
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
      const sched = (res.split_application_schedule || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("");
      resBox.innerHTML = `
        ${res.disease_nitrogen_note ? `<div class="warn-box">${escapeHtml(res.disease_nitrogen_note)}</div>` : ""}
        ${(res.ph_warnings || []).map((w) => `<div class="warn-box">${escapeHtml(w)}</div>`).join("")}
        <div class="info-box">${escapeHtml(res.previous_crop_note)}</div>
        <div class="grid-3">
          <div class="metric-card"><div class="metric-label">${escapeHtml(p.DAP.name)}</div><div class="metric-value">${Number(p.DAP.total_bags).toFixed(1)} bags</div><div class="metric-sub">${Number(p.DAP.kg_per_acre).toFixed(1)} kg/acre</div></div>
          <div class="metric-card"><div class="metric-label">${escapeHtml(p.Urea.name)}</div><div class="metric-value">${Number(p.Urea.total_bags).toFixed(1)} bags</div><div class="metric-sub">${Number(p.Urea.kg_per_acre).toFixed(1)} kg/acre</div></div>
          <div class="metric-card"><div class="metric-label">${escapeHtml(p.SOP.name)}</div><div class="metric-value">${Number(p.SOP.total_bags).toFixed(1)} bags</div><div class="metric-sub">${Number(p.SOP.kg_per_acre).toFixed(1)} kg/acre</div></div>
        </div>
        <ul>${sched}</ul>
      `;
      resBox.classList.remove("hidden");
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    populate36Districts();
    renderForecastTable();
    loadSystemInfo();

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    document.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jump));
    });
    document.getElementById("btn-lang").addEventListener("click", () => {
      state.lang = state.lang === "en" ? "ur" : "en";
      applyLanguage();
      loadSystemInfo();
    });
    document.getElementById("map-district").addEventListener("change", (e) => {
      const coords = PUNJAB_36_COORDS[e.target.value];
      if (coords && state.map) state.map.setView(coords, 12);
    });
    document.getElementById("btn-find-place").addEventListener("click", searchPlace);
    document.getElementById("btn-refresh-yield").addEventListener("click", runFieldPrediction);
    document.getElementById("btn-analyze-leaf").addEventListener("click", analyzeDisease);
    document.getElementById("btn-fetch-weather").addEventListener("click", fetchLiveWeather);
    document.getElementById("btn-run-irr").addEventListener("click", runIrrigation);
    document.getElementById("btn-run-fert").addEventListener("click", runFertilizer);
  });
})();
