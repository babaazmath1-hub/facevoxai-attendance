import streamlit as st
from PIL import Image


@st.dialog("Capture or upload photos")
def add_photos_dialog():

    st.write('Add classroom photos to scan for attendance')

    if 'photo_tab' not in st.session_state:
        st.session_state.photo_tab = 'camera'
    if 'attendance_images' not in st.session_state or st.session_state.attendance_images is None:
        st.session_state.attendance_images = []

    t1, t2 = st.columns(2)

    with t1:
        type_camera = "primary" if st.session_state.photo_tab == 'camera' else 'tertiary'
        if st.button('Camera', type=type_camera, width='stretch'):
            st.session_state.photo_tab = 'camera'
            st.rerun()



    with t2:
        type_upload = "primary" if st.session_state.photo_tab == 'upload' else 'tertiary'
        if st.button('Upload photos', type=type_upload, width='stretch'):
            st.session_state.photo_tab = 'upload'
            st.rerun()

    if '_processed_uploads' not in st.session_state:
        st.session_state._processed_uploads = set()

    if st.session_state.photo_tab == 'camera':
        cam_photo = st.camera_input('Take Snapshot', key='dialog_cam')
        if cam_photo:
            cam_key = (cam_photo.name, cam_photo.size)
            if cam_key not in st.session_state._processed_uploads:
                st.session_state._processed_uploads.add(cam_key)
                st.session_state.attendance_images.append(Image.open(cam_photo).convert("RGB"))
                st.toast('Photo Captured')
                st.rerun()

    if st.session_state.photo_tab == 'upload':
        uploaded_files = st.file_uploader( 'choose image files', type=['jpg', 'png', 'jpeg' ], accept_multiple_files=True, key='dialog_upload')

        if uploaded_files:
            new_files_added = False
            for f in uploaded_files:
                file_key = (f.name, f.size)
                if file_key not in st.session_state._processed_uploads:
                    st.session_state._processed_uploads.add(file_key)
                    st.session_state.attendance_images.append(Image.open(f).convert("RGB"))
                    new_files_added = True

            if new_files_added:
                st.toast('Photo Uploaded Successfully')
                st.rerun()

    st.divider()
    if st.button('Done', type='primary', width='stretch'):
        st.rerun()
