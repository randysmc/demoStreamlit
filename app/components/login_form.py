
import streamlit as st

from src.auth.service import authenticate
from src.auth.session import login_user


def render_login_form(cookie_manager) -> None:
    st.title("Sala Situacional de Salud")
    st.caption("Inicia sesión para continuar")

    with st.form("login_form"):
        username = st.text_input("Usuario")
        password = st.text_input("Contraseña", type="password")
        submitted = st.form_submit_button("Entrar", type="primary")

    if not submitted:
        return

    user = authenticate(username.strip(), password)

    if user is None:
        st.error("Usuario o contraseña incorrectos.")
        return

    try:
        login_user(
            cookie_manager,
            user_id=user["user_id"],
            username=user["username"],
            full_name=user["full_name"],
            roles=user["roles"],
            permissions=user["permissions"],
        )
    except Exception:
        st.error("No se pudo iniciar la sesión. Revisá la conexión con la base de datos.")
        return

    #st.rerun()
