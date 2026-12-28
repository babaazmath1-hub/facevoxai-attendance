import streamlit as st
from src.components.header import header_home
from src.components.footer import footer_home
from src.ui.base_layout import style_base_layout, style_background_home
from src.assets.image_helper import get_student_b64, get_teacher_b64

def home_screen():

    style_background_home()
    style_base_layout()
    header_home()

    student_img = get_student_b64()
    teacher_img = get_teacher_b64()

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.header("I'm Student")
        st.markdown(f'<img src="{student_img}" style="width:220px; border-radius:20px; margin-bottom:12px;" />', unsafe_allow_html=True)
        if st.button('Student Portal', type='primary', icon=':material/arrow_outward:', icon_position='right'):
            st.session_state['login_type']='student'
            st.rerun()

    with col2:
        st.header("I'm Teacher")
        st.markdown(f'<img src="{teacher_img}" style="width:220px; border-radius:20px; margin-bottom:12px;" />', unsafe_allow_html=True)
        if st.button('Teacher Portal', type='primary', icon=':material/arrow_outward:', icon_position='right'):
            st.session_state['login_type']='teacher'
            st.rerun()

    footer_home()