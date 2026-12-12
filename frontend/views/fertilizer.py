"""Soil-Test Fertilizer Recommender page (Module 4)."""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import recommend_fertilizer_api
from frontend.ui_helpers import render_disclaimer


def render_fertilizer_page(status: dict[str, Any], lang: str) -> None:
    is_ur = lang == "ur"

    st.markdown(
        f"## {'زمین کے ٹیسٹ کے مطابق کھاد کا منصوبہ' if is_ur else 'Soil-Test Fertilizer Recommender'}"
    )
    st.write(
        "مٹی کی لیبارٹری رپورٹ (نامیاتی مادہ، فاسفورس، پوٹاش، پی ایچ) درج کریں تاکہ ڈی اے پی، یوریا اور پوٹاش کے تھیلوں کی درست تعداد معلوم ہو سکے۔"
        if is_ur
        else "Enter soil lab test values to calculate wheat nutrient targets and practical 50 kg bags of DAP, Urea, and SOP."
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        om_pct = st.number_input(
            "نامیاتی مادہ (%)" if is_ur else "Organic Matter (%)",
            min_value=0.1,
            max_value=5.0,
            value=0.75,
            step=0.05,
        )
    with c2:
        olsen_p = st.number_input(
            "فاسفورس — اولسن P (ppm)" if is_ur else "Olsen Phosphorus (ppm)",
            min_value=0.5,
            max_value=60.0,
            value=6.5,
            step=0.5,
        )
    with c3:
        ex_k = st.number_input(
            "پوٹاشیم K (ppm)" if is_ur else "Exchangeable K (ppm)",
            min_value=10.0,
            max_value=500.0,
            value=110.0,
            step=5.0,
        )
    with c4:
        soil_ph = st.number_input(
            "زمین کی پی ایچ (pH)" if is_ur else "Soil pH",
            min_value=4.5,
            max_value=10.0,
            value=8.1,
            step=0.1,
        )

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        system_opts = {"نہری / آبپاش" if is_ur else "Irrigated": "irrigated", "بارانی" if is_ur else "Rainfed": "rainfed"}
        sys_lbl = st.selectbox("نظامِ آبپاشی" if is_ur else "Farming System", list(system_opts.keys()))
        farming_system = system_opts[sys_lbl]
    with f2:
        prev_opts = {
            ("خالی کھیت" if is_ur else "Fallow"): "fallow",
            ("دھان" if is_ur else "Rice"): "rice",
            ("کپاس" if is_ur else "Cotton"): "cotton",
            ("مکئی" if is_ur else "Maize"): "maize",
            ("پھلی دار فصل" if is_ur else "Legume"): "legume",
        }
        prev_lbl = st.selectbox("پچھلی فصل" if is_ur else "Previous Crop", list(prev_opts.keys()))
        previous_crop = prev_opts[prev_lbl]
    with f3:
        area_val = st.number_input("رقبہ" if is_ur else "Field Area", min_value=0.25, max_value=5000.0, value=5.0, step=0.5)
    with f4:
        unit_opts = {"ایکڑ" if is_ur else "Acres": "acres", "ہیکٹر" if is_ur else "Hectares": "hectares"}
        unit_lbl = st.selectbox("اکائی" if is_ur else "Area Unit", list(unit_opts.keys()))
        area_unit = unit_opts[unit_lbl]

    session_disease = st.session_state.get("detected_disease")
    apply_disease = st.checkbox(
        f"{'تشخیص شدہ بیماری کا اثر شامل کریں' if is_ur else 'Include active detected disease feedback'} ({session_disease or 'None'})",
        value=bool(session_disease and session_disease != "Healthy"),
    )

    if st.button("کھاد کا منصوبہ بنائیں" if is_ur else "Generate Fertilizer Plan", type="primary"):
        payload = {
            "organic_matter_pct": float(om_pct),
            "olsen_p_ppm": float(olsen_p),
            "exchangeable_k_ppm": float(ex_k),
            "soil_ph": float(soil_ph),
            "farming_system": farming_system,
            "previous_crop": previous_crop,
            "area_value": float(area_val),
            "area_unit": area_unit,
            "crop": "wheat",
            "detected_disease": session_disease if apply_disease else None,
            "lang": lang,
        }
        res = recommend_fertilizer_api(payload)

        if res.get("disease_nitrogen_note"):
            st.markdown(f'<div class="sfa-warning-box">{res["disease_nitrogen_note"]}</div>', unsafe_allow_html=True)
        for ph_w in res.get("ph_warnings", []):
            st.markdown(f'<div class="sfa-warning-box">{ph_w}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sfa-info-box">{res["previous_crop_note"]}</div>', unsafe_allow_html=True)

        prods = res["fertilizer_products"]
        c_dap, c_urea, c_sop = st.columns(3)
        c_dap.metric(prods["DAP"]["name"], f"{prods['DAP']['total_bags']:.1f} bags", f"{prods['DAP']['kg_per_acre']:.1f} kg/acre")
        c_urea.metric(prods["Urea"]["name"], f"{prods['Urea']['total_bags']:.1f} bags", f"{prods['Urea']['kg_per_acre']:.1f} kg/acre")
        c_sop.metric(prods["SOP"]["name"], f"{prods['SOP']['total_bags']:.1f} bags", f"{prods['SOP']['kg_per_acre']:.1f} kg/acre")

        # Bar chart of 50 kg bags
        names = [prods[k]["name"] for k in ("DAP", "Urea", "SOP")]
        bags = [prods[k]["total_bags"] for k in ("DAP", "Urea", "SOP")]
        fig = go.Figure(
            go.Bar(
                x=names,
                y=bags,
                marker_color=["#1F5130", "#C9A227", "#6E7B71"],
                text=[f"{b:.1f}" for b in bags],
                textposition="auto",
            )
        )
        fig.update_layout(
            title=(f"کل کھاد کے تھیلے ({res['area_acres']} ایکڑ)" if is_ur else f"Total 50 kg Fertilizer Bags ({res['area_acres']} acres)"),
            yaxis_title="50 kg Bags",
            xaxis_title="",
            yaxis=dict(rangemode="tozero", showgrid=True, gridcolor="#E8E4D8"),
            paper_bgcolor="#FAF7F0",
            plot_bgcolor="#FFFFFF",
            font=dict(color="#1E2A22"),
            height=290,
            margin=dict(l=20, r=20, t=45, b=35),
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown(f"### {'کھاد ڈالنے کا شیڈول' if is_ur else 'Split Application Schedule'}")
        for step_txt in res.get("split_application_schedule", []):
            st.markdown(f"- {step_txt}")

    render_disclaimer(lang)
