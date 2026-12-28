
import streamlit as st
import os

from src.screens.home_screen import home_screen
from src.screens.teacher_screen import teacher_screen
from src.screens.student_screen import student_screen

from src.components.dialog_auto_enroll import auto_enroll_dialog
from src.ui.base_layout import theme_toggle_fixed

def main():
    _logo_path = os.path.join(os.path.dirname(__file__), "src", "assets", "logo.png")
    st.set_page_config(
        page_title='FaceVoxAI - Making Attendance faster using AI',
        page_icon=_logo_path
    )
    if 'login_type' not in st.session_state:
        st.session_state['login_type'] = None
    if 'theme' not in st.session_state:
        st.session_state['theme'] = 'dark'

    # Handle theme toggle via query param (?theme=light / ?theme=dark)
    _theme_param = st.query_params.get('theme')
    if _theme_param in ('light', 'dark'):
        st.session_state['theme'] = _theme_param
        st.query_params.clear()
        st.rerun()

    # Render fixed floating theme toggle (top-right corner, all pages)
    theme_toggle_fixed()

    from src.database.config import is_connected
    if not is_connected:
        st.warning("⚠️ **Database Offline / Paused**: Running in offline demo mode. If using Supabase, please log into [supabase.com/dashboard](https://supabase.com/dashboard) and click **Restore Project** to unpause your database.")


    match st.session_state['login_type']:
        case 'teacher':
            teacher_screen()

        case 'student':
            student_screen()
        
        case None:
            home_screen()


    join_code = st.query_params.get('join-code')
    if join_code:
        if st.session_state.login_type != 'student':
            st.session_state.login_type = 'student'
            st.rerun()
        if st.session_state.get('is_logged_in') and st.session_state.get('user_role') == 'student':
            auto_enroll_dialog(join_code)
main()