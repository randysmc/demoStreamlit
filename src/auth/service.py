from src.auth.password_utils import verify_password, hash_password
from src.auth.user_repository import (
    get_user_by_username,
    get_roles_for_user,
    get_permissions_for_user,
    create_user,
    get_user_by_session_token,
)


def authenticate(username: str, password: str) -> dict | None:
    user = get_user_by_username(username)
    if user is None:
        return None
    if not verify_password(password, user["password_hash"]):
        return None

    roles = get_roles_for_user(user["user_id"])
    permissions = get_permissions_for_user(user["user_id"])

    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "roles": roles,
        "permissions": permissions,
    }


def authenticate_by_token(raw_token: str) -> dict | None:
    user = get_user_by_session_token(raw_token)
    if user is None:
        return None

    roles = get_roles_for_user(user["user_id"])
    permissions = get_permissions_for_user(user["user_id"])

    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "roles": roles,
        "permissions": permissions,
    }


def register_user(
    username: str,
    plain_password: str,
    full_name: str,
    role_ids: list[int],
) -> int:
    password_hash = hash_password(plain_password)
    return create_user(username, password_hash, full_name, role_ids)