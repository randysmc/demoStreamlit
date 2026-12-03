from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from src.database.connection import get_connection




def get_user_by_username(username: str) -> dict | None:
    """Usuario activo por username ."""
    sql = """
        SELECT user_id, username, password, full_name
        FROM app_users
        WHERE UPPER(username) = UPPER(:username)
          AND is_active = 1
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, {"username": username.strip()})
            row = cursor.fetchone()
            if row is None:
                return None
            return {
                "user_id": int(row[0]),
                "username": row[1],
                "password_hash": row[2],  
                "full_name": row[3],
            }
    finally:
        connection.close()


def get_roles_for_user(user_id: int) -> list[str]:
    sql = """
        SELECT r.role_code
        FROM user_roles ur
        INNER JOIN roles r ON r.role_id = ur.role_id
        WHERE ur.user_id = :user_id
          AND r.is_active = 1
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, {"user_id": user_id})
            return [row[0] for row in cursor.fetchall()]
    finally:
        connection.close()


def get_permissions_for_user(user_id: int) -> list[str]:
    """Lista de permission_code del usuario (vía roles)."""
    sql = """
        SELECT DISTINCT p.permission_code
        FROM user_roles ur
        INNER JOIN role_permissions rp ON rp.role_id = ur.role_id
        INNER JOIN permissions p ON p.permission_id = rp.permission_id
        INNER JOIN roles r ON r.role_id = ur.role_id
        WHERE ur.user_id = :user_id
          AND r.is_active = 1
          AND p.is_active = 1
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, {"user_id": user_id})
            return [row[0] for row in cursor.fetchall()]
    finally:
        connection.close()


def list_roles() -> list[dict]:
    sql = """
        SELECT role_id, role_code, role_name
        FROM roles
        WHERE is_active = 1
        ORDER BY role_code
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            return [
                {
                    "role_id": int(row[0]),
                    "role_code": row[1],
                    "role_name": row[2],
                }
                for row in cursor.fetchall()
            ]
    finally:
        connection.close()


def create_user(
    username: str,
    password_hash: str,
    full_name: str,
    role_ids: list[int],
) -> int:
    """
    Crea usuario y asigna roles.
    Returns user_id.
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            user_id_var = cursor.var(int)
            cursor.execute(
                """
                INSERT INTO app_users (username, password, full_name)
                VALUES (:username, :password, :full_name)
                RETURNING user_id INTO :user_id
                """,
                {
                    "username": username.strip(),
                    "password": password_hash,
                    "full_name": full_name.strip(),
                    "user_id": user_id_var,
                },
            )
            user_id = int(user_id_var.getvalue()[0])

            for role_id in role_ids:
                cursor.execute(
                    """
                    INSERT INTO user_roles (user_id, role_id)
                    VALUES (:user_id, :role_id)
                    """,
                    {"user_id": user_id, "role_id": int(role_id)},
                )
        connection.commit()
        return user_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_db_session(user_id: int, hours: int = 8) -> str:
    """
    Crea sesión en Oracle.
    Revoca sesiones anteriores del mismo usuario (una sesión activa).
    Devuelve el token en claro (solo para la cookie).
    """
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    # naive UTC: compatible con TIMESTAMP de Oracle en la mayoría de setups locales
    expires_at = datetime.utcnow() + timedelta(hours=hours)

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE user_sessions
                SET is_revoked = 1
                WHERE user_id = :user_id
                  AND is_revoked = 0
                """,
                {"user_id": user_id},
            )
            cursor.execute(
                """
                INSERT INTO user_sessions (user_id, token_hash, expires_at)
                VALUES (:user_id, :token_hash, :expires_at)
                """,
                {
                    "user_id": user_id,
                    "token_hash": token_hash,
                    "expires_at": expires_at,
                },
            )
        connection.commit()
        return raw_token
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_user_by_session_token(raw_token: str) -> dict | None:
    """Valida token de cookie contra Oracle."""
    if not raw_token:
        return None

    token_hash = _hash_token(raw_token)
    sql = """
        SELECT u.user_id, u.username, u.full_name
        FROM user_sessions s
        INNER JOIN app_users u ON u.user_id = s.user_id
        WHERE s.token_hash = :token_hash
          AND s.is_revoked = 0
          AND s.expires_at > SYSTIMESTAMP
          AND u.is_active = 1
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, {"token_hash": token_hash})
            row = cursor.fetchone()
            if row is None:
                return None
            return {
                "user_id": int(row[0]),
                "username": row[1],
                "full_name": row[2],
            }
    finally:
        connection.close()


def revoke_db_session(raw_token: str) -> None:
    if not raw_token:
        return

    token_hash = _hash_token(raw_token)
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE user_sessions
                SET is_revoked = 1
                WHERE token_hash = :token_hash
                """,
                {"token_hash": token_hash},
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()