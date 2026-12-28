import streamlit as st
from src.database.db import create_attendance_for_teacher_subject
import time
import pandas as pd


def show_attendance_result(df: pd.DataFrame, logs, teacher_id=None, subject_id=None):
    total = len(df)
    present = int((df['Status'].str.contains('Present')).sum())
    absent = total - present
    pct = round(present / total * 100) if total > 0 else 0

    # ── Summary metric cards ────────────────────────────────────────────────
    col_p, col_a, col_pct = st.columns(3)
    col_p.markdown(f"""
    <div style="background:rgba(34,197,94,0.12); border:1px solid rgba(34,197,94,0.3);
         border-radius:14px; padding:16px; text-align:center;">
        <div style="font-size:1.6rem; font-weight:800; color:#22C55E;">{present}</div>
        <div style="font-size:0.8rem; color:#86EFAC;">✅ Present</div>
    </div>""", unsafe_allow_html=True)

    col_a.markdown(f"""
    <div style="background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.3);
         border-radius:14px; padding:16px; text-align:center;">
        <div style="font-size:1.6rem; font-weight:800; color:#EF4444;">{absent}</div>
        <div style="font-size:0.8rem; color:#FCA5A5;">❌ Absent</div>
    </div>""", unsafe_allow_html=True)

    bar_color = "#22C55E" if pct >= 75 else ("#EAB308" if pct >= 50 else "#EF4444")
    col_pct.markdown(f"""
    <div style="background:rgba(129,140,248,0.12); border:1px solid rgba(129,140,248,0.3);
         border-radius:14px; padding:16px; text-align:center;">
        <div style="font-size:1.6rem; font-weight:800; color:{bar_color};">{pct}%</div>
        <div style="font-size:0.8rem; color:#A5B4FC;">📊 Rate</div>
    </div>""", unsafe_allow_html=True)

    st.space()
    st.info("🧑‍🏫 **Human-in-the-Loop Verification Required**: FaceVoxAI operates as an AI assistant. Please inspect and review all detection results below before confirming attendance.")


    # ── Color-coded table ───────────────────────────────────────────────────
    def _row_color(val):
        if 'Present' in str(val):
            return ['background-color: rgba(34,197,94,0.08); color:#86EFAC'] * len(val)
        elif 'Absent' in str(val):
            return ['background-color: rgba(239,68,68,0.08); color:#FCA5A5'] * len(val)
        return [''] * len(val)

    styled = df.style.apply(_row_color, axis=1)
    st.dataframe(styled, hide_index=True, width="stretch")

    st.space()
    col1, col2 = st.columns(2)

    with col1:
        if st.button('Discard', width='stretch', type='tertiary', icon=':material/delete:'):
            st.session_state.voice_attendance_results = None
            st.session_state.attendance_images = []
            st.rerun()

    with col2:
        if st.button('✅ Confirm & Save', width='stretch', type='primary'):
            if teacher_id is None or subject_id is None:
                st.error('Missing teacher or subject context. Attendance was not saved.')
                return
            try:
                saved = create_attendance_for_teacher_subject(teacher_id, subject_id, logs)
                if saved:
                    st.toast("✅ Attendance saved!", icon="🎉")
                    st.session_state.attendance_images = []
                    st.session_state.voice_attendance_results = None
                    time.sleep(0.8)
                    st.rerun()
                else:
                    st.error('Attendance could not be saved. Verify subject ownership and enrolled students.')
            except Exception:
                print("Attendance save error.")
                st.error('Sync failed. Please try again.')


@st.dialog("📋 Attendance Report", width="large")
def attendance_result_dialog(df, logs, teacher_id=None, subject_id=None):
    show_attendance_result(df, logs, teacher_id=teacher_id, subject_id=subject_id)
