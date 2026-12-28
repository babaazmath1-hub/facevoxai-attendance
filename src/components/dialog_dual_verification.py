import streamlit as st
import numpy as np
import pandas as pd
from PIL import Image
from datetime import datetime

from src.pipelines.face_pipeline import predict_attendance
from src.pipelines.voice_pipeline import process_bulk_audio
from src.database.db import (
    create_attendance_for_teacher_subject,
    get_enrolled_students_for_teacher_subject,
)


VOICE_THRESHOLD = 0.72


def _metric_card(col, icon, label, value, color):
    col.markdown(f"""
    <div style="
        background: linear-gradient(135deg, rgba(22,24,36,0.95), rgba(15,16,22,0.98));
        border: 1px solid {color}33;
        border-top: 3px solid {color};
        border-radius: 16px;
        padding: 18px 14px;
        text-align: center;
        box-shadow: 0 4px 20px {color}22;
        margin-bottom: 8px;
    ">
        <div style="font-size:1.5rem; margin-bottom:4px;">{icon}</div>
        <div style="font-size:1.8rem; font-weight:800; color:{color}; font-family:'Outfit',sans-serif; line-height:1;">{value}</div>
        <div style="font-size:0.8rem; color:#94A3B8; margin-top:4px;">{label}</div>
    </div>""", unsafe_allow_html=True)


@st.dialog('🔐 Dual Face + Voice Verification', width='large')
def dual_verification_dialog(selected_subject_id, teacher_id=None):
    st.markdown("""
        <p style="color:#94A3B8; font-size:0.95rem; margin-bottom:0;">
            Students must pass <b style="color:#F1F5F9;">both face recognition and voice matching</b>
            to be marked <span style="color:#22C55E;">✅ Present</span>.
            Students matching only one are flagged as <span style="color:#EAB308;">⚠️ Partial</span>.
        </p>
    """, unsafe_allow_html=True)

    st.divider()

    # ── Step 1: Classroom Photo ───────────────────────────────────────────────
    st.markdown("### 📷 Step 1 — Classroom Photo")
    class_photo = None
    tab_cam, tab_up = st.tabs(["📷 Use Camera", "📂 Upload Image"])
    with tab_cam:
        cam = st.camera_input("Capture classroom photo", key="dual_cam_input")
        if cam:
            class_photo = cam
    with tab_up:
        up = st.file_uploader(
            "Upload classroom photo", type=["jpg", "jpeg", "png"], key="dual_upload_input"
        )
        if up:
            class_photo = up

    st.divider()

    # ── Step 2: Classroom Audio ───────────────────────────────────────────────
    st.markdown("### 🎙️ Step 2 — Classroom Audio")
    st.caption("Record students saying 'I am present' — the AI isolates each voice automatically.")
    audio_data = st.audio_input("🎤 Record classroom audio", key="dual_audio_input")

    st.divider()

    both_ready = class_photo is not None and audio_data is not None

    if not both_ready:
        missing = []
        if class_photo is None:
            missing.append("classroom photo")
        if audio_data is None:
            missing.append("classroom audio")
        st.info(f"⬆️ Still needed: **{' and '.join(missing)}**")

    if st.button(
        "🔐 Run Dual Verification",
        type="primary",
        width="stretch",
        disabled=not both_ready,
        key="dual_run_btn"
    ):
        with st.spinner("Running Face + Voice cross-analysis — please wait..."):

            if teacher_id is None:
                st.error("Missing teacher context. Please log in again.")
                return

            # Fetch only enrolled students for a subject owned by this teacher
            enrolled_students = get_enrolled_students_for_teacher_subject(
                teacher_id,
                selected_subject_id,
                include_face=True,
                include_voice=True,
            )

            if not enrolled_students:
                st.warning("⚠️ No students enrolled in this subject.")
                return

            # ── Face Analysis (scoped strictly to enrolled students) ──────
            img_np = np.array(Image.open(class_photo).convert("RGB"))
            face_detected, _, _ = predict_attendance(img_np, candidates=enrolled_students)
            face_ids = set(int(k) for k in face_detected.keys() if str(k).isdigit())

            # ── Voice Analysis ────────────────────────────────────────────
            candidates = {
                s["students"]["student_id"]: s["students"]["voice_embedding"]
                for s in enrolled_students
                if s.get("students") and s["students"].get("voice_embedding")
            }
            audio_bytes = audio_data.read()
            voice_scores = (
                process_bulk_audio(audio_bytes, candidates, threshold=VOICE_THRESHOLD)
                if candidates
                else {}
            )
            voice_ids = {
                sid for sid, score in voice_scores.items()
                if score >= VOICE_THRESHOLD
            }

            # ── Fusion ────────────────────────────────────────────────────
            results, logs = [], []
            current_ts = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

            for node in enrolled_students:
                if not node.get("students"):
                    continue
                student  = node["students"]
                sid      = student["student_id"]
                reg_disp = f"Reg: {student.get('register_number')}" if student.get('register_number') else f"#{sid}"
                name     = f"{student['name']} ({reg_disp})"

                face_ok  = sid in face_ids
                has_vp   = bool(student.get("voice_embedding"))
                voice_ok = sid in voice_ids

                if face_ok and voice_ok:
                    status     = "✅ Present"
                    is_present = True
                elif face_ok and not has_vp:
                    status     = "🟡 Face ✅ | No Voice Profile"
                    is_present = False
                elif face_ok or voice_ok:
                    status     = "⚠️ Partial (1/2 matched)"
                    is_present = False
                else:
                    status     = "❌ Absent"
                    is_present = False

                results.append({
                    "Name":   name,
                    "Face":   "✅" if face_ok  else "❌",
                    "Voice":  "✅" if voice_ok else ("—" if not has_vp else "❌"),
                    "Status": status,
                })
                logs.append({
                    "student_id": sid,
                    "subject_id": selected_subject_id,
                    "timestamp":  current_ts,
                    "is_present": is_present,
                })

            st.session_state.dual_results = (pd.DataFrame(results), logs)

    # ── Results Panel ─────────────────────────────────────────────────────────
    if st.session_state.get("dual_results"):
        df, logs = st.session_state.dual_results
        st.divider()

        total   = len(df)
        present = int(df["Status"].str.contains("Present").sum())
        partial = int(df["Status"].str.contains("Partial|No Voice").sum())
        absent  = total - present - partial

        c1, c2, c3 = st.columns(3)
        _metric_card(c1, "✅", "Dual-Verified Present", present, "#22C55E")
        _metric_card(c2, "⚠️", "Partial Match",         partial, "#EAB308")
        _metric_card(c3, "❌", "Absent",                 absent,  "#EF4444")

        st.space()

        def _row_color(row):
            if "Present" in str(row["Status"]):
                return ["background-color:rgba(34,197,94,0.08);color:#86EFAC"] * len(row)
            elif "Partial" in str(row["Status"]) or "No Voice" in str(row["Status"]):
                return ["background-color:rgba(234,179,8,0.08);color:#FDE68A"] * len(row)
            elif "Absent" in str(row["Status"]):
                return ["background-color:rgba(239,68,68,0.08);color:#FCA5A5"] * len(row)
            return [""] * len(row)

        styled = df.style.apply(_row_color, axis=1)
        st.dataframe(styled, hide_index=True, width="stretch")

        st.space()
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗑️ Discard", type="tertiary", width="stretch", key="dual_discard"):
                st.session_state.dual_results = None
                st.rerun()
        with col2:
            if st.button("✅ Confirm & Save", type="primary", width="stretch", key="dual_confirm"):
                if teacher_id is None:
                    st.error("Missing teacher context. Attendance was not saved.")
                    return
                try:
                    saved = create_attendance_for_teacher_subject(teacher_id, selected_subject_id, logs)
                    if saved:
                        st.toast("✅ Dual-verified attendance saved!", icon="🔐")
                        st.session_state.dual_results = None
                        st.rerun()
                    else:
                        st.error("Attendance could not be saved. Verify subject ownership and enrolled students.")
                except Exception:
                    st.error("Save failed. Please try again.")
