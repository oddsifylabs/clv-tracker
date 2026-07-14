"""Auth: signup, login, session cookies, current_user dependency."""
from __future__ import annotations

import secrets
from typing import Optional

import bcrypt
from fastapi import Cookie, Depends, HTTPException, Response, status

from .db import db

SESSION_COOKIE = "clv_session"
SESSION_DAYS = 30


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with db() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id) VALUES (?, ?)",
            (token, user_id),
        )
    return token


def get_user_by_session(token: str) -> Optional[dict]:
    with db() as conn:
        row = conn.execute(
            """SELECT u.* FROM users u
               JOIN sessions s ON s.user_id = u.id
               WHERE s.token = ?""",
            (token,),
        ).fetchone()
    return dict(row) if row else None


def destroy_session(token: str) -> None:
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_DAYS * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=False,  # flip to True when behind HTTPS on Railway
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


def get_current_user(session: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE)) -> Optional[dict]:
    if not session:
        return None
    return get_user_by_session(session)


def require_login(user: Optional[dict] = Depends(get_current_user)) -> dict:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            detail="Login required",
            headers={"Location": "/login"},
        )
    return user


def require_pro(user: dict = Depends(require_login)) -> dict:
    """For future Stripe-gated features. v1: everyone is free/pro the same."""
    if user.get("plan") != "pro":
        # In v1 we just pass through; the UI surfaces the upgrade path
        return user
    return user
