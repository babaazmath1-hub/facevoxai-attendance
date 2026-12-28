import streamlit as st


# ── Theme colour palettes ────────────────────────────────────────────────────
DARK_THEME = {
    "bg":          "#0F1016",
    "home_grad":   "linear-gradient(-45deg, #0C0D14, #0d0f2b, #130826, #0a0e1f)",
    "card_bg":     "rgba(22, 24, 36, 0.7)",
    "card_border": "rgba(255, 255, 255, 0.1)",
    "card_shadow": "rgba(88, 101, 242, 0.15)",
    "card_hover":  "rgba(88, 101, 242, 0.3)",
    "btn_tertiary":"#1A1D2B",
    "btn_border":  "rgba(255, 255, 255, 0.15)",
    "h1_color":    "#FFFFFF",
    "h2_color":    "#FFFFFF",
    "text_color":  "#F1F5F9",
}

LIGHT_THEME = {
    "bg":          "#F0F2F8",
    "home_grad":   "linear-gradient(-45deg, #dde3f5, #e8d8f5, #d8e8f5, #f0e0f8)",
    "card_bg":     "rgba(255, 255, 255, 0.85)",
    "card_border": "rgba(88, 101, 242, 0.18)",
    "card_shadow": "rgba(88, 101, 242, 0.10)",
    "card_hover":  "rgba(88, 101, 242, 0.20)",
    "btn_tertiary":"#E8EAF6",
    "btn_border":  "rgba(88, 101, 242, 0.25)",
    "h1_color":    "#1A1D2B",
    "h2_color":    "#1A1D2B",
    "text_color":  "#1E2030",
}


def _get_theme():
    """Return the active colour palette dict."""
    if st.session_state.get("theme") == "light":
        return LIGHT_THEME
    return DARK_THEME


def theme_toggle_fixed():
    """Injects a fixed-position floating toggle button at the top-right corner."""
    is_dark = st.session_state.get("theme", "dark") == "dark"
    next_theme = "light" if is_dark else "dark"
    icon       = "☀️"    if is_dark else "🌙"
    tip        = "Switch to Light Mode" if is_dark else "Switch to Dark Mode"

    bg   = "rgba(30,30,50,0.7)"  if is_dark else "rgba(255,255,255,0.75)"
    bord = "rgba(255,255,255,0.18)" if is_dark else "rgba(88,101,242,0.25)"

    st.markdown(f"""
        <style>
        .fv-theme-toggle {{
            position: fixed;
            top: 12px;
            right: 16px;
            z-index: 99999;
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 6px 14px;
            background: {bg};
            border: 1px solid {bord};
            border-radius: 999px;
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            cursor: pointer;
            text-decoration: none !important;
            font-size: 16px;
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            color: {'#F1F5F9' if is_dark else '#1A1D2B'};
            box-shadow: 0 2px 12px rgba(0,0,0,0.25);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            user-select: none;
        }}
        .fv-theme-toggle:hover {{
            transform: scale(1.07);
            box-shadow: 0 4px 20px rgba(88,101,242,0.35);
        }}
        </style>
        <a class="fv-theme-toggle" href="?theme={next_theme}" target="_self" title="{tip}">
            {icon}
        </a>
    """, unsafe_allow_html=True)


def style_background_home():
    t = _get_theme()
    st.markdown(f"""
        <style>
                @keyframes gradientShift {{
                    0%   {{ background-position: 0% 50%; }}
                    50%  {{ background-position: 100% 50%; }}
                    100% {{ background-position: 0% 50%; }}
                }}

                .stApp {{
                    background: {t['home_grad']} !important;
                    background-size: 400% 400% !important;
                    animation: gradientShift 12s ease infinite !important;
                    transition: background 0.4s ease !important;
                }}

                .stApp div[data-testid="stColumn"]{{
                    background: {t['card_bg']} !important;
                    backdrop-filter: blur(16px) !important;
                    -webkit-backdrop-filter: blur(16px) !important;
                    padding: 2.5rem !important;
                    border-radius: 2.5rem !important;
                    border: 1px solid {t['card_border']} !important;
                    box-shadow: 0 8px 32px {t['card_shadow']}, 0 0 0 1px rgba(255,255,255,0.05) !important;
                    transition: transform 0.3s ease, box-shadow 0.3s ease !important;
                }}

                .stApp div[data-testid="stColumn"]:hover {{
                    transform: translateY(-4px) !important;
                    box-shadow: 0 16px 48px {t['card_hover']}, 0 0 0 1px rgba(255,255,255,0.1) !important;
                }}
        </style>
        """, unsafe_allow_html=True)


def style_background_dashboard():
    t = _get_theme()
    st.markdown(f"""
        <style>
                .stApp {{
                    background: {t['bg']} !important;
                    transition: background 0.4s ease !important;
                }}
        </style>
        """, unsafe_allow_html=True)


def style_base_layout():
    t = _get_theme()
    st.markdown(f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@100..900&display=swap');

            #MainMenu, footer, header {{
                visibility: hidden;
            }}

            .block-container {{
                padding-top:1.5rem !important;
            }}

            h1 {{
                font-family: 'Climate Crisis', sans-serif !important;
                font-size: 3.5rem !important;
                line-height: 1.1 !important;
                margin-bottom: 0rem !important;
                color: {t['h1_color']} !important;
                transition: color 0.3s ease !important;
            }}

            h2 {{
                font-family: 'Climate Crisis', sans-serif !important;
                font-size: 2rem !important;
                line-height: 0.9 !important;
                margin-bottom: 0rem !important;
                color: {t['h2_color']} !important;
                transition: color 0.3s ease !important;
            }}

            h3, h4, p {{
                font-family: 'Outfit', sans-serif;
                color: {t['text_color']} !important;
                transition: color 0.3s ease !important;
            }}

            button {{
                border-radius: 1.5rem !important;
                background-color: #5865F2 !important;
                color: white !important;
                padding: 10px 20px !important;
                border: none !important;
                transition: transform 0.25s ease-in-out !important;
            }}

            button[kind="secondary"] {{
                border-radius: 1.5rem !important;
                background-color: #EB459E !important;
                color: white !important;
                padding: 10px 20px !important;
                border: none !important;
                transition: transform 0.25s ease-in-out !important;
            }}

            button[kind="tertiary"] {{
                border-radius: 1.5rem !important;
                background-color: {t['btn_tertiary']} !important;
                color: {t['text_color']} !important;
                padding: 10px 20px !important;
                border: 1px solid {t['btn_border']} !important;
                transition: transform 0.25s ease-in-out !important;
            }}

            button:hover {{
                transform: scale(1.05);
            }}
        </style>
        """, unsafe_allow_html=True)