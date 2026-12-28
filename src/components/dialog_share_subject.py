import html
import streamlit as st
import segno
import io


@st.dialog("Share Class Link", width="large")
def share_subject_dialog(subject_name, subject_code):
    safe_subject_name = html.escape(str(subject_name), quote=True)
    safe_subject_code = html.escape(str(subject_code), quote=True)

    # Auto-detect the running app's base URL
    try:
        base_url = st.context.url.split("?")[0].rstrip("/")
    except Exception:
        base_url = "http://localhost:8501"

    join_url = f"{base_url}/?join-code={subject_code}"

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, rgba(88,101,242,0.15), rgba(235,69,158,0.12));
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 16px;
            padding: 20px 24px;
            margin-bottom: 20px;
            text-align: center;
        ">
            <div style="font-size:0.85rem; color:#94A3B8; font-family:'Outfit',sans-serif; margin-bottom:6px;">
                Share this link so students can join
            </div>
            <div style="font-size:1.3rem; font-weight:700; color:#FFFFFF; font-family:'Outfit',sans-serif;">
                📚 {safe_subject_name}
            </div>
            <div style="
                display:inline-block;
                background:rgba(88,101,242,0.2);
                color:#818CF8;
                border:1px solid rgba(88,101,242,0.4);
                border-radius:8px;
                padding:3px 14px;
                font-size:0.9rem;
                font-weight:600;
                margin-top:8px;
                font-family:'Outfit',sans-serif;
            ">Code: {safe_subject_code}</div>
        </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown("#### 🔗 Join Link")
        st.code(join_url, language="text")

        st.markdown("#### 🔑 Subject Code")
        st.code(subject_code, language="text")

        st.info("📲 Share the link or code via WhatsApp, Email, or display the QR code in class.")

    with col2:
        st.markdown("#### 📷 Scan to Join")
        try:
            qr = segno.make(join_url, error="m")
            out = io.BytesIO()
            qr.save(out, kind="png", scale=10, border=2, dark="#5865F2", light="#0F1016")
            out.seek(0)
            st.image(out.getvalue(), caption="Scan with phone camera to join", use_container_width=True)
        except Exception as e:
            st.warning(f"QR generation failed: {e}")
            st.code(join_url, language="text")

    st.divider()
    if st.button("✅ Done", type="primary", width="stretch"):
        st.rerun()
