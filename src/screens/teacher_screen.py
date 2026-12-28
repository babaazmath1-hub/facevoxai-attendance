import html
import streamlit as st

from src.ui.base_layout import style_background_dashboard, style_base_layout

from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.components.subject_card import subject_card
from src.database.config import is_teacher_registration_enabled, verify_teacher_invite_code
from src.database.db import (
    check_teacher_exists,
    create_teacher,
    teacher_login,
    get_teacher_subjects,
    get_attendance_for_teacher,
    get_enrolled_students_for_teacher_subject,
)
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.dialog_add_photo import add_photos_dialog

from src.pipelines.face_pipeline import predict_attendance
from src.components.dialog_attendance_results import attendance_result_dialog
import numpy as np

from datetime import datetime

import pandas as pd

from src.components.dialog_voice_attendance import voice_attendance_dialog
from src.components.dialog_dual_verification import dual_verification_dialog
def teacher_screen():

    style_background_dashboard()
    style_base_layout()

    if "teacher_data" in st.session_state:
        teacher_dashboard()
    elif 'teacher_login_type' not in st.session_state or st.session_state.teacher_login_type=="login":
        teacher_screen_login()
    elif st.session_state.teacher_login_type == "register":
        teacher_screen_register()





def teacher_dashboard():
    teacher_data = st.session_state.teacher_data
    teacher_id = teacher_data['teacher_id']

    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        st.subheader(f"""Welcome, {teacher_data['name']} """)
        if st.button("Logout", type='secondary', key='teacher_dash_logout_btn', shortcut="control+backspace"):
            for key in [
                'is_logged_in',
                'user_role',
                'teacher_data',
                'current_teacher_tab',
                'teacher_login_type',
                'attendance_images',
                'dual_results',
                'voice_attendance_results',
                '_processed_uploads',
            ]:
                st.session_state.pop(key, None)
            st.rerun()

    st.space()

    # ── Stats Banner ──────────────────────────────────────────────────────────
    subjects = get_teacher_subjects(teacher_id)
    records  = get_attendance_for_teacher(teacher_id)
    total_students = sum(s.get('total_students', 0) for s in subjects) if subjects else 0
    total_sessions = len(set(r['timestamp'].split('.')[0] for r in records if r and r.get('timestamp'))) if records else 0

    s1, s2, s3 = st.columns(3)
    def _stat_card(col, icon, label, value, color):
        safe_icon = html.escape(str(icon), quote=True)
        safe_label = html.escape(str(label), quote=True)
        safe_value = html.escape(str(value), quote=True)
        col.markdown(f"""
        <div style="
            background: linear-gradient(135deg, rgba(22,24,36,0.95), rgba(15,16,22,0.98));
            border: 1px solid {color}33;
            border-top: 3px solid {color};
            border-radius: 16px;
            padding: 20px 18px;
            text-align: center;
            box-shadow: 0 4px 20px {color}22;
        ">
            <div style="font-size:1.8rem; margin-bottom:4px;">{safe_icon}</div>
            <div style="font-size:1.9rem; font-weight:800; color:{color}; font-family:'Outfit',sans-serif; line-height:1;">{safe_value}</div>
            <div style="font-size:0.82rem; color:#94A3B8; margin-top:4px; font-family:'Outfit',sans-serif;">{safe_label}</div>
        </div>
        """, unsafe_allow_html=True)

    _stat_card(s1, "📚", "Total Subjects",  len(subjects) if subjects else 0, "#818CF8")
    _stat_card(s2, "🫂", "Total Students",  total_students, "#EB459E")
    _stat_card(s3, "🗓️", "Sessions Logged", total_sessions, "#22C55E")

    st.space()

    # ── Pill Tab Bar ──────────────────────────────────────────────────────────
    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = 'take_attendance'

    tab1, tab2, tab3 = st.columns(3)

    with tab1:
        type1 = "primary" if st.session_state.current_teacher_tab == 'take_attendance' else "tertiary"
        if st.button('Take Attendance', type=type1, width='stretch', icon=':material/ar_on_you:'):
            st.session_state.current_teacher_tab = 'take_attendance'
            st.rerun()

    with tab2:
        type2 = "primary" if st.session_state.current_teacher_tab == 'manage_subjects' else "tertiary"
        if st.button('Manage Subjects', type=type2, width='stretch', icon=':material/book_ribbon:'):
            st.session_state.current_teacher_tab = 'manage_subjects'
            st.rerun()

    with tab3:
        type3 = "primary" if st.session_state.current_teacher_tab == 'attendance_records' else "tertiary"
        if st.button('Attendance Records', type=type3, width='stretch', icon=':material/cards_stack:'):
            st.session_state.current_teacher_tab = 'attendance_records'
            st.rerun()

    st.divider()

    if st.session_state.current_teacher_tab == "take_attendance":
        teacher_tab_take_attendance()
    if st.session_state.current_teacher_tab == "manage_subjects":
        teacher_tab_manage_subjects()
    if st.session_state.current_teacher_tab == "attendance_records":
        teacher_tab_attendance_records()

    footer_dashboard()

def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data['teacher_id']
    st.header('Take AI Attendance')


    if 'attendance_images' not in st.session_state:
        st.session_state.attendance_images = []

    subjects = get_teacher_subjects(teacher_id)

    if not subjects:
        st.warning('You havent created any subjects yet! Please create one to begin!')
        return
    
    subject_options = {f"{s['name']} - {s['subject_code']}": s['subject_id'] for s in subjects}

    col1, col2 = st.columns([3,1], vertical_alignment='bottom')

    with col1:
        selected_subject_label = st.selectbox('Select Subject', options=list(subject_options.keys()))

    with col2:
        if st.button('Add Photos', type='primary', icon=':material/photo_prints:', width='stretch'):
            add_photos_dialog()

    selected_subject_id = subject_options[selected_subject_label]

    st.divider()

    if st.session_state.attendance_images:
        st.header('Added Photos')
        gallery_cols = st.columns(4)

        for idx, img in enumerate(st.session_state.attendance_images):
            with gallery_cols[idx % 4 ]:
                st.image(img, width='stretch', caption=f'Photo {idx+1}')
    has_photos = bool(st.session_state.attendance_images)
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        if st.button('Clear all photos', width='stretch', type='tertiary', icon=':material/delete:', disabled=not has_photos):
            st.session_state.attendance_images = []
            st.rerun()


    with c2:
        
        if st.button('Run Face Analysis', width='stretch', type='secondary', icon=':material/analytics:', disabled=not has_photos):
            with st.spinner('Deep scanning classroom photos...'):
                enrolled_students = get_enrolled_students_for_teacher_subject(
                    teacher_id,
                    selected_subject_id,
                    include_face=True,
                    include_voice=False,
                )

                if not enrolled_students:
                    st.warning('No students enrolled in this course')
                else:
                    all_detected_ids = {}

                    for idx, img in enumerate(st.session_state.attendance_images):
                        img_np = np.array(img.convert('RGB'))
                        detected, _, _ = predict_attendance(img_np, candidates=enrolled_students)

                        if detected:
                            for sid in detected.keys():
                                student_id = int(sid)
                                all_detected_ids.setdefault(student_id, []).append(f"Photo {idx+1}")

                    results, attendance_to_log = [], []
                    current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

                    for node in enrolled_students:
                        if not node.get('students'):
                            continue
                        student = node['students']
                        sources = all_detected_ids.get(int(student['student_id']), [])
                        is_present = len(sources) > 0

                        reg_disp = f"Reg: {student.get('register_number')}" if student.get('register_number') else f"#{student['student_id']}"
                        results.append({
                            "Name": f"{student['name']} ({reg_disp})",
                            "ID": student.get('register_number') or student['student_id'],
                            "Source": ", ".join(sources) if is_present else "-",
                            "Status": "✅ Present" if is_present else "❌ Absent"
                        })

                        attendance_to_log.append({
                            'student_id': student['student_id'],
                            'subject_id': selected_subject_id,
                            'timestamp': current_timestamp,
                            'is_present': bool(is_present)
                        })

                    attendance_result_dialog(
                        pd.DataFrame(results),
                        attendance_to_log,
                        teacher_id=teacher_id,
                        subject_id=selected_subject_id,
                    )

    with c3:
        if st.button('Use Voice Attendance', type='primary', width='stretch', icon=':material/mic:'):
            voice_attendance_dialog(selected_subject_id, teacher_id=teacher_id)

    with c4:
        if st.button('🔐 Dual Verify', type='primary', width='stretch', icon=':material/verified_user:'):
            dual_verification_dialog(selected_subject_id, teacher_id=teacher_id)











def teacher_tab_manage_subjects():
    teacher_id = st.session_state.teacher_data['teacher_id']
    col1, col2 = st.columns(2)
    with col1:
        st.header('Manage Subjects')

    with col2:
        if st.button('Create New Subject', width='stretch'):
            create_subject_dialog(teacher_id)


    # LIST all SUBJECTS
    subjects = get_teacher_subjects(teacher_id)
    if subjects:
        for sub in subjects:
            stats = [
                ("🫂", "Students", sub['total_students']),
                ("🕰️", "Classes", sub['total_classes']),
            ]
            def share_btn(sub=sub):
                if st.button(f"Share Code: {sub['name']}", key=f"share_{sub['subject_code']}", icon=":material/share:"):
                    share_subject_dialog(sub['name'], sub['subject_code'])
                st.space()

            subject_card(
                name = sub['name'],
                code = sub['subject_code'],
                section = sub['section'],
                stats=stats,
                footer_callback=share_btn
            )
    else:
        st.info("NO SUBJECTS FOUND. CREATE ONE ABOVE")


def teacher_tab_attendance_records():
    import plotly.graph_objects as go  # noqa: PLC0415

    st.header('Attendance Records')

    teacher_id = st.session_state.teacher_data['teacher_id']
    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.info("No attendance records yet.")
        return

    data = []
    for r in records:
        ts = r.get('timestamp')
        subj = r.get('subjects') or {}
        time_str = "N/A"
        if ts:
            try:
                time_str = datetime.fromisoformat(ts.replace('Z', '+00:00')).strftime("%Y-%m-%d %I:%M %p")
            except Exception:
                time_str = str(ts)
        data.append({
            "ts_group": ts.split(".")[0] if ts else None,
            "Time": time_str,
            "Subject": subj.get('name', 'Unknown'),
            "Subject Code": subj.get('subject_code', 'N/A'),
            "is_present": bool(r.get('is_present', False))
        })

    df = pd.DataFrame(data)

    summary = (
        df.groupby(['ts_group', 'Time', 'Subject', 'Subject Code'])
        .agg(
            Present_Count=('is_present', 'sum'),
            Total_Count=('is_present', 'count')
        ).reset_index()
    )

    summary['Attendance Stats'] = (
        "✅ " + summary['Present_Count'].astype(str) + " /"
        + summary['Total_Count'].astype(str) + ' Students'
    )
    summary['Pct'] = (summary['Present_Count'] / summary['Total_Count'] * 100).round(1)

    display_df = summary.sort_values(by='ts_group', ascending=False)[
        ['Time', 'Subject', 'Subject Code', 'Attendance Stats']
    ]
    st.dataframe(display_df, width='stretch', hide_index=True)

    st.space()

    # ── Attendance Chart ──────────────────────────────────────────────────────
    st.subheader("📊 Attendance Trend")
    chart_df = summary.sort_values('ts_group')
    subjects_list = chart_df['Subject'].unique().tolist()

    COLOR_PALETTE = ["#818CF8", "#EB459E", "#22C55E", "#EAB308", "#06B6D4", "#F97316"]

    fig = go.Figure()
    for idx, subj in enumerate(subjects_list):
        sub_df = chart_df[chart_df['Subject'] == subj]
        color = COLOR_PALETTE[idx % len(COLOR_PALETTE)]
        fig.add_trace(go.Bar(
            name=subj,
            x=sub_df['Time'],
            y=sub_df['Present_Count'],
            marker=dict(
                color=color,
                opacity=0.85,
                line=dict(color=color, width=1),
            ),
            text=sub_df['Pct'].astype(str) + '%',
            textposition='outside',
            textfont=dict(color='#CBD5E1', size=11),
        ))

    fig.update_layout(
        barmode='group',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(15,16,22,0.6)',
        font=dict(family='Outfit, sans-serif', color='#F1F5F9'),
        legend=dict(
            bgcolor='rgba(22,24,36,0.8)',
            bordercolor='rgba(255,255,255,0.1)',
            borderwidth=1,
            font=dict(color='#CBD5E1')
        ),
        xaxis=dict(
            gridcolor='rgba(255,255,255,0.05)',
            tickfont=dict(color='#94A3B8', size=11),
            linecolor='rgba(255,255,255,0.1)',
        ),
        yaxis=dict(
            gridcolor='rgba(255,255,255,0.07)',
            tickfont=dict(color='#94A3B8'),
            linecolor='rgba(255,255,255,0.1)',
            title=dict(text='Students Present', font=dict(color='#94A3B8')),
        ),
        margin=dict(l=10, r=10, t=20, b=60),
        height=380,
    )
    st.plotly_chart(fig, width="stretch")


def login_teacher(username, password):
    if not username or not password:
        return False
    
    teacher = teacher_login(username, password)

    if teacher:
        st.session_state.user_role ='teacher'
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        return True
    

    return False
def teacher_screen_login():
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type='secondary', key='teacher_login_back_btn', shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.rerun()

    st.header('Login using password', text_alignment='center')
    st.space()
    st.space()


    teacher_username = st.text_input("Enter username", value='', placeholder='babazmath').strip().lower()

    teacher_pass = st.text_input("Enter password", type='password', placeholder="Enter password")


    st.divider()

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button('Login', icon=':material/passkey:', shortcut='control+enter', width='stretch'):
            if login_teacher(teacher_username, teacher_pass):
                st.toast("welcome back!", icon="👋")
                import time
                time.sleep(1)
                st.rerun()
            else:
                st.error("Invalid username and password combo")

    with btnc2:
        if st.button('Register Instead', type="primary", icon=':material/passkey:', width='stretch'):
            st.session_state.teacher_login_type = 'register'
            st.rerun()

    footer_dashboard()



def register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm, invite_code=""):
    if not is_teacher_registration_enabled():
        return False, "Teacher registration is disabled. Contact the administrator."
    if not verify_teacher_invite_code(invite_code):
        return False, "Invalid invite code."
    teacher_name_clean = teacher_name.strip() if isinstance(teacher_name, str) else ""
    if not teacher_username or not teacher_name_clean or not teacher_pass:
        return False, "All Fields are required!"
    if len(teacher_pass) < 8:
        return False, "Password must be at least 8 characters long."
    if check_teacher_exists(teacher_username):
        return False, "Username already taken"
    if teacher_pass != teacher_pass_confirm:
        return False, "Password doesn't match"
    
    try:
        created = create_teacher(teacher_username, teacher_pass, teacher_name_clean)
        if not created:
            return False, "Could not create teacher account. Please try again."
        return True, "Successfully Created! Login Now"
    except Exception:
        print("Teacher registration error.")
        return False, "Unexpected error while creating teacher account."
    

def teacher_screen_register():
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Back to Login", type='secondary', key='teacher_reg_back_btn', shortcut="control+backspace"):
            st.session_state['teacher_login_type'] = 'login'
            st.rerun()

    st.header('Register your teacher profile')

    st.space()
    st.space()

    reg_enabled = is_teacher_registration_enabled()
    if not reg_enabled:
        st.warning("🔒 Teacher registration is currently disabled. Set `TEACHER_INVITE_CODE` in Streamlit secrets to enable invite-only signup.")

    invite_code = st.text_input(
        "Invite Code",
        type='password',
        placeholder='Enter administrator invite code',
        key='input_teacher_invite_code',
        disabled=not reg_enabled,
    )

    teacher_username = st.text_input("Enter username", value='', placeholder='babazmath', disabled=not reg_enabled).strip().lower()

    teacher_name = st.text_input("Enter name", placeholder='Ananya Roy', disabled=not reg_enabled)

    teacher_pass = st.text_input("Enter password (min 8 chars)", type='password', placeholder="Enter password", disabled=not reg_enabled)

    teacher_pass_confirm = st.text_input("Confirm your password", type='password', placeholder="Enter password", disabled=not reg_enabled)

    st.divider()

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button('Register now', icon=':material/passkey:', shortcut='control+enter', width='stretch', disabled=not reg_enabled):
            success, message = register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm, invite_code=invite_code)
            if success:
                st.success(message)
                import time
                time.sleep(2)
                st.session_state.teacher_login_type = "login"
                st.rerun()
            else:
                st.error(message)


    with btnc2:
        if st.button('Login Instead', type="primary", icon=':material/passkey:', width='stretch'):
            st.session_state.teacher_login_type = 'login'
            st.rerun()

    footer_dashboard()