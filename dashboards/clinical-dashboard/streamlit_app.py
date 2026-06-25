"""Streamlit host for the Clinical participation-classifier dashboard.

The dashboard itself is a self-contained static page (index.html + data.js +
core.js + app.js). Streamlit's components.html renders an HTML *string* in a
sandboxed iframe, where relative <script src="..."> tags do not resolve — so we
inline the three engine scripts into the page at runtime and hand the whole
thing to the component. Single source of truth: edit index.html / *.js, not a
generated copy.

Run locally:   streamlit run streamlit_app.py
Deploy:        push this folder to GitHub, then point Streamlit Community Cloud
               (share.streamlit.io) at streamlit_app.py.
"""
from pathlib import Path
import streamlit as st

BASE = Path(__file__).resolve().parent


def build_page() -> str:
    html = (BASE / "index.html").read_text(encoding="utf-8")
    # Inline the engine so the sandboxed iframe can run it.
    for name in ("data.js", "core.js", "app.js"):
        js = (BASE / name).read_text(encoding="utf-8")
        tag = f'<script src="{name}"></script>'
        html = html.replace(tag, f"<script>\n{js}\n</script>")
    return html


def main() -> None:
    st.set_page_config(
        page_title="Participation Classifier — Clinical Report",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    # Strip Streamlit's default padding so the page fills the frame.
    st.markdown(
        "<style>.block-container{padding:0 !important;max-width:100% !important;}"
        "header[data-testid='stHeader']{display:none;}</style>",
        unsafe_allow_html=True,
    )
    st.components.v1.html(build_page(), height=2600, scrolling=True)


if __name__ == "__main__":
    main()
