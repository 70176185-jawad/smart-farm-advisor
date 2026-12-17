"""FAO-56 Wheat Irrigation Advisor page (Module 3)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import advise_irrigation_api, fetch_forecast_api
from frontend.ui_helpers import render_disclaimer


def _default_manual_forecast_df() -> pd.DataFrame:
    today = date.today()
    rows = []
    for i in range(7):
        rows.append(
            {
                "date": (today + timedelta(days=i)).isoformat(),
                "t_min_c": 10.0 + (i % 3),
                "t_max_c": 23.0 + (i % 4),
                "rainfall_mm": 0.0,
                "humidity_pct": 62.0,
            }
        )
    return pd.DataFrame(rows)


def render_irrigation_page(status: dict[str, Any], lang: str) -> None:
    is_ur = lang == "ur"

    st.markdown(
        f"## {'آبپاشی کی رہنمائی (FAO-56)' if is_ur else 'FAO-56 Irrigation Advisor'}"
    )
    st.write(
        "گندم کی عمر، زمین کی قسم اور 7 دن کے موسم (لائیو یا آف لائن دستی اندراج) سے پانی کی ضرورت کا حساب لگائیں۔"
        if is_ur
        else "Calculate wheat crop water use (ET0 × Kc) and soil moisture balance using either live Open-Meteo or offline manual 7-day forecasts."
    )

    districts = status.get("districts", [])
    dist_map = {d["name"]: d["id"] for d in districts}
    dist_names = list(dist_map.keys())
    default_id = st.session_state.get("district_id", "multan")
    default_idx = next(
        (i for i, d in enumerate(districts) if d["id"] == default_id), 0
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        chosen_dist_name = st.selectbox(
            "ضلع" if is_ur else "District", dist_names, index=default_idx
        )
        district_id = dist_map[chosen_dist_name]
    with c2:
        das = st.number_input(
            "بوائی کے بعد دن (DAS)" if is_ur else "Days After Sowing (DAS)",
            min_value=0,
            max_value=160,
            value=45,
            step=1,
        )
    with c3:
        soil_labels = {
            ("ریتلی میرا (ہلکی)" if is_ur else "Sandy Loam"): "sandy_loam",
            ("میرا زمین" if is_ur else "Loam"): "loam",
            ("چکنی میرا (بھاری)" if is_ur else "Clay Loam"): "clay_loam",
        }
        chosen_soil = st.selectbox(
            "زمین کی قسم" if is_ur else "Soil Texture",
            list(soil_labels.keys()),
            index=1,
        )
        soil_texture = soil_labels[chosen_soil]
    with c4:
        days_since = st.number_input(
            "آخری پانی کے بعد دن" if is_ur else "Days Since Last Irrigation",
            min_value=0,
            max_value=90,
            value=18,
            step=1,
        )

    f1, f2, f3 = st.columns(3)
    with f1:
        field_area_acres = st.number_input(
            "رقبہ (ایکڑ)" if is_ur else "Field Area (Acres)",
            min_value=0.1,
            max_value=5000.0,
            value=5.0,
            step=0.25,
        )
    with f2:
        method_opts = {
            ("روایتی کھلا پانی" if is_ur else "Traditional Flood (~65%)"): "flood",
            ("لیزر لیول کھیت" if is_ur else "Laser-Leveled Flood (~78%)"): "laser_flood",
            ("کھیلیوں پر کاشت" if is_ur else "Bed / Furrow (~75%)"): "furrow",
            ("اسپرنکلر" if is_ur else "Sprinkler (~85%)"): "sprinkler",
        }
        chosen_method = st.selectbox(
            "آبپاشی کا طریقہ" if is_ur else "Irrigation Method",
            list(method_opts.keys()),
        )
        irrigation_method = method_opts[chosen_method]
    with f3:
        pump_opts = {
            ("0.5 کیوسک (~14 L/s)" if is_ur else "0.5 Cusec (~14 L/s)"): 14.2,
            ("1.0 کیوسک (~28 L/s)" if is_ur else "1.0 Cusec (~28 L/s)"): 28.3,
            ("1.5 کیوسک (~42 L/s)" if is_ur else "1.5 Cusec (~42 L/s)"): 42.5,
        }
        chosen_pump = st.selectbox(
            "ٹیوب ویل کا سائز" if is_ur else "Tubewell Size",
            list(pump_opts.keys()),
            index=1,
        )
        tubewell_lps = pump_opts[chosen_pump]

    mode = st.radio(
        "موسمی پیشگوئی کا ذریعہ" if is_ur else "Weather Forecast Source",
        options=["manual", "live"],
        format_func=lambda m: (
            ("دستی اندراج (آف لائن موڈ)" if is_ur else "Manual 7-Day Entry (Offline Mode)")
            if m == "manual"
            else ("لائیو 7 دن کی پیشگوئی (Open-Meteo)" if is_ur else "Live 7-Day Forecast (Open-Meteo)")
        ),
        horizontal=True,
    )

    if "manual_forecast_df" not in st.session_state:
        st.session_state["manual_forecast_df"] = _default_manual_forecast_df()

    forecast_days: list[dict[str, Any]] | None = None
    if mode == "manual":
        st.caption(
            "نیچے موجود جدول میں روزانہ درجہ حرارت، بارش اور نمی تبدیل کی جا سکتی ہے۔"
            if is_ur
            else "Edit daily temperature (°C), rainfall (mm), and humidity (%) below for offline testing."
        )
        edited_df = st.data_editor(
            st.session_state["manual_forecast_df"],
            num_rows="fixed",
            use_container_width=True,
            key="irr_manual_editor",
        )
        st.session_state["manual_forecast_df"] = edited_df
        forecast_days = edited_df.to_dict(orient="records")
    else:
        if st.button("لائیو پیشگوئی حاصل کریں" if is_ur else "Fetch Live 7-Day Forecast"):
            try:
                live = fetch_forecast_api(district_id=district_id, days=7)
                st.session_state["live_forecast_df"] = pd.DataFrame(live["days"])
            except Exception as exc:
                st.error(
                    f"{'لائیو موسم حاصل نہیں ہو سکا، براہ کرم دستی اندراج استعمال کریں' if is_ur else 'Could not fetch live Open-Meteo forecast; switch to Manual mode'}: {exc}"
                )
        if "live_forecast_df" in st.session_state:
            st.dataframe(st.session_state["live_forecast_df"], use_container_width=True)
            forecast_days = st.session_state["live_forecast_df"].to_dict(orient="records")

    if st.button("آبپاشی کا مشورہ حاصل کریں" if is_ur else "Get Irrigation Advice", type="primary"):
        try:
            payload = {
                "district_id": district_id,
                "days_after_sowing": int(das),
                "soil_texture": soil_texture,
                "days_since_last_irrigation": int(days_since),
                "use_live_weather": mode == "live",
                "forecast_days": forecast_days,
                "field_area_acres": float(field_area_acres),
                "tubewell_lps": float(tubewell_lps),
                "irrigation_method": irrigation_method,
                "crop": "wheat",
                "detected_disease": st.session_state.get("detected_disease"),
                "lang": lang,
            }
            res = advise_irrigation_api(payload)
        except Exception as exc:
            st.error(str(exc))
            render_disclaimer(lang)
            return

        # Save cross-module feedback outputs
        st.session_state["water_stress_level"] = res["water_stress_level"]
        st.session_state["high_humidity_warning"] = res.get("disease_risk_warning")

        st.markdown(
            f"""
<div class="sfa-card">
  <div class="sfa-card-title">{res['headline']}</div>
  <p class="sfa-card-desc">{res['explanation']}</p>
  <div class="sfa-card-status">
    {'مرحلہ' if is_ur else 'Stage'}: {res['growth_stage']['stage_name']} (Kc = {res['growth_stage']['kc']}) |
    {'پانی کا دباؤ' if is_ur else 'Water Stress'}: {res['water_stress_level']}
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

        deliv = res.get("delivery") or {}
        m1, m2, m3, m4 = st.columns(4)
        depth_lbl = (
            f"{deliv.get('net_depth_inches', res['recommended_depth_mm']/25.4):.1f} in ({res['recommended_depth_mm']:.0f} mm)"
            if res["recommended_depth_mm"] > 0
            else "0 mm"
        )
        m1.metric("تجویز کردہ پانی" if is_ur else "Recommended Depth", depth_lbl)
        m2.metric(
            "ٹیوب ویل وقت" if is_ur else "Tubewell Time",
            f"{deliv.get('tubewell_hours_total', 0.0):.1f} hr",
            delta=f"{deliv.get('tubewell_hours_per_acre', 0.0):.2f} hr/ac" if res["recommended_depth_mm"] > 0 else None,
            delta_color="off",
        )
        m3.metric(
            "موجودہ کمی / RAW" if is_ur else "Depletion / RAW",
            f"{res['starting_depletion_mm']:.1f} / {res['raw_threshold_mm']:.1f} mm",
        )
        m4.metric(
            "بارش (گزشتہ + 7 دن)" if is_ur else "Rain (Past + 7d)",
            f"{res.get('past_rain_mm', 0.0):.1f} + {res['forecast_total_rain_mm']:.1f} mm",
        )

        checklist = res.get("farmer_checklist") or []
        if checklist:
            st.markdown(f"### {'کاشتکار کے لیے عملی ہدایات' if is_ur else 'Farmer Action Plan'}")
            for item in checklist:
                st.markdown(f"- {item}")

        if res.get("critical_stage_alert"):
            st.markdown(f'<div class="sfa-info-box">{res["critical_stage_alert"]}</div>', unsafe_allow_html=True)
        if res.get("lodging_warning"):
            st.markdown(f'<div class="sfa-warning-box">{res["lodging_warning"]}</div>', unsafe_allow_html=True)
        if res.get("disease_risk_warning"):
            st.markdown(f'<div class="sfa-warning-box">{res["disease_risk_warning"]}</div>', unsafe_allow_html=True)
        if res.get("disease_irrigation_note"):
            st.markdown(f'<div class="sfa-warning-box">{res["disease_irrigation_note"]}</div>', unsafe_allow_html=True)

        # Daily water balance chart
        bal_df = pd.DataFrame(res["daily_balance"])
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=bal_df["date"],
                y=bal_df["rainfall_mm"],
                name="Rainfall (mm)" if not is_ur else "بارش (mm)",
                marker_color="#C9A227",
                opacity=0.65,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=bal_df["date"],
                y=bal_df["depletion_mm"],
                mode="lines+markers",
                name="Soil Depletion (mm)" if not is_ur else "نمی کی کمی (mm)",
                line=dict(color="#1F5130", width=2.5),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=bal_df["date"],
                y=bal_df["raw_threshold_mm"],
                mode="lines",
                name="RAW Trigger (mm)" if not is_ur else "حدِ آبپاشی (mm)",
                line=dict(color="#A63A3A", width=2, dash="dash"),
            )
        )
        fig.update_layout(
            title=("7 روزہ زمینی نمی کا توازن" if is_ur else "7-Day Soil Moisture Depletion vs RAW Threshold"),
            xaxis_title="Date",
            yaxis_title="Water Depth (mm)",
            yaxis=dict(rangemode="tozero", showgrid=True, gridcolor="#E8E4D8"),
            paper_bgcolor="#FAF7F0",
            plot_bgcolor="#FFFFFF",
            font=dict(color="#1E2A22"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            height=330,
            margin=dict(l=20, r=20, t=55, b=35),
        )
        st.plotly_chart(fig, use_container_width=True)

    render_disclaimer(lang)
