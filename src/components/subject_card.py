import html
import streamlit as st


def subject_card(name, code, section, stats=None, attendance_pct=None, footer_callback=None):
    """
    Renders a premium glassmorphism subject card.
    attendance_pct: float 0-100 or None
    """
    safe_name = html.escape(str(name), quote=True)
    safe_code = html.escape(str(code), quote=True)
    safe_section = html.escape(str(section), quote=True)

    # Determine progress bar color
    if attendance_pct is not None:
        if attendance_pct >= 75:
            bar_color = "#22C55E"   # green
            pct_color = "#86EFAC"
        elif attendance_pct >= 50:
            bar_color = "#EAB308"   # yellow
            pct_color = "#FDE047"
        else:
            bar_color = "#EF4444"   # red
            pct_color = "#FCA5A5"
        pct_int = int(attendance_pct)
        progress_html = f"""
        <div style="margin-top:14px;">
            <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                <span style="font-size:0.78rem; color:#94A3B8; font-family:'Outfit',sans-serif;">Attendance Rate</span>
                <span style="font-size:0.78rem; font-weight:700; color:{pct_color}; font-family:'Outfit',sans-serif;">{pct_int}%</span>
            </div>
            <div style="background:rgba(255,255,255,0.08); border-radius:99px; height:7px; overflow:hidden;">
                <div style="width:{pct_int}%; background:linear-gradient(90deg, {bar_color}, {bar_color}cc); height:100%; border-radius:99px; transition:width 0.6s ease;"></div>
            </div>
        </div>
        """
    else:
        progress_html = ""

    html_content = f"""
        <div style="
            background: linear-gradient(135deg, rgba(22,24,36,0.95), rgba(15,16,22,0.98));
            border-left: 5px solid #EB459E;
            padding: 22px 24px;
            border-radius: 20px;
            border: 1px solid rgba(255,255,255,0.09);
            margin-bottom: 18px;
            box-shadow: 0 4px 24px rgba(0,0,0,0.4), 0 1px 0 rgba(255,255,255,0.05) inset;
            backdrop-filter: blur(12px);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
        ">
        <h3 style="margin:0 0 6px 0; color:#FFFFFF; font-size:1.3rem; font-family:'Outfit',sans-serif; font-weight:700; letter-spacing:-0.01em;">{safe_name}</h3>
        <p style="color:#94A3B8; margin:0 0 12px 0; font-size:0.9rem; font-family:'Outfit',sans-serif;">
            <span style="background:rgba(88,101,242,0.18); color:#818CF8; padding:2px 9px; border-radius:6px; font-weight:600; margin-right:8px;">{safe_code}</span>
            Section: <b style="color:#CBD5E1;">{safe_section}</b>
        </p>
        """

    if stats:
        html_content += '<div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:4px;">'
        for icon, label, value in stats:
            safe_icon = html.escape(str(icon), quote=True)
            safe_label = html.escape(str(label), quote=True)
            safe_value = html.escape(str(value), quote=True)
            html_content += f"""
            <div style="
                background:rgba(235,69,158,0.1);
                border:1px solid rgba(235,69,158,0.2);
                color:#F1F5F9;
                padding:5px 13px;
                border-radius:99px;
                font-size:0.85rem;
                font-family:'Outfit',sans-serif;
            ">{safe_icon} <b>{safe_value}</b> {safe_label}</div>"""
        html_content += "</div>"

    html_content += progress_html
    html_content += "</div>"

    st.markdown(html_content, unsafe_allow_html=True)

    if footer_callback:
        footer_callback()
