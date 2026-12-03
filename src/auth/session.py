
"""Sesión Streamlit + cookie + Oracle."""

from __future__ import annotations

from datetime import datetime, timedelta

import streamlit as st
import extra_streamlit_components as stx

from src.auth.service import authenticate_by_token
from src.auth.user_repository import create_db_session, revoke_db_session


COOKIE_NAME = "sala_situacional_sid"

KEY_AUTH = "authenticated"
KEY_USER = "username"
KEY_NAME = "full_name"
KEY_ROLES = "roles"
KEY_PERMS = "permissions"
KEY_UID = "user_id"
KEY_AUTH_READY = "auth_ready"


def get_cookie_manager() -> stx.CookieManager:
    return stx.CookieManager(key="auth_cookie_manager")


def _set_session_state(
    user_id: int,
    username: str,
    full_name: str | None,
    roles: list[str],
    permissions: list[str],
) -> None:
    st.session_state[KEY_AUTH] = True
    st.session_state[KEY_UID] = user_id
    st.session_state[KEY_USER] = username
    st.session_state[KEY_NAME] = full_name or username
    st.session_state[KEY_ROLES] = list(roles or [])
    st.session_state[KEY_PERMS] = list(permissions or [])


def _clear_session_state() -> None:
    st.session_state[KEY_AUTH] = False
    st.session_state[KEY_UID] = None
    st.session_state[KEY_USER] = None
    st.session_state[KEY_NAME] = None
    st.session_state[KEY_ROLES] = []
    st.session_state[KEY_PERMS] = []


def init_auth_state(cookie_manager: stx.CookieManager) -> None:
    defaults = {
        KEY_AUTH: False,
        KEY_USER: None,
        KEY_NAME: None,
        KEY_ROLES: [],
        KEY_PERMS: [],
        KEY_UID: None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    # Si la sesión sigue activa en el WebSocket, no hace falta
    # consultar nuevamente la cookie ni Oracle.
    if st.session_state.get(KEY_AUTH):
        return

    # Si el componente todavía no entregó la cookie, el resultado
    # puede ser None. No se debe borrar ni invalidar nada por eso.
    token = cookie_manager.get(COOKIE_NAME)

    if not token:
        return

    user_data = authenticate_by_token(token)

    if user_data is None:
        # La cookie existe, pero el token ya no es válido.
        try:
            cookie_manager.delete(
                COOKIE_NAME,
                key="delete_invalid_auth_cookie",
            )
        except Exception:
            pass

        _clear_session_state()
        return

    _set_session_state(
        user_id=user_data["user_id"],
        username=user_data["username"],
        full_name=user_data["full_name"],
        roles=user_data["roles"],
        permissions=user_data["permissions"],
    )


def is_authenticated() -> bool:
    return bool(st.session_state.get(KEY_AUTH))


def login_user(
    cookie_manager: stx.CookieManager,
    user_id: int,
    username: str,
    full_name: str | None,
    roles: list[str],
    permissions: list[str],
) -> None:

    st.write("DEBUG: creando sesión en Oracle")

    raw_token = create_db_session(user_id, hours=8)

    st.write("DEBUG: token generado:", bool(raw_token))

    cookie_manager.set(
        cookie=COOKIE_NAME,
        val=raw_token,
        key="set_auth_cookie",
        path="/",
        expires_at=datetime.now() + timedelta(hours=8),
        same_site="lax",
        secure=False,
    )

    st.write("DEBUG: instrucción de cookie ejecutada")

    _set_session_state(
        user_id=user_id,
        username=username,
        full_name=full_name,
        roles=roles,
        permissions=permissions,
    )


def logout_user(cookie_manager: stx.CookieManager) -> None:
    token = cookie_manager.get(COOKIE_NAME)

    if token:
        try:
            revoke_db_session(token)
        except Exception:
            pass

    try:
        cookie_manager.delete(
            COOKIE_NAME,
            key="delete_auth_cookie",
        )
    except Exception:
        pass

    _clear_session_state()


def has_permission(code: str) -> bool:
    return code in (st.session_state.get(KEY_PERMS) or [])


def has_role(code: str) -> bool:
    return code in (st.session_state.get(KEY_ROLES) or [])


def require_auth() -> None:
    if not is_authenticated():
        st.warning("Debes iniciar sesión.")
        st.stop()


def require_permission(code: str) -> None:
    require_auth()

    if not has_permission(code):
        st.error(f"No tienes permiso: {code}")
        st.stop()
