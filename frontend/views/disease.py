"""Leaf Disease Detection page (Module 1)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import plotly.graph_objects as go
import streamlit as st
from PIL import Image

from frontend.api_client import predict_disease_api
from frontend.ui_helpers import render_disclaimer, render_synthetic_banner
from shared.config import DISEASE_SPLIT_MANIFEST_PATH, SAMPLE_DISEASE_DIR


def _find_sample_images() -> list[tuple[str, Path]]:
    """Locate a few representative sample test images if available locally."""
    samples: list[tuple[str, Path]] = []
    if DISEASE_SPLIT_MANIFEST_PATH.is_file():
        manifest = json.loads(DISEASE_SPLIT_MANIFEST_PATH.read_text(encoding="utf-8"))
        seen_classes: set[str] = set()
        for item in manifest.get("splits", {}).get("test", []):
            cls = item["class"]
            if cls in seen_classes:
                continue
            p = Path(item["path"])
            if p.is_file():
                samples.append((f"{cls} (real test sample)", p))
                seen_classes.add(cls)
            if len(samples) >= 5:
                break
    elif SAMPLE_DISEASE_DIR.is_dir():
        for cls_dir in sorted(SAMPLE_DISEASE_DIR.iterdir()):
            if cls_dir.is_dir():
                first = next(cls_dir.glob("*.png"), None)
                if first:
                    samples.append((f"{cls_dir.name} (synthetic sample)", first))
    return samples


def render_disease_page(status: dict[str, Any], lang: str) -> None:
    is_ur = lang == "ur"
    dis_meta = status.get("modules", {}).get("disease_detection", {})
    render_synthetic_banner(lang, bool(dis_meta.get("is_synthetic")))

    st.markdown(
        f"## {'پتوں کی بیماری کی تشخیص' if is_ur else 'Leaf Disease Detection'}"
    )
    st.write(
        "گندم کے پتے کی واضح اور روشن تصویر اپ لوڈ کریں۔ سسٹم تین ممکنہ نتائج اور رہنمائی دکھائے گا۔"
        if is_ur
        else "Upload a clear, well-lit close-up photo of a wheat leaf. The advisor shows the top 3 matches and treatment guidance."
    )

    if st.session_state.get("high_humidity_warning"):
        st.markdown(
            f'<div class="sfa-warning-box">{st.session_state["high_humidity_warning"]}</div>',
            unsafe_allow_html=True,
        )

    col_up, col_sample = st.columns([2, 1])
    with col_up:
        uploaded = st.file_uploader(
            "گندم کے پتے کی تصویر منتخب کریں" if is_ur else "Upload wheat leaf photo",
            type=["jpg", "jpeg", "png", "webp"],
        )
    with col_sample:
        samples = _find_sample_images()
        sample_labels = ["--"] + [s[0] for s in samples]
        chosen_sample = st.selectbox(
            "یا نمونہ تصویر آزمائیں" if is_ur else "Or try a sample image",
            sample_labels,
        )

    img_bytes: bytes | None = None
    filename = "leaf.png"
    if uploaded is not None:
        img_bytes = uploaded.getvalue()
        filename = uploaded.name
    elif chosen_sample != "--":
        match_path = next(p for lbl, p in samples if lbl == chosen_sample)
        img_bytes = match_path.read_bytes()
        filename = match_path.name

    if img_bytes is not None:
        col_img, col_res = st.columns([1, 1.4])
        with col_img:
            st.image(
                Image.open(uploaded) if uploaded is not None else Image.open(match_path),
                caption=filename,
                use_container_width=True,
            )

        with st.spinner("تجزیہ ہو رہا ہے..." if is_ur else "Analyzing leaf photo..."):
            result = predict_disease_api(img_bytes, filename, lang=lang)

        render_synthetic_banner(
            lang, bool(result.get("is_synthetic_model")), result.get("synthetic_warning")
        )

        # Save active disease context for Yield, Irrigation & Fertilizer feedback links
        if not result.get("is_uncertain"):
            st.session_state["detected_disease"] = result["predicted_class"]
            st.session_state["disease_confidence"] = result["confidence"]
        else:
            st.session_state["detected_disease"] = None
            st.session_state["disease_confidence"] = None

        with col_res:
            if result.get("is_uncertain"):
                st.markdown(
                    f'<div class="sfa-warning-box"><strong>{"غیر یقینی نتیجہ" if is_ur else "Low Confidence — Consult an Expert"}</strong><br/>{result["fallback_message"]}</div>',
                    unsafe_allow_html=True,
                )
            else:
                tr = result["treatment"]
                st.markdown(
                    f"""
<div class="sfa-card">
  <div class="sfa-card-title">{tr['display_name']} ({result['confidence']*100:.1f}%)</div>
  <div class="sfa-caption">{'جرثومہ / سبب' if is_ur else 'Agent'}: {tr.get('pathogen', '-')}</div>
</div>
""",
                    unsafe_allow_html=True,
                )
                if result.get("healthy_caution_note"):
                    st.markdown(
                        f'<div class="sfa-info-box">{result["healthy_caution_note"]}</div>',
                        unsafe_allow_html=True,
                    )

            # Top 3 predictions chart
            top3 = result.get("top_predictions", [])
            if top3:
                labels = [f"{item['display_name']}" for item in reversed(top3)]
                scores = [round(item["confidence"] * 100.0, 1) for item in reversed(top3)]
                colors = [
                    "#C9A227" if i < len(top3) - 1 else "#1F5130"
                    for i in range(len(top3))
                ]
                fig = go.Figure(
                    go.Bar(
                        x=scores,
                        y=labels,
                        orientation="h",
                        marker_color=colors,
                        text=[f"{s:.1f}%" for s in scores],
                        textposition="auto",
                    )
                )
                fig.update_layout(
                    title=("سرفہرست 3 ممکنہ تشخیص" if is_ur else "Top 3 Predictions"),
                    xaxis_title="Confidence (%)",
                    yaxis_title="",
                    xaxis=dict(range=[0, 105], showgrid=True, gridcolor="#E8E4D8"),
                    yaxis=dict(showgrid=False),
                    paper_bgcolor="#FAF7F0",
                    plot_bgcolor="#FFFFFF",
                    font=dict(color="#1E2A22"),
                    height=240,
                    margin=dict(l=10, r=20, t=40, b=35),
                )
                st.plotly_chart(fig, use_container_width=True)

        # Detailed Treatment Guidance Card
        if not result.get("is_uncertain"):
            tr = result["treatment"]
            st.markdown(f"### {'علاج اور حفاظتی رہنمائی' if is_ur else 'Care & Management Guidance'}")
            if tr.get("needs_expert_review"):
                st.markdown(
                    f'<div class="sfa-info-box"><strong>{"ماہر کے جائزے کی ضرورت ہے" if is_ur else "Needs Expert Review"}</strong>: {tr.get("severity_risk", "")}</div>',
                    unsafe_allow_html=True,
                )
            st.markdown(f"**{'علامات' if is_ur else 'Symptoms'}:** {tr.get('symptoms', '')}")
            st.markdown(f"**{'عمومی رہنمائی' if is_ur else 'Management Guidance'}:** {tr.get('treatment_guidance', '')}")
            preventive = tr.get("cultural_and_preventive") or []
            if preventive:
                st.markdown(f"**{'احتیاطی تدابیر' if is_ur else 'Preventive Practices'}:**")
                for p_item in preventive:
                    st.markdown(f"- {p_item}")

    render_disclaimer(lang)
