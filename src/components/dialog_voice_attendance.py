import streamlit as st
import pandas as pd
from datetime import datetime

from src.pipelines.voice_pipeline import process_bulk_audio
from src.database.db import get_enrolled_students_for_teacher_subject
from src.components.dialog_attendance_results import show_attendance_result


@st.dialog('🎙️ Voice Attendance', width='large')
def voice_attendance_dialog(selected_subject_id, teacher_id=None):
    st.markdown("""
        <p style="color:#94A3B8; font-size:0.95rem; margin-bottom:4px;">
            Record the classroom audio of students saying <b style="color:#F1F5F9">"I am present"</b>.
            The AI will identify each voice and mark attendance automatically.
        </p>
    """, unsafe_allow_html=True)

    st.divider()

    # Fix #1 — always render the audio widget first
    audio_data = st.audio_input("🎤 Record classroom audio")

    st.space()

    # Fix #1 — guard: disable button and show warning if no audio recorded yet
    if not audio_data:
        st.info("⬆️ Please record audio above before analyzing.")

    analyze_clicked = st.button(
        'Analyze Audio',
        width='stretch',
        type='primary',
        icon=':material/graphic_eq:',
        disabled=(audio_data is None)   # Fix #1 — prevent click before recording
    )

    if analyze_clicked and audio_data:
        with st.spinner('🔍 Processing voice data — this may take a few seconds...'):

            if teacher_id is None:
                st.error('Missing teacher context. Please log in again.')
                return

            # Fetch only enrolled students' voice embeddings for a subject owned by this teacher
            enrolled_students = get_enrolled_students_for_teacher_subject(
                teacher_id,
                selected_subject_id,
                include_face=False,
                include_voice=True,
            )

            if not enrolled_students:
                st.warning('⚠️ No students are enrolled in this subject.')
                return

            # Build voice candidates dict (only students who have voice profiles)
            candidates_dict = {
                s['students']['student_id']: s['students']['voice_embedding']
                for s in enrolled_students
                if s.get('students') and s['students'].get('voice_embedding')
            }

            if not candidates_dict:
                st.error('❌ No enrolled students have voice profiles registered. Students must enroll their voice during registration.')
                return

            enrolled_with_voice = len(candidates_dict)
            total_enrolled = len(enrolled_students)
            if enrolled_with_voice < total_enrolled:
                st.warning(f"⚠️ {total_enrolled - enrolled_with_voice} out of {total_enrolled} students have no voice profile and will be marked absent.")

            # Fix #1 — safe read of audio bytes
            audio_bytes = audio_data.read()
            if not audio_bytes:
                st.error("❌ Audio data is empty. Please try recording again.")
                return

            # Run voice identification
            threshold = 0.72
            detected_scores = process_bulk_audio(audio_bytes, candidates_dict, threshold=threshold)
            matched_count = sum(1 for score in detected_scores.values() if score >= threshold)

            if matched_count > 0:
                st.success(f"✅ Recognized {matched_count} student(s) by voice.")
            else:
                st.warning("⚠️ No matching voice recognized. See similarity scores below.")

            # Build results table
            results, attendance_to_log = [], []
            current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

            for node in enrolled_students:
                if not node.get('students'):
                    continue
                student = node['students']
                sid = student['student_id']
                score = detected_scores.get(sid, 0.0)
                is_present = score >= threshold
                confidence = f"{score:.1%}"

                reg_disp = f"Reg: {student.get('register_number')}" if student.get('register_number') else f"#{sid}"
                results.append({
                    "Name": f"{student['name']} ({reg_disp})",
                    "ID": student.get('register_number') or sid,
                    "Similarity": confidence,
                    "Status": "✅ Present" if is_present else "❌ Absent"
                })


                attendance_to_log.append({
                    'student_id': sid,
                    'subject_id': selected_subject_id,
                    'timestamp': current_timestamp,
                    'is_present': bool(is_present)
                })

            st.session_state.voice_attendance_results = (pd.DataFrame(results), attendance_to_log)

    # Show results if available
    if st.session_state.get('voice_attendance_results'):
        st.divider()
        df_results, logs = st.session_state.voice_attendance_results
        show_attendance_result(df_results, logs, teacher_id=teacher_id, subject_id=selected_subject_id)
