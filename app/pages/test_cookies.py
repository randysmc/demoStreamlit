
import streamlit as st
import extra_streamlit_components as stx

from datetime import datetime, timedelta

st.title("Prueba de persistencia de cookies")

# IMPORTANTE:
# No guardar CookieManager en st.session_state.
# La clave del componente debe ser diferente de cualquier
# otra clave de estado que utilicemos.

cookie_manager = stx.CookieManager(
    key="test_cookie_manager_component"
)

st.subheader("Cookies actuales")

cookies = cookie_manager.get_all(
    key="read_test_cookies"
)

st.json(cookies or {})

st.divider()

st.subheader("Crear cookie")

if st.button("Crear cookie de prueba"):

    cookie_manager.set(
        cookie="test_persistence",
        val="streamlit_cookie_123",
        key="set_test_persistence",
        path="/",
        expires_at=datetime.now() + timedelta(hours=8),
        same_site="lax",
        secure=False,
    )

    st.success("Solicitud de creación enviada.")
    st.info("Revisa Application > Cookies > localhost.")

st.divider()

st.subheader("Consultar cookie")

value = cookie_manager.get("test_persistence")

st.write("Valor:", value)

st.divider()

if st.button("Eliminar cookie"):

    cookie_manager.delete(
        "test_persistence",
        key="delete_test_persistence",
    )

    st.success("Solicitud de eliminación enviada.")
