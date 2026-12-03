import streamlit as st

from src.auth.session import require_auth, has_role
from src.auth.user_repository import list_roles
from src.auth.service import register_user


def main():
    require_auth()
    if not has_role("ADMIN"):
        st.error("Solo administradores.")
        st.stop()

    st.title("Administración de usuarios")
    st.caption("Alta de usuarios y asignación de roles")

    roles = list_roles()
    role_labels = {
        f"{r['role_name']} ({r['role_code']})": r["role_id"]
        for r in roles
    }

    with st.form("create_user_form"):
        username = st.text_input("Usuario")
        full_name = st.text_input("Nombre completo")
        password = st.text_input("Contraseña", type="password")
        password2 = st.text_input("Confirmar contraseña", type="password")
        selected = st.multiselect(
            "Roles",
            options=list(role_labels.keys()),
        )
        submitted = st.form_submit_button("Crear usuario", type="primary")

    if submitted:
        if not username or not password:
            st.error("Usuario y contraseña son obligatorios.")
            return
        if password != password2:
            st.error("Las contraseñas no coinciden.")
            return
        if not selected:
            st.error("Asigna al menos un rol.")
            return


main()