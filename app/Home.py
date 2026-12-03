import streamlit as st

from app.components.sidebar import render_sidebar
from app.components.login_form import render_login_form
from src.auth.session import (
    get_cookie_manager,
    init_auth_state,
    is_authenticated,
    logout_user,
    has_permission,
    has_role,
)

st.set_page_config(
    page_title="Sala Situacional de Salud",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

cookie_manager = get_cookie_manager()
init_auth_state(cookie_manager)



if not is_authenticated():
    render_login_form(cookie_manager)

    # Si el formulario no autenticó al usuario, detener aquí.
    if not is_authenticated():
        st.stop()

# ----- Autenticado -----
render_sidebar()

with st.sidebar:
    st.caption(f"**{st.session_state.get('full_name')}**")
    st.caption(f"Roles: {', '.join(st.session_state.get('roles') or [])}")
    if st.button("Cerrar sesión"):
        logout_user(cookie_manager)
        st.rerun()

pages = {
    "Principal": [
        st.Page(
            "pages/dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            default=True,
        )
    ],
    "Gestión de datos": [],
    "Análisis": [],
    "Administración": [],
}

if has_permission("REGISTROS_VIEW") or has_permission("REGISTROS_EDIT"):
    pages["Gestión de datos"].append(
        st.Page(
            "pages/data_upload.py",
            title="Carga de información",
            icon=":material/upload_file:",
        )
    )
    pages["Gestión de datos"].append(
        st.Page(
            "pages/data_management.py",
            title="Gestión de registros",
            icon=":material/database:",
        )
    )

if has_permission("REPORTES_VIEW"):
    pages["Análisis"].append(
        st.Page(
            "pages/reports.py",
            title="Reportes",
            icon=":material/analytics:",
        )
    )

if has_role("ADMIN"):
    pages["Administración"].append(
        st.Page(
            "pages/user_admin.py",
            title="Usuarios",
            icon=":material/group:",
        )
    )

pages = {k: v for k, v in pages.items() if v}

navigation = st.navigation(pages, position="sidebar")
navigation.run()