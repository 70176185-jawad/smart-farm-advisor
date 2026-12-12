"""Home dashboard view for Smart Farm Advisor."""

from __future__ import annotations

from typing import Any

import streamlit as st

from frontend.ui_helpers import render_disclaimer, render_synthetic_banner


def render_home(status: dict[str, Any], lang: str) -> None:
    is_ur = lang == "ur"
    mods = status.get("modules", {})
    dis = mods.get("disease_detection", {})
    yld = mods.get("yield_prediction", {})

    render_synthetic_banner(
        lang,
        bool(dis.get("is_synthetic") or yld.get("is_synthetic")),
    )

    st.markdown(
        f"## {'کھیت کی رہنمائی کا خلاصہ' if is_ur else 'Farm Advisory Overview'}"
    )
    st.write(
        "یہ نظام پنجاب کے گندم کے کاشتکاروں کو پتوں کی بیماری، پیداوار کے اندازے، آبپاشی کے وقت اور کھاد کی منصوبہ بندی میں سادہ رہنمائی فراہم کرتا ہے۔"
        if is_ur
        else "Plain, practical guidance for Punjab wheat growers: check leaf health, estimate district yield, schedule irrigation with FAO-56 water balance, and calculate soil-test fertilizer bags."
    )

    # Active cross-module links card
    linked_disease = st.session_state.get("detected_disease")
    linked_stress = st.session_state.get("water_stress_level")
    humidity_warn = st.session_state.get("high_humidity_warning")
    if linked_disease or linked_stress or humidity_warn:
        lines: list[str] = []
        if linked_disease:
            lines.append(
                f"• {'تشخیص شدہ بیماری' if is_ur else 'Active leaf check'}: <strong>{linked_disease}</strong>"
            )
        if linked_stress and linked_stress != "none":
            lines.append(
                f"• {'پانی کا دباؤ' if is_ur else 'Water stress'}: <strong>{linked_stress}</strong>"
            )
        if humidity_warn:
            lines.append(f"• {humidity_warn}")
        st.markdown(
            f"""
<div class="sfa-info-box">
  <strong>{'مربوط کھیت کی صورتحال' if is_ur else 'Linked Farm Context (Active Across Modules)'}</strong><br/>
  {'<br/>'.join(lines)}
</div>
""",
            unsafe_allow_html=True,
        )

    # 4 Module Dashboard Cards
    acc_txt = (
        f"{dis['test_accuracy']*100:.1f}% test acc ({dis.get('num_classes', 0)} classes)"
        if dis.get("test_accuracy") is not None
        else "Not trained yet"
    )
    yld_metrics = yld.get("metrics") or {}
    yld_txt = (
        f"{yld.get('best_model', 'model')} — R2 {yld_metrics['r2']:.3f}, RMSE {yld_metrics['rmse_t_ha']:.3f} t/ha"
        if "r2" in yld_metrics
        else "Not trained yet"
    )

    cards = [
        (
            "1. پتوں کی بیماری کی تشخیص" if is_ur else "1. Leaf Disease Detection",
            "گندم کے پتے کی تصویر سے بیماری پہچانیں اور علاج کی رہنمائی دیکھیں۔"
            if is_ur
            else "Upload a wheat leaf photo to see top-3 disease matches and care guidance.",
            f"{'حالت' if is_ur else 'Status'}: {'حقیقی ڈیٹا ماڈل' if not dis.get('is_synthetic') else 'مصنوعی نمونہ ماڈل'} — {acc_txt}"
            if is_ur
            else f"Status: {'Real dataset model' if not dis.get('is_synthetic') else 'SYNTHETIC demo model'} — {acc_txt}",
        ),
        (
            "2. گندم کی پیداوار کا اندازہ" if is_ur else "2. Wheat Yield Prediction",
            "سیٹلائٹ (NDVI، بارش، درجہ حرارت) اور ضلعی ریکارڈ کے مطابق فی ایکڑ من پیداوار کا اندازہ لگائیں۔"
            if is_ur
            else "Estimate wheat yield in tonnes/ha and maunds/acre using satellite NDVI, weather, and stress links.",
            f"{'حالت' if is_ur else 'Status'}: {'حقیقی ضلعی اور سیٹلائٹ ڈیٹا' if yld.get('satellite_enabled') else ('حقیقی ضلعی ڈیٹا' if not yld.get('is_synthetic') else 'مصنوعی ڈیٹا')} — {yld_txt}"
            if is_ur
            else f"Status: {'Real satellite + district model' if yld.get('satellite_enabled') else ('Real district CSV model' if not yld.get('is_synthetic') else 'SYNTHETIC demo model')} — {yld_txt}",
        ),
        (
            "3. آبپاشی کا مشورہ (FAO-56)" if is_ur else "3. FAO-56 Irrigation Advisor",
            "فصل کے مرحلے، زمین کی قسم اور 7 دن کے موسم کے مطابق پانی لگانے کا وقت جانیں۔"
            if is_ur
            else "Plan watering from wheat growth stage, soil type, and live or manual 7-day weather.",
            f"{'حالت' if is_ur else 'Status'}: {'تیار (لائیو اور آف لائن پیشگوئی)' if is_ur else 'Ready (Live Open-Meteo & offline manual forecast)'}",
        ),
        (
            "4. کھاد کی سفارش" if is_ur else "4. Soil-Test Fertilizer Plan",
            "مٹی کے ٹیسٹ کے مطابق ڈی اے پی، یوریا اور پوٹاش کے تھیلوں کا حساب لگائیں۔"
            if is_ur
            else "Convert N, P, K, and soil pH lab results into 50 kg DAP, Urea, and SOP bags.",
            f"{'حالت' if is_ur else 'Status'}: {'تیار (پنجاب مٹی کے اصول)' if is_ur else 'Ready (Punjab calcareous soil rules)'}",
        ),
    ]

    c1, c2 = st.columns(2)
    for idx, (title, desc, st_line) in enumerate(cards):
        col = c1 if idx % 2 == 0 else c2
        with col:
            st.markdown(
                f"""
<div class="sfa-card-accent">
  <div class="sfa-card-title">{title}</div>
  <p class="sfa-card-desc">{desc}</p>
  <div class="sfa-card-status">{st_line}</div>
</div>
""",
                unsafe_allow_html=True,
            )

    # Data Sources section
    st.markdown(f"### {'ڈیٹا کے ذرائع' if is_ur else 'Data Sources'}")
    for src in status.get("data_sources", []):
        badge = (
            ("حقیقی ڈیٹا" if is_ur else "Real data")
            if src["is_real"]
            else ("مصنوعی ڈیٹا" if is_ur else "SYNTHETIC fallback")
        )
        st.markdown(f"- **{src['module']}** (`{badge}`): {src['source']}")

    render_disclaimer(lang)
