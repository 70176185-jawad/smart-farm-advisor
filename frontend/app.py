"""Smart Farm Advisor — Streamlit App Entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable when invoked via `streamlit run frontend/app.py`
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st

from frontend.api_client import check_backend_health, get_system_status
from frontend.ui_helpers import (
    LOGO_PATH,
    inject_theme_and_direction,
    load_svg_logo,
    render_brand_header,
)
from frontend.views.disease import render_disease_page
from frontend.views.fertilizer import render_fertilizer_page
from frontend.views.home import render_home
from frontend.views.irrigation import render_irrigation_page
from frontend.views.yield_view import render_yield_page
from shared.i18n import t

st.set_page_config(
    page_title="Smart Farm Advisor — Punjab Wheat",
    page_icon=str(LOGO_PATH) if LOGO_PATH.is_file() else None,
    layout="wide",
    initial_sidebar_state="auto",
)

if "lang" not in st.session_state:
    qp_lang = st.query_params.get("lang", "en")
    st.session_state["lang"] = qp_lang if qp_lang in ("en", "ur") else "en"

# Sidebar controls: logo, language toggle, district selector, navigation
with st.sidebar:
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:0.5rem;">{load_svg_logo(34)}<strong>Smart Farm Advisor</strong></div>',
        unsafe_allow_html=True,
    )
    lang_choice = st.radio(
        "Language / زبان",
        options=["en", "ur"],
        format_func=lambda c: "English" if c == "en" else "اردو (Urdu)",
        index=0 if st.session_state["lang"] == "en" else 1,
        horizontal=True,
        key="lang_radio",
    )
    st.session_state["lang"] = lang_choice

lang = st.session_state["lang"]
inject_theme_and_direction(lang)
status = get_system_status(lang=lang)
is_ur = lang == "ur"

with st.sidebar:
    districts = status.get("districts", [])
    dist_names = [d["name"] for d in districts]
    if dist_names:
        default_d = next((i for i, d in enumerate(districts) if d["id"] == "multan"), 0)
        sel_name = st.selectbox(
            t("district_label", lang), dist_names, index=default_d, key="sidebar_district"
        )
        chosen_d = next(d for d in districts if d["name"] == sel_name)
        st.session_state["district_id"] = chosen_d["id"]
        st.session_state["district_name_en"] = chosen_d["name_en"]

    st.caption(
        f"{'فصل' if is_ur else 'Pilot Crop'}: **{'گندم (Wheat)' if is_ur else 'Wheat (Rabi)'}**"
    )
    api_up = check_backend_health()
    st.caption(
        f"{'API حالت' if is_ur else 'Backend API'}: "
        + (
            ("فعال (FastAPI)" if is_ur else "Connected (FastAPI)")
            if api_up
            else ("مقامی سروس موڈ" if is_ur else "Local service fallback")
        )
    )

# Dynamic localized navigation using st.navigation
pages = [
    st.Page(
        lambda: render_home(status, lang),
        title="ڈیش بورڈ (ہوم)" if is_ur else "Home Dashboard",
        url_path="home",
        default=True,
    ),
    st.Page(
        lambda: render_disease_page(status, lang),
        title=t("nav_disease", lang),
        url_path="disease",
    ),
    st.Page(
        lambda: render_yield_page(status, lang),
        title=t("nav_yield", lang),
        url_path="yield",
    ),
    st.Page(
        lambda: render_irrigation_page(status, lang),
        title=t("nav_irrigation", lang),
        url_path="irrigation",
    ),
    st.Page(
        lambda: render_fertilizer_page(status, lang),
        title=t("nav_fertilizer", lang),
        url_path="fertilizer",
    ),
]

nav = st.navigation(pages)
render_brand_header(t("app_title", lang), t("app_subtitle", lang))
nav.run()
