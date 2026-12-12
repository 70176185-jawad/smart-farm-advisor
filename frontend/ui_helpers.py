"""Shared Streamlit UI helpers: CSS injection, local @font-face, RTL Urdu mode, and banners."""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from shared.config import PROJECT_ROOT
from shared.i18n import normalize_lang

ASSETS_DIR: Path = PROJECT_ROOT / "assets"
FONTS_DIR: Path = ASSETS_DIR / "fonts"
LOGO_PATH: Path = ASSETS_DIR / "logo_wheat.svg"
STYLES_PATH: Path = ASSETS_DIR / "styles.css"


def _font_face_css() -> str:
    """Build @font-face rules for locally bundled Inter and Noto Nastaliq Urdu fonts."""
    rules: list[str] = []
    font_candidates = [
        ("Inter", "Inter-Regular.woff2", "woff2", 400),
        ("Inter", "Inter-Regular.ttf", "truetype", 400),
        ("Inter", "Inter-Bold.woff2", "woff2", 700),
        ("Inter", "Inter-Bold.ttf", "truetype", 700),
        ("Noto Nastaliq Urdu", "NotoNastaliqUrdu-Regular.woff2", "woff2", 400),
        ("Noto Nastaliq Urdu", "NotoNastaliqUrdu-Regular.ttf", "truetype", 400),
        ("Noto Nastaliq Urdu", "NotoNastaliqUrdu-Bold.woff2", "woff2", 700),
        ("Noto Nastaliq Urdu", "NotoNastaliqUrdu-Bold.ttf", "truetype", 700),
    ]
    for family, filename, fmt, weight in font_candidates:
        fpath = FONTS_DIR / filename
        if fpath.is_file() and fpath.stat().st_size > 0:
            b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
            mime = "font/woff2" if fmt == "woff2" else "font/ttf"
            rules.append(
                f"""
@font-face {{
  font-family: '{family}';
  src: url('data:{mime};base64,{b64}') format('{fmt}');
  font-weight: {weight};
  font-style: normal;
  font-display: swap;
}}"""
            )
    return "\n".join(rules)


def load_svg_logo(width_px: int = 44) -> str:
    """Return inline SVG markup for the Smart Farm Advisor wheat logo."""
    if LOGO_PATH.is_file():
        svg = LOGO_PATH.read_text(encoding="utf-8")
        return svg.replace('width="64"', f'width="{width_px}"').replace(
            'height="64"', f'height="{width_px}"'
        )
    return ""


def inject_theme_and_direction(lang: str) -> None:
    """Apply custom CSS, local @font-face fonts, and LTR/RTL layout rules."""
    code = normalize_lang(lang)
    base_css = STYLES_PATH.read_text(encoding="utf-8") if STYLES_PATH.is_file() else ""
    font_css = _font_face_css()

    if code == "ur":
        dir_css = """
html, body, [data-testid="stAppViewContainer"], .main .block-container {
  direction: rtl;
  text-align: right;
  font-family: 'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', 'Urdu Typesetting', Tahoma, sans-serif !important;
  line-height: 2.05;
}
[data-testid="stSidebar"] {
  direction: rtl;
  text-align: right;
  font-family: 'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', 'Urdu Typesetting', Tahoma, sans-serif !important;
}
.stSelectbox label, .stNumberInput label, .stTextInput label, .stRadio label,
.stCheckbox label, .stFileUploader label, .stSlider label,
p, li, h1, h2, h3, .sfa-card, .sfa-disclaimer, .sfa-warning-box, .sfa-info-box {
  direction: rtl;
  text-align: right;
  line-height: 2.0;
}
.sfa-warning-box, .sfa-info-box {
  border-left: 1px solid var(--sfa-border);
  border-right: 4px solid var(--sfa-gold);
}
.sfa-warning-box {
  border-right-color: var(--sfa-warn);
}
[data-baseweb="select"], [data-baseweb="select"] * {
  line-height: 1.55 !important;
}
/* Keep Plotly charts and numeric tables readable without mirroring SVG coordinates */
.js-plotly-plot, [data-testid="stDataFrame"] {
  direction: ltr;
}
"""
    else:
        dir_css = """
html, body, [data-testid="stAppViewContainer"], .main .block-container, [data-testid="stSidebar"] {
  direction: ltr;
  text-align: left;
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
  line-height: 1.55;
}
"""

    st.markdown(f"<style>{font_css}\n{base_css}\n{dir_css}</style>", unsafe_allow_html=True)


def render_brand_header(title: str, subtitle: str) -> None:
    """Render clean brand header with inline wheat SVG logo."""
    svg = load_svg_logo(width_px=46)
    st.markdown(
        f"""
<div class="sfa-header">
  <div style="flex-shrink:0;">{svg}</div>
  <div>
    <div class="sfa-header-title">{title}</div>
    <p class="sfa-header-sub">{subtitle}</p>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_synthetic_banner(lang: str, is_synthetic: bool, custom_text: str | None = None) -> None:
    """Render a clear red-bordered banner whenever synthetic data is active."""
    if not is_synthetic:
        return
    code = normalize_lang(lang)
    text = custom_text or (
        "SYNTHETIC DATA: This view is using synthetic sample data for demonstration only. Do not treat synthetic metrics as real-world results."
        if code == "en"
        else "مصنوعی ڈیٹا: یہ حصہ صرف آزمائش کے لیے مصنوعی نمونہ ڈیٹا استعمال کر رہا ہے۔ ان نتائج کو حقیقی کھیت کی کارکردگی نہ سمجھیں۔"
    )
    st.markdown(f'<div class="sfa-synthetic-banner">{text}</div>', unsafe_allow_html=True)


def render_disclaimer(lang: str, extra_text: str | None = None) -> None:
    """Render standard extension-officer disclaimer at the bottom of recommendation pages."""
    code = normalize_lang(lang)
    base = (
        "Advisory notice: Always confirm chemical choice, dose, and fertilizer quantities with a local Punjab Agriculture Extension officer or the product label before application."
        if code == "en"
        else "ضروری ہدایت: کسی بھی زرعی دوا کے انتخاب، مقدار اور کھاد کے استعمال سے پہلے مقامی محکمہ زراعت پنجاب کے افسر یا پروڈکٹ کے لیبل سے تصدیق ضرور کروائیں۔"
    )
    msg = extra_text or base
    st.markdown(f'<div class="sfa-disclaimer">{msg}</div>', unsafe_allow_html=True)
