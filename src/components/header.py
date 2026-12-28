import streamlit as st
from src.assets.image_helper import get_logo_b64


def theme_toggle():
    """Renders a ☀️ / 🌙 icon button that flips the active theme."""
    is_dark = st.session_state.get("theme", "dark") == "dark"
    icon  = "☀️" if is_dark else "🌙"
    label = "Switch to Light Mode" if is_dark else "Switch to Dark Mode"
    if st.button(icon, help=label, key="theme_toggle_btn", type="tertiary"):
        st.session_state["theme"] = "light" if is_dark else "dark"
        st.rerun()


def header_home():
    logo_b64  = get_logo_b64()
    st.markdown(f"""
        <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; margin-bottom:20px; margin-top:10px">
            <img src='{logo_b64}' style='height:190px; border-radius:20px; box-shadow: 0 6px 24px rgba(0,0,0,0.5);' />
        </div>   
                
                """, unsafe_allow_html=True)


def header_dashboard():
    logo_b64  = get_logo_b64()
    st.markdown(f"""
        <div style="display:flex; align-items:center; justify-content:center; margin-bottom:10px;">
            <img src='{logo_b64}' style='height:90px; border-radius:14px;' />
        </div>   
                
                """, unsafe_allow_html=True)

