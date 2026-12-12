"""Wheat Yield Prediction page (Module 2 + Interactive Satellite Field Map)."""

from __future__ import annotations

import base64
import json
from typing import Any

from branca.element import MacroElement
import folium
from folium.plugins import Draw
from jinja2 import Template
import plotly.graph_objects as go
import requests
import streamlit as st
from streamlit_folium import st_folium

from frontend.api_client import predict_field_yield_api
from frontend.ui_helpers import render_disclaimer, render_synthetic_banner
from modules.satellite.field_estimator import (
    PUNJAB_36_COORDS,
    nearest_punjab_district,
    polygon_area_and_centroid,
)
from shared.config import (
    YIELD_DISTRICT_STATS_PATH,
    YIELD_SATELLITE_FEATURE_IMPORTANCE_PNG,
)

DISEASE_CHOICES = [
    "None",
    "Healthy",
    "Yellow Rust",
    "Brown Rust",
    "Black Rust",
    "Blast",
    "Fusarium Head Blight",
    "Septoria",
    "Mildew",
    "Leaf Blight",
    "Tan spot",
    "Aphid",
]
STRESS_CHOICES = ["none", "moderate", "high", "severe"]


def _load_district_stats() -> dict[str, dict[str, Any]]:
    if YIELD_DISTRICT_STATS_PATH.is_file():
        return json.loads(YIELD_DISTRICT_STATS_PATH.read_text(encoding="utf-8"))
    return {}


def _render_stress_selectors(
    is_ur: bool,
    key_prefix: str,
) -> tuple[str, str]:
    st.markdown(
        f"### {'کھیت کے دباؤ کے عوامل (مربوط لنکس)' if is_ur else 'Field Stress Links (Cross-Module Feedback)'}"
    )
    fc1, fc2 = st.columns(2)
    session_disease = st.session_state.get("detected_disease")
    session_stress = st.session_state.get("water_stress_level") or "none"
    dis_idx = DISEASE_CHOICES.index(session_disease) if session_disease in DISEASE_CHOICES else 0
    st_idx = STRESS_CHOICES.index(session_stress) if session_stress in STRESS_CHOICES else 0
    with fc1:
        chosen_disease = st.selectbox(
            "پتوں کی بیماری کی کیفیت" if is_ur else "Detected Leaf Disease",
            DISEASE_CHOICES,
            index=dis_idx,
            key=f"{key_prefix}_disease",
        )
    with fc2:
        chosen_stress = st.selectbox(
            "پانی کے دباؤ کی کیفیت" if is_ur else "Water Stress Level",
            STRESS_CHOICES,
            index=st_idx,
            key=f"{key_prefix}_stress",
        )
    return chosen_disease, chosen_stress


def _extract_drawn_ring(map_state: dict[str, Any] | None) -> list[list[float]] | None:
    if not map_state:
        return None
    feature = map_state.get("last_active_drawing")
    if not feature:
        all_drawings = map_state.get("all_drawings") or []
        if all_drawings:
            feature = all_drawings[-1]
    if not isinstance(feature, dict):
        return None
    geom = feature.get("geometry") or {}
    if geom.get("type") != "Polygon":
        return None
    coords = geom.get("coordinates") or []
    if not coords or not isinstance(coords[0], list):
        return None
    return [[float(pt[0]), float(pt[1])] for pt in coords[0]]


def _geocode_punjab_place(query: str) -> tuple[float, float, str] | None:
    """Look up a Punjab village, chak, or town via OpenStreetMap Nominatim."""
    cleaned = query.strip()
    if not cleaned:
        return None
    for q in (f"{cleaned}, Punjab, Pakistan", f"{cleaned}, Pakistan"):
        try:
            resp = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q, "format": "json", "limit": 1},
                headers={"User-Agent": "SmartFarmAdvisor/1.0"},
                timeout=8,
            )
            if resp.status_code == 200 and resp.json():
                hit = resp.json()[0]
                return float(hit["lat"]), float(hit["lon"]), str(hit.get("display_name", cleaned))
        except Exception:
            return None
    return None


class _FreehandDrawControl(MacroElement):
    """Leaflet control allowing smooth mouse/touch cursor lasso drawing of irregular fields."""

    _template = Template(
        """
        {% macro script(this, kwargs) %}
        (function() {
            var map = {{ this._parent.get_name() }};
            var freehandActive = false;
            var isDrawing = false;
            var latlngs = [];
            var lastPt = null;
            var previewLine = null;
            var btnEl = null;

            var FreehandControl = L.Control.extend({
                options: { position: 'topleft' },
                onAdd: function() {
                    var container = L.DomUtil.create('div', 'leaflet-bar leaflet-control');
                    btnEl = L.DomUtil.create('a', '', container);
                    btnEl.href = '#';
                    btnEl.title = {{ this.tooltip|tojson }};
                    btnEl.innerHTML = {{ this.label|tojson }};
                    btnEl.style.width = 'auto';
                    btnEl.style.padding = '0 10px';
                    btnEl.style.height = '30px';
                    btnEl.style.lineHeight = '30px';
                    btnEl.style.fontSize = '12px';
                    btnEl.style.fontWeight = '600';
                    btnEl.style.backgroundColor = '#1F5130';
                    btnEl.style.color = '#FFFFFF';
                    btnEl.style.whiteSpace = 'nowrap';
                    L.DomEvent.disableClickPropagation(container);
                    L.DomEvent.on(btnEl, 'click', function(ev) {
                        L.DomEvent.preventDefault(ev);
                        L.DomEvent.stopPropagation(ev);
                        setFreehandMode(!freehandActive);
                    });
                    return container;
                }
            });
            map.addControl(new FreehandControl());

            function setFreehandMode(enable) {
                freehandActive = enable;
                isDrawing = false;
                latlngs = [];
                lastPt = null;
                if (previewLine) {
                    map.removeLayer(previewLine);
                    previewLine = null;
                }
                if (enable) {
                    map.dragging.disable();
                    map.doubleClickZoom.disable();
                    map.getContainer().style.cursor = 'crosshair';
                    if (btnEl) {
                        btnEl.style.backgroundColor = '#C9A227';
                        btnEl.style.color = '#1E2A22';
                    }
                } else {
                    map.dragging.enable();
                    map.doubleClickZoom.enable();
                    map.getContainer().style.cursor = '';
                    if (btnEl) {
                        btnEl.style.backgroundColor = '#1F5130';
                        btnEl.style.color = '#FFFFFF';
                    }
                }
            }

            function getClientPoint(ev) {
                if (ev.touches && ev.touches.length > 0) {
                    return ev.touches[0];
                }
                if (ev.changedTouches && ev.changedTouches.length > 0) {
                    return ev.changedTouches[0];
                }
                return ev;
            }

            function startStroke(ev) {
                if (!freehandActive) return;
                if (ev.target && ev.target.closest && ev.target.closest('.leaflet-control-container')) return;
                if (ev.button !== undefined && ev.button !== 0) return;
                if (ev.cancelable) ev.preventDefault();
                isDrawing = true;
                var ptObj = getClientPoint(ev);
                var rect = map.getContainer().getBoundingClientRect();
                var px = L.point(ptObj.clientX - rect.left, ptObj.clientY - rect.top);
                lastPt = px;
                latlngs = [map.containerPointToLatLng(px)];
                if (previewLine) map.removeLayer(previewLine);
                previewLine = L.polyline(latlngs, {
                    color: '#C9A227',
                    weight: 3,
                    dashArray: '6, 4'
                }).addTo(map);
            }

            function moveStroke(ev) {
                if (!freehandActive || !isDrawing) return;
                if (ev.cancelable) ev.preventDefault();
                var ptObj = getClientPoint(ev);
                var rect = map.getContainer().getBoundingClientRect();
                var px = L.point(ptObj.clientX - rect.left, ptObj.clientY - rect.top);
                if (lastPt && px.distanceTo(lastPt) < 6) return;
                lastPt = px;
                var ll = map.containerPointToLatLng(px);
                latlngs.push(ll);
                if (previewLine) previewLine.setLatLngs(latlngs);
            }

            function endStroke(ev) {
                if (!freehandActive || !isDrawing) return;
                if (ev.cancelable) ev.preventDefault();
                isDrawing = false;
                var finalPts = latlngs.slice();
                setFreehandMode(false);
                if (finalPts.length < 3) return;
                var poly = L.polygon(finalPts, {
                    color: '#1F5130',
                    weight: 3,
                    fillColor: '#C9A227',
                    fillOpacity: 0.25
                });
                var fg = window.drawnItems || (typeof drawnItems !== 'undefined' ? drawnItems : null);
                if (fg && typeof fg.addLayer === 'function') {
                    if (typeof fg.clearLayers === 'function') fg.clearLayers();
                    fg.addLayer(poly);
                } else {
                    poly.addTo(map);
                }
                map.fire('draw:created', { layer: poly, layerType: 'polygon' });
            }

            var el = map.getContainer();
            el.addEventListener('mousedown', startStroke);
            window.addEventListener('mousemove', moveStroke);
            window.addEventListener('mouseup', endStroke);
            el.addEventListener('touchstart', startStroke, { passive: false });
            el.addEventListener('touchmove', moveStroke, { passive: false });
            window.addEventListener('touchend', endStroke, { passive: false });
        })();
        {% endmacro %}
        """
    )

    def __init__(self, label: str, tooltip: str) -> None:
        super().__init__()
        self._name = "FreehandDrawControl"
        self.label = label
        self.tooltip = tooltip


def _render_map_field_tab(district_names: list[str], is_ur: bool, lang: str) -> None:
    st.write(
        "نقشے پر **آزاد لکیر (Freehand Draw)** بٹن دبا کر ماؤس گھما کر کسی بھی غیر مستطیل کھیت کی حد بنائیں، یا کونے لگانے کے لیے **Polygon** ٹول استعمال کریں۔"
        if is_ur
        else "To select **any irregular or curved field**, click the green **`Freehand Draw`** button on the top-left of the map, then hold & move your cursor around the boundary (or use the Pentagon icon to click corners one by one)."
    )

    default_name = st.session_state.get("district_name_en", "Multan")
    default_idx = district_names.index(default_name) if default_name in district_names else 0

    nav1, nav2, nav3 = st.columns([1.2, 1.5, 0.5])
    with nav1:
        focus_district = st.selectbox(
            "ضلع" if is_ur else "Center District",
            district_names,
            index=default_idx,
            key="map_focus_district",
        )
    if st.session_state.get("_prev_map_focus_district") != focus_district:
        st.session_state["_prev_map_focus_district"] = focus_district
        st.session_state.pop("searched_place_target", None)

    with nav2:
        place_query = st.text_input(
            "گاؤں / علاقہ / تحصیل تلاش کریں" if is_ur else "Search Village, Chak, or Town",
            placeholder="e.g. Shahkot, Kabirwala, Burewala" if not is_ur else "مثال: شاہکوٹ، کبیروالا",
            key="map_place_search",
        )
    with nav3:
        st.markdown("<div style='height:1.75rem;'></div>", unsafe_allow_html=True)
        find_clicked = st.button("تلاش" if is_ur else "Find", key="btn_find_place", use_container_width=True)

    if find_clicked and place_query.strip():
        hit = _geocode_punjab_place(place_query)
        if hit:
            st.session_state["searched_place_target"] = hit
        else:
            st.caption(
                "علاقہ نہیں ملا یا انٹرنیٹ دستیاب نہیں۔"
                if is_ur
                else "Location not found (or offline). Try a nearby tehsil/town name."
            )

    searched = st.session_state.get("searched_place_target")
    if searched:
        center_lat, center_lon, place_label = searched
        zoom_lvl = 14
        st.caption(f"{'مقام' if is_ur else 'Centered on'}: {place_label}")
    else:
        center_lat, center_lon = PUNJAB_36_COORDS.get(focus_district, (30.1575, 71.5249))
        zoom_lvl = 12

    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_lvl, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite Imagery",
        overlay=False,
        control=True,
    ).add_to(m)
    folium.TileLayer(
        tiles="OpenStreetMap",
        name="Street Map Only",
        overlay=False,
        control=True,
    ).add_to(m)
    # Hybrid overlays enabled by default so area/village & road names appear directly over satellite fields
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
        attr="Esri Boundaries & Places",
        name="Area & Village Names",
        overlay=True,
        show=True,
        control=True,
    ).add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}",
        attr="Esri Transportation",
        name="Roads & Canals",
        overlay=True,
        show=True,
        control=True,
    ).add_to(m)
    Draw(
        export=False,
        draw_options={
            "polyline": False,
            "circle": False,
            "circlemarker": False,
            "marker": False,
            "polygon": {"allowIntersection": False, "shapeOptions": {"color": "#1F5130"}},
            "rectangle": {"shapeOptions": {"color": "#1F5130"}},
        },
        edit_options={"edit": True, "remove": True},
    ).add_to(m)
    _FreehandDrawControl(
        label="آزاد لکیر (ماؤس گھمائیں)" if is_ur else "Freehand Draw (Move Cursor)",
        tooltip=(
            "کلک کریں، پھر ماؤس دبا کر کسی بھی ٹیڑھے میڑھے کھیت کے گرد لکیر کھینچیں"
            if is_ur
            else "Click once, then hold left-click and move your cursor around any irregular field boundary"
        ),
    ).add_to(m)
    folium.LayerControl().add_to(m)

    map_key_loc = f"{center_lat:.4f}_{center_lon:.4f}"
    map_state = st_folium(
        m,
        height=440,
        use_container_width=True,
        returned_objects=["all_drawings", "last_active_drawing"],
        key=f"sfa_field_map_{map_key_loc}",
    )

    drawn_ring = _extract_drawn_ring(map_state)
    if drawn_ring is not None:
        st.session_state["active_field_ring"] = drawn_ring
    active_ring: list[list[float]] | None = st.session_state.get("active_field_ring")

    if not active_ring:
        st.markdown(
            f'<div class="sfa-info-box">'
            f'{"ابھی کوئی زمین منتخب نہیں کی گئی۔ نقشے کے بائیں جانب مربع یا کثیرالاضلاع ٹول پر کلک کر کے کھیت کی حد بنائیں۔" if is_ur else "No field drawn yet. Click the Pentagon (Polygon) or Square (Rectangle) icon on the left edge of the map to outline any farmland parcel."}'
            f"</div>",
            unsafe_allow_html=True,
        )
        return

    try:
        geom_info = polygon_area_and_centroid(active_ring)
    except ValueError as exc:
        st.markdown(
            f'<div class="sfa-warning-box">{exc}</div>',
            unsafe_allow_html=True,
        )
        return

    loc_info = nearest_punjab_district(geom_info["centroid_lat"], geom_info["centroid_lon"])
    detected_dist = loc_info["district"]

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("منتخب رقبہ" if is_ur else "Drawn Field Area", f"{geom_info['area_acres']:.2f} acres")
    mc2.metric("ہیکٹر" if is_ur else "Hectares", f"{geom_info['area_ha']:.2f} ha")
    mc3.metric(
        "خودکار شناخت شدہ ضلع" if is_ur else "Detected District",
        detected_dist,
        delta=f"{loc_info['distance_km']} km",
        delta_color="off",
    )

    session_disease = st.session_state.get("detected_disease") or "None"
    session_stress = st.session_state.get("water_stress_level") or "none"
    det_idx = district_names.index(detected_dist) if detected_dist in district_names else 0
    window_labels = {
        "peak_rabi": (
            "تازہ ربیع چوٹی (جنوری تا مارچ — گندم کے لیے بہترین)"
            if is_ur
            else "Latest Peak Rabi (Jan–Mar — best for wheat canopy)"
        ),
        "recent_live": (
            "تازہ ترین لائیو سیٹلائٹ تصویر (گزشتہ 90 دن)"
            if is_ur
            else "Most Recent Live Scene (Last 90 days)"
        ),
    }

    with st.expander(
        "اختیاری ترتیبات (ضلع، سیٹلائٹ وقت اور کھیت کے دباؤ کے لنکس)"
        if is_ur
        else "Optional Settings (District, Imagery Window & Stress Links)",
        expanded=False,
    ):
        fc1, fc2 = st.columns(2)
        with fc1:
            confirmed_district = st.selectbox(
                "ضلعی بنیاد کی تصدیق" if is_ur else "Confirm Calibration District",
                district_names,
                index=det_idx,
                key=f"field_confirm_district_{detected_dist}",
            )
        with fc2:
            window_mode = st.selectbox(
                "سیٹلائٹ تصویر کا وقت" if is_ur else "Sentinel-2 Imagery Window",
                list(window_labels.keys()),
                format_func=lambda k: window_labels[k],
                key="field_window_mode",
            )
        chosen_disease, chosen_stress = _render_stress_selectors(is_ur, key_prefix="field")

    # Auto-predict immediately whenever a new field polygon or option is selected
    payload_key = json.dumps(
        {
            "ring": [[round(p[0], 6), round(p[1], 6)] for p in active_ring],
            "district": confirmed_district,
            "window": window_mode,
            "disease": None if chosen_disease == "None" else chosen_disease,
            "stress": chosen_stress or session_stress,
            "lang": lang,
        },
        sort_keys=True,
    )
    refresh_clicked = st.button(
        "تازہ ترین سیٹلائٹ پیشگوئی دوبارہ حاصل کریں"
        if is_ur
        else "Refresh Satellite Yield Forecast",
        key="btn_predict_field",
    )

    if refresh_clicked or st.session_state.get("last_field_yield_key") != payload_key:
        payload = {
            "polygon_lon_lat": active_ring,
            "district_override": confirmed_district,
            "window_mode": window_mode,
            "crop": "wheat",
            "detected_disease": None
            if (chosen_disease == "None" and session_disease == "None")
            else (chosen_disease if chosen_disease != "None" else session_disease),
            "disease_confidence": st.session_state.get("disease_confidence"),
            "water_stress_level": chosen_stress,
            "lang": lang,
        }
        try:
            with st.spinner(
                "10 میٹر Sentinel-2 سیٹلائٹ ڈیٹا حاصل کر کے پیداوار کا اندازہ لگایا جا رہا ہے..."
                if is_ur
                else "Fetching 10 m Sentinel-2 greenery & predicting yield automatically..."
            ):
                res = predict_field_yield_api(payload)
            st.session_state["last_field_yield_result"] = res
            st.session_state["last_field_yield_key"] = payload_key
        except Exception as exc:
            st.markdown(
                f'<div class="sfa-warning-box">{exc}</div>',
                unsafe_allow_html=True,
            )

    res = st.session_state.get("last_field_yield_result")
    if not res:
        return

    render_synthetic_banner(lang, bool(res.get("is_synthetic_model")))
    st.markdown(f'<div class="sfa-info-box">{res["calibration_note"]}</div>', unsafe_allow_html=True)

    for warn in res.get("field_warnings", []):
        st.markdown(f'<div class="sfa-warning-box">{warn}</div>', unsafe_allow_html=True)
    if res.get("district_boundary_warning"):
        st.markdown(
            f'<div class="sfa-warning-box">{res["district_boundary_warning"]}</div>',
            unsafe_allow_html=True,
        )
    if res.get("district_fallback_reason"):
        st.markdown(
            f'<div class="sfa-info-box">{res["district_fallback_reason"]}</div>',
            unsafe_allow_html=True,
        )

    r1, r2, r3, r4 = st.columns(4)
    r1.metric(
        "متوقع پیداوار (من/ایکڑ)" if is_ur else "Field Yield (maunds/acre)",
        f"{res['field_yield_maunds_acre']:.1f} md/ac",
        delta=f"{res['vigor_adjustment_applied_pct']:+.1f}% NDVI adj",
    )
    r2.metric(
        "متوقع پیداوار (ٹن/ہیکٹر)" if is_ur else "Field Yield (t/ha)",
        f"{res['field_yield_t_ha']:.2f} t/ha",
    )
    r3.metric(
        "اس کھیت کی کل متوقع پیداوار" if is_ur else "Total Expected Harvest",
        f"{res['total_expected_maunds']:.0f} md ({res['total_expected_tonnes']:.2f} t)",
    )
    r4.metric(
        "ضلعی بنیادی اوسط" if is_ur else "District Baseline",
        f"{res['district_baseline_t_ha']:.2f} t/ha",
    )

    fr_t = res["field_range_t_ha"]
    fr_m = res["field_range_maunds_acre"]
    st.caption(
        f"Scaled uncertainty range: {fr_t[0]:.2f} to {fr_t[1]:.2f} t/ha ({fr_m[0]:.1f} to {fr_m[1]:.1f} maunds/acre)"
        if not is_ur
        else f"ممکنہ حد: {fr_t[0]:.2f} تا {fr_t[1]:.2f} ٹن/ہیکٹر ({fr_m[0]:.1f} تا {fr_m[1]:.1f} من/ایکڑ)"
    )

    snap = res.get("sentinel2_snapshot") or {}
    left, right = st.columns([1.05, 1.0])
    with left:
        if snap.get("ndvi_preview_png_b64"):
            st.image(
                base64.b64decode(snap["ndvi_preview_png_b64"]),
                caption=f"{snap.get('scene_id')} | Date: {snap.get('scene_date')} | Cloud: {snap.get('scene_cloud_cover_pct')}%",
                use_container_width=True,
            )
    with right:
        p_ndvi = snap.get("plot_ndvi_mean")
        s_ndvi = snap.get("surrounding_cropland_ndvi_mean")
        s_m1, s_m2 = st.columns(2)
        s_m1.metric(
            "منتخب کھیت NDVI" if is_ur else "Plot Mean NDVI",
            f"{p_ndvi:.3f}" if p_ndvi is not None else "N/A",
        )
        s_m2.metric(
            "قریبی کھیت NDVI" if is_ur else "Surrounding Cropland NDVI",
            f"{s_ndvi:.3f}" if s_ndvi is not None else "N/A",
        )
        fig = go.Figure(
            go.Bar(
                x=[
                    "District Baseline" if not is_ur else "ضلعی بنیادی اندازہ",
                    "Calibrated Field" if not is_ur else "منتخب زمین کا اندازہ",
                ],
                y=[res["district_baseline_t_ha"], res["field_yield_t_ha"]],
                marker_color=["#6E7B71", "#1F5130"],
                text=[
                    f"{res['district_baseline_t_ha']:.2f}",
                    f"{res['field_yield_t_ha']:.2f}",
                ],
                textposition="auto",
            )
        )
        fig.update_layout(
            title="District vs. Plot Yield (t/ha)" if not is_ur else "ضلع بمقابلہ منتخب کھیت (ٹن/ہیکٹر)",
            yaxis_title="Yield (t/ha)",
            yaxis=dict(rangemode="tozero", showgrid=True, gridcolor="#E8E4D8"),
            paper_bgcolor="#FAF7F0",
            plot_bgcolor="#FFFFFF",
            font=dict(color="#1E2A22"),
            height=260,
            margin=dict(l=15, r=15, t=40, b=25),
        )
        st.plotly_chart(fig, use_container_width=True)

    for adj in res.get("stress_adjustments", []):
        st.markdown(f'<div class="sfa-warning-box">{adj["message"]}</div>', unsafe_allow_html=True)


def render_yield_page(status: dict[str, Any], lang: str) -> None:
    is_ur = lang == "ur"
    yld_meta = status.get("modules", {}).get("yield_prediction", {})
    render_synthetic_banner(lang, bool(yld_meta.get("is_synthetic")))

    st.markdown(f"## {'گندم کی سیٹلائٹ پیداوار کا اندازہ' if is_ur else 'Satellite Wheat Yield Prediction'}")

    stats = _load_district_stats()
    district_names = sorted(stats.keys()) if stats else [d["name_en"] for d in status.get("districts", [])]

    _render_map_field_tab(district_names, is_ur=is_ur, lang=lang)

    if YIELD_SATELLITE_FEATURE_IMPORTANCE_PNG.is_file():
        with st.expander(
            "اہم سیٹلائٹ اور ضلعی عوامل کا چارٹ" if is_ur else "Satellite & District Feature Importance Chart"
        ):
            st.image(
                str(YIELD_SATELLITE_FEATURE_IMPORTANCE_PNG),
                caption="Top features driving full-season satellite yield predictions (held-out validation & coefficients)."
                if not is_ur
                else "سیٹلائٹ پیداواری پیشگوئی میں سب سے اہم عوامل کا چارٹ۔",
                use_container_width=True,
            )

    render_disclaimer(lang)
