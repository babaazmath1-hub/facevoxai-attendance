import html
import streamlit as st

from src.ui.base_layout import style_background_dashboard, style_base_layout

from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from PIL import Image
import numpy as np
from src.pipelines.face_pipeline import verify_student_face_1to1, get_face_embeddings, train_classifier
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import (
    get_student_profile,
    is_valid_register_number,
    sanitize_student_session,
    create_student,
    get_student_subjects,
    get_student_attendance,
    unenroll_student_to_subject,
    update_student_voice,
    update_student_face,
)
import time
from datetime import datetime, date, timedelta

from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card


# ─── Attendance Heatmap Calendar ─────────────────────────────────────────────
def render_heatmap_calendar(logs, subject_filter=None):
    """Render a GitHub-style attendance heatmap for the last 3 months."""

    # Build date → {attended, total} map
    date_map = {}
    for log in logs:
        if subject_filter and log.get('subject_id') != subject_filter:
            continue
        ts = log.get('timestamp')
        if not ts:
            continue
        try:
            d = datetime.fromisoformat(ts).date()
        except Exception:
            continue
        if d not in date_map:
            date_map[d] = {'attended': 0, 'total': 0}
        date_map[d]['total'] += 1
        if log.get('is_present'):
            date_map[d]['attended'] += 1

    # Rolling 13 weeks (91 days) ending today
    today  = date.today()
    start  = today - timedelta(days=90)
    # Align start to Monday
    start -= timedelta(days=start.weekday())

    # Collect weeks
    weeks = []
    cur   = start
    while cur <= today + timedelta(days=6):
        week = []
        for _ in range(7):
            week.append(cur)
            cur += timedelta(days=1)
        weeks.append(week)

    def _day_color(d):
        if d > today:
            return '#1a1b2e', ''
        info = date_map.get(d)
        if not info or info['total'] == 0:
            return '#1e2130', f'{d.strftime("%b %d")}\nNo class'
        pct = info['attended'] / info['total']
        if pct >= 0.75:
            c = '#22C55E'
        elif pct >= 0.5:
            c = '#EAB308'
        else:
            c = '#EF4444'
        return c, f'{d.strftime("%b %d")}\n{info["attended"]}/{info["total"]} classes ({pct:.0%})'

    # Month labels
    months_seen = {}
    for w_idx, week in enumerate(weeks):
        for d in week:
            m = d.strftime('%b')
            if m not in months_seen:
                months_seen[m] = w_idx

    # Build HTML
    cell_size = 14
    gap       = 3

    month_header = '<div style="display:flex; gap:{}px; margin-bottom:4px; margin-left:26px;">'.format(gap)
    last_w = 0
    for m, w_idx in months_seen.items():
        spacer = (w_idx - last_w) * (cell_size + gap)
        safe_m = html.escape(str(m), quote=True)
        month_header += f'<div style="min-width:{spacer}px;"></div><div style="font-size:0.7rem;color:#64748B;font-family:Outfit,sans-serif;">{safe_m}</div>'
        last_w = w_idx
    month_header += '</div>'

    # Day labels (Mon-Sun)
    day_labels = '<div style="display:flex;flex-direction:column;gap:{gap}px;margin-right:{gap}px;">'.format(gap=gap)
    for d_name in ['M', '', 'W', '', 'F', '', 'S']:
        day_labels += f'<div style="height:{cell_size}px;font-size:0.62rem;color:#475569;line-height:{cell_size}px;font-family:Outfit,sans-serif;">{d_name}</div>'
    day_labels += '</div>'

    grid = '<div style="display:flex; gap:{}px;">'.format(gap)
    for week in weeks:
        grid += '<div style="display:flex;flex-direction:column;gap:{}px;">'.format(gap)
        for d in week:
            color, tip = _day_color(d)
            safe_tip = html.escape(str(tip), quote=True)
            grid += (
                f'<div title="{safe_tip}" style="'
                f'width:{cell_size}px;height:{cell_size}px;'
                f'background:{color};border-radius:3px;cursor:default;"></div>'
            )
        grid += '</div>'
    grid += '</div>'

    legend_items = [
        ('#1e2130', 'No class'),
        ('#22C55E', '≥75% attended'),
        ('#EAB308', '≥50%'),
        ('#EF4444', '<50%'),
    ]
    legend = '<div style="display:flex;gap:14px;align-items:center;margin-top:10px;">'
    for c, lbl in legend_items:
        legend += (
            f'<div style="display:flex;align-items:center;gap:5px;">'
            f'<div style="width:12px;height:12px;background:{c};border-radius:2px;"></div>'
            f'<span style="font-size:0.72rem;color:#64748B;font-family:Outfit,sans-serif;">{lbl}</span>'
            f'</div>'
        )
    legend += '</div>'

    html = f"""
    <div style="
        background:rgba(15,16,22,0.7);
        border:1px solid rgba(255,255,255,0.07);
        border-radius:16px;
        padding:20px 24px;
        display:inline-block;
    ">
        {month_header}
        <div style="display:flex;">
            {day_labels}
            {grid}
        </div>
        {legend}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def student_dashboard():
    student_data = st.session_state.student_data
    student_id = student_data['student_id']
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        reg_disp = f"Reg No: {student_data.get('register_number')}" if student_data.get('register_number') else f"ID #{student_data['student_id']}"
        st.subheader(f"Welcome, {student_data['name']} — {reg_disp}")
        if st.button("Logout", type='secondary', key='student_dash_logout_btn', shortcut="control+backspace"):

            for key in ['is_logged_in', 'user_role', 'student_data']:
                st.session_state.pop(key, None)
            st.rerun()


    st.space()

    c1, c2 =st.columns(2)
    with c1:
        st.header('Your Enrolled Subjects')
    with c2:
        if st.button('Enroll in Subject', type='primary', width='stretch'):
            enroll_dialog()


    st.divider()


    with st.spinner('Loading your enrolled subjects..'):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    stats_map = {}

    for log in logs:
        sid = log['subject_id']

        if sid not in stats_map:
            stats_map[sid] = {"total":0, "attended": 0}

        stats_map[sid]['total'] +=1

        if log.get('is_present'):
            stats_map[sid]['attended'] += 1


    cols = st.columns(2)
    for i, sub_node in enumerate(subjects):
        sub = sub_node['subjects']
        sid = sub['subject_id']

        stats = stats_map.get(sid, {"total": 0, "attended": 0})
        total = stats['total']
        attended = stats['attended']
        attendance_pct = (attended / total * 100) if total > 0 else None

        def unenroll_button(sid=sid, sub=sub):
                if st.button("Unenroll from this course", type='tertiary', width='stretch', icon=':material/delete_forever:', key=f"unenroll_{sid}"):
                    unenroll_student_to_subject(student_id, sid)
                    st.toast(f"Unenrolled from {sub['name']} successfully!")
                    st.rerun()

        with cols[i % 2]:

            subject_card(
                name = sub['name'],
                code = sub['subject_code'],
                section = sub['section'],
                stats = [
                    ('📅', 'Total', total),
                    ('✅', 'Attended', attended),
                ],
                attendance_pct=attendance_pct,
                footer_callback=unenroll_button
            )
            
    # ── Face Profile Settings ──
    has_face = bool(student_data.get('has_face'))
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    with st.expander("📷 Face Profile Settings & Re-Enrollment", expanded=not has_face):
        if has_face:
            st.success("✅ Face profile is registered. You can use FaceID login and face-based attendance!")
            st.info("🔄 Face Re-Enrollment: Capture a new photo below if your recognition accuracy degrades or lighting conditions change.")
            if st.button("🗑️ Deregister Face Profile", type="secondary", key="dashboard_deregister_face_btn", width="stretch"):
                with st.spinner("Deleting face profile..."):
                    res = update_student_face(student_id, None)
                    if res:
                        st.session_state.student_data['has_face'] = False
                        train_classifier()
                        st.toast("🗑️ Face profile deleted successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Failed to delete face profile. Please try again.")
            st.markdown("<hr style='margin:15px 0; border:0; border-top:1px solid rgba(255,255,255,0.08);'>", unsafe_allow_html=True)
        else:
            st.warning("⚠️ No face profile registered. Please capture your face below to enable FaceID and face-based attendance.")
            
        dashboard_tab_cam, dashboard_tab_file = st.tabs(["📷 Use Camera", "📂 Upload Image"])
        face_photo = None
        with dashboard_tab_cam:
            photo_cam = st.camera_input("📷 Position your face in the center to sync/re-enroll face profile", key="dashboard_face_photo_cam")
            if photo_cam:
                face_photo = photo_cam
        with dashboard_tab_file:
            photo_file = st.file_uploader("📂 Upload an image containing your face to update profile", type=["jpg", "jpeg", "png"], key="dashboard_face_photo_file")
            if photo_file:
                face_photo = photo_file
        
        if st.button("Sync / Re-Enroll Face Profile", type="primary", key="dashboard_face_btn", width="stretch", disabled=(face_photo is None)):
            with st.spinner("Assessing image quality, liveness, and syncing facial features..."):
                from src.pipelines.face_pipeline import get_face_embeddings_detailed
                try:
                    face_photo.seek(0)
                except Exception:
                    pass
                img = np.array(Image.open(face_photo).convert("RGB"))
                detailed = get_face_embeddings_detailed(img, enforce_quality=False, check_liveness=True)
                
                if detailed:
                    face_item = detailed[0]
                    qual = face_item["quality"]
                    live = face_item["liveness"]

                    if not live["is_live"]:
                        st.error(f"❌ Re-enrollment Rejected: Anti-Spoofing check failed ({', '.join(live['spoof_reasons'])})")
                    elif not qual["is_pass"]:
                        st.error(f"❌ Low Quality Image: {', '.join(qual['reasons'])}")
                    else:
                        face_emb = [float(x) for x in face_item["encoding"]]
                        res = update_student_face(student_id, face_emb)
                        if res:
                            st.session_state.student_data['has_face'] = True
                            train_classifier()
                            st.toast(f"✅ Profile Synced! Quality Score: {int(qual['score']*100)}% | Liveness Verified 🔐")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Failed to sync face profile with database.")
                else:
                    st.error("Could not detect face. Try aligning your face properly in the camera.")

    # ── Voice Profile Settings ──
    has_voice = bool(student_data.get('has_voice'))
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    with st.expander("🎙️ Voice Profile Settings & Re-Enrollment", expanded=not has_voice):
        if has_voice:
            st.success("✅ Voice profile is registered. You can use voice-based attendance!")
            st.info("🔄 Voice Re-Enrollment: Re-record your voice phrase below if your background environment changes.")
            
            # Deregister Button
            if st.button("🗑️ Deregister Voice Profile", type="secondary", key="dashboard_deregister_voice_btn", width="stretch"):
                with st.spinner("Deleting voice profile..."):
                    res = update_student_voice(student_id, None)
                    if res:
                        st.session_state.student_data['has_voice'] = False
                        st.toast("🗑️ Voice profile deleted successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Failed to delete voice profile. Please try again.")
            st.markdown("<hr style='margin:15px 0; border:0; border-top:1px solid rgba(255,255,255,0.08);'>", unsafe_allow_html=True)
        else:
            st.warning("⚠️ No voice profile registered. Please record your voice below to enable voice-based attendance.")
            
        audio_data = st.audio_input("Record a short phrase (e.g. 'Hello, this is my voice. Speak something for 10-15 seconds')", key="dashboard_voice_audio")
        
        if st.button("Sync / Re-Enroll Voice Profile", type="primary", key="dashboard_voice_btn", width="stretch", disabled=(audio_data is None)):
            with st.spinner("Processing voice features and quality check..."):
                try:
                    audio_data.seek(0)
                except Exception:
                    pass
                raw_voice_bytes = audio_data.read()
                voice_emb = get_voice_embedding(raw_voice_bytes) if raw_voice_bytes else None
                if voice_emb:
                    voice_emb = [float(x) for x in voice_emb]
                    res = update_student_voice(student_id, voice_emb)
                    if res:
                        st.session_state.student_data['has_voice'] = True
                        st.toast("✅ Voice profile synced successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Failed to sync voice profile with database.")
                else:
                    st.error("Could not extract voice features. Ensure speaking clearly for at least 2 seconds.")

    # ── Attendance Heatmap Calendar ──
    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
    with st.expander("📅 Attendance Heatmap Calendar", expanded=True):
        if not logs:
            st.info("No attendance records yet. Your calendar will populate after your first class.")
        else:
            # Subject filter
            subject_options = {"All Subjects": None}
            for log in logs:
                sub = log.get('subjects', {})
                if sub:
                    label = f"{sub.get('name', 'Unknown')} ({sub.get('subject_code', '')})"
                    subject_options[label] = log.get('subject_id')

            selected_label = st.selectbox(
                "Filter by subject",
                list(subject_options.keys()),
                key="heatmap_subject_filter"
            )
            subject_filter_id = subject_options[selected_label]

            render_heatmap_calendar(logs, subject_filter=subject_filter_id)

            # Quick stats
            filtered_logs = [
                l for l in logs
                if subject_filter_id is None or l.get('subject_id') == subject_filter_id
            ]
            if filtered_logs:
                total_classes  = len(filtered_logs)
                attended       = sum(1 for l in filtered_logs if l.get('is_present'))
                overall_pct    = round(attended / total_classes * 100) if total_classes > 0 else 0
                color = "#22C55E" if overall_pct >= 75 else ("#EAB308" if overall_pct >= 50 else "#EF4444")
                st.markdown(
                    f"<div style='margin-top:12px;font-family:Outfit,sans-serif;'>"
                    f"Overall attendance: <span style='color:{color};font-weight:700;font-size:1.1rem;'>{overall_pct}%</span>"
                    f" &nbsp;({attended}/{total_classes} classes)"
                    f"</div>",
                    unsafe_allow_html=True
                )

    footer_dashboard()


def student_screen():


    style_background_dashboard()
    style_base_layout()


    if "student_data" in st.session_state:
        student_dashboard()
        return
    
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type='secondary', key='student_login_back_btn', shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.rerun()

    st.header('Login using FaceID', text_alignment='center')
    st.markdown("""
        <style>
        div[data-testid="stCameraInput"] > div {
            border: 3px solid #00E5FF !important;
            border-radius: 18px !important;
            box-shadow: 0 0 18px rgba(0,229,255,0.35), 0 0 40px rgba(0,229,255,0.15) !important;
            animation: cameraGlow 2.5s ease-in-out infinite alternate !important;
        }
        @keyframes cameraGlow {
            from { box-shadow: 0 0 12px rgba(0,229,255,0.3), 0 0 30px rgba(0,229,255,0.1); }
            to   { box-shadow: 0 0 28px rgba(0,229,255,0.6), 0 0 60px rgba(0,229,255,0.25); }
        }
        </style>
    """, unsafe_allow_html=True)
    st.space()
    st.space()

    show_registration = False

    login_reg_raw = st.text_input(
        "Register Number * (required for 1:1 FaceID verification)",
        placeholder="E.g. 21B91A0501",
        key="student_login_reg_number",
    )
    login_reg_number = login_reg_raw.strip() if isinstance(login_reg_raw, str) else ""
    reg_valid = is_valid_register_number(login_reg_number)

    photo_source = None
    if not login_reg_number:
        st.info("🔒 Enter your Register Number above to enable FaceID login (strict 1:1 verification).")
    elif not reg_valid:
        st.error("Invalid Register Number format. Use 2–50 letters/digits (allowed symbols: . _ / -).")
    else:
        login_tab_cam, login_tab_file = st.tabs(["📷 Use Camera", "📂 Upload Image"])
        with login_tab_cam:
            photo_cam = st.camera_input("📷 Position your face in the center", key="student_login_cam")
            if photo_cam:
                photo_source = photo_cam
        with login_tab_file:
            photo_file = st.file_uploader("📂 Upload an image containing your face for login", type=["jpg", "jpeg", "png"], key="student_login_file")
            if photo_file:
                photo_source = photo_file

    if photo_source and reg_valid:
        try:
            photo_source.seek(0)
        except Exception:
            pass
        img = np.array(Image.open(photo_source).convert("RGB"))

        with st.spinner('Verifying your face (1:1 match)..'):
            matched, student_id, num_faces, reason = verify_student_face_1to1(img, login_reg_number)

            if reason == "invalid_register_number":
                st.error("Please enter a valid Register Number before scanning your face.")
            elif reason == "student_not_found":
                st.warning("⚠️ No face profile found for that Register Number. Register below if you are a new student.")
                show_registration = True
            elif reason == "no_face_detected" or num_faces == 0:
                st.warning('⚠️ Face features could not be detected. Adjust your position and lighting, then try again.')
            elif reason == "multiple_faces" or num_faces > 1:
                st.warning('⚠️ Multiple faces found! Please ensure only one person is in frame.')
            elif matched and student_id is not None:
                student = get_student_profile(student_id)
                if student:
                    st.session_state.is_logged_in = True
                    st.session_state.user_role = 'student'
                    st.session_state.student_data = student
                    reg_disp = f"Reg No: {student.get('register_number')}" if student.get('register_number') else f"ID #{student['student_id']}"
                    st.toast(f"Welcome Back {student['name']} ({reg_disp})")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("Could not load your student profile. Please try again.")
            else:
                st.error('❌ Face verification failed for this Register Number.')

    if not show_registration:
        show_registration = st.checkbox("New student? Register a new profile", value=False, key="toggle_student_register")

    if show_registration:
        with st.container(border=True):
            st.header('Register new Profile')
            col_n1, col_n2 = st.columns(2)
            with col_n1:
                new_name = st.text_input("Enter your full name", placeholder='E.g. Muzamil Shaik', key='input_student_full_name')
            with col_n2:
                reg_num = st.text_input("Enter your Register Number / Roll No *", value=login_reg_number if reg_valid else "", placeholder='E.g. 21B91A0501 or 2101001', key='input_student_reg_number')

            reg_photo_source = photo_source
            if reg_photo_source is None:
                reg_tab_cam, reg_tab_file = st.tabs(["📷 Capture Face", "📂 Upload Face Photo"])
                with reg_tab_cam:
                    reg_cam = st.camera_input("Capture your face for registration", key="student_reg_cam")
                    if reg_cam:
                        reg_photo_source = reg_cam
                with reg_tab_file:
                    reg_file = st.file_uploader("Upload your face photo", type=["jpg", "jpeg", "png"], key="student_reg_file")
                    if reg_file:
                        reg_photo_source = reg_file


            st.subheader('Optional : Voice Enrollment')
            st.info("Enroll your voice for voice-based attendance")

            audio_data = None
            try:
                audio_data = st.audio_input('Record a short phrase like I am present, My name is Akash.')
            except Exception:
                st.error('Audio Data failed!')

            st.caption("🔒 **Biometric Privacy & Consent**: By checking the box and clicking 'Create Account', you consent to storing mathematical 128-D feature embeddings for face/voice attendance. You retain full ownership and can deregister/delete your biometric profile at any time under settings.")
            consent_given = st.checkbox(
                "I agree to the Biometric Data Privacy Policy",
                value=False,
                key="student_biometric_consent",
            )


            if st.button('Create Account', type='primary'):
                if not consent_given:
                    st.warning("⚠️ You must agree to the Biometric Data Privacy Policy to create a profile.")
                elif not new_name or not new_name.strip():
                    st.warning('Please enter your name!')
                elif not is_valid_register_number(reg_num):
                    st.warning('Please enter a valid Register Number (2–50 letters/digits; allowed symbols: . _ / -).')
                else:
                    with st.spinner('Creating profile..'):
                        face_emb = None
                        if reg_photo_source:
                            try:
                                reg_photo_source.seek(0)
                            except Exception:
                                pass
                            try:
                                img = np.array(Image.open(reg_photo_source).convert("RGB"))
                                encodings = get_face_embeddings(img)
                                if encodings:
                                    face_emb = [float(x) for x in encodings[0]]
                            except Exception:
                                st.error("Error extracting face features. Please try another photo.")
                        voice_emb = None
                        if audio_data:
                            try:
                                audio_data.seek(0)
                            except Exception:
                                pass
                            try:
                                audio_bytes = audio_data.read()
                                if audio_bytes:
                                    raw_voice = get_voice_embedding(audio_bytes)
                                    if raw_voice:
                                        voice_emb = [float(x) for x in raw_voice]
                            except Exception:
                                st.error("Error extracting voice features. Please try recording again.")

                        response_data = create_student(new_name.strip(), register_number=reg_num.strip(), face_embedding=face_emb, voice_embedding=voice_emb)
                        if response_data and len(response_data) > 0:
                            new_student_obj = sanitize_student_session(response_data[0])
                            train_classifier()
                            st.session_state.is_logged_in = True
                            st.session_state.user_role = 'student'
                            st.session_state.student_data = new_student_obj
                            st.toast(f'Profile Created! Hi {new_name.strip()}!')
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("⚠️ Failed to store student profile in the database. Please check your database connection / secrets.toml configuration.")

    footer_dashboard()