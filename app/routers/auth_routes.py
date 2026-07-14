"""Auth routes: signup, login, logout."""
from fastapi import APIRouter, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse

from ..templates_setup import TEMPLATES as templates
from ..db import db
from ..auth import (
    hash_password, verify_password, create_session,
    set_session_cookie, clear_session_cookie, destroy_session,
    SESSION_COOKIE,
)

router = APIRouter()


@router.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    return templates.TemplateResponse(request, "signup.html", {"request": request, "user": None, "flash": None})


@router.post("/signup")
def signup(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    bankroll: float = Form(...),
):
    email = email.strip().lower()
    if len(password) < 8:
        return templates.TemplateResponse(request, "signup.html", {
            "request": request, "user": None,
            "flash": {"type": "error", "message": "Password must be at least 8 characters."},
        }, status_code=400)
    if bankroll <= 0:
        return templates.TemplateResponse(request, "signup.html", {
            "request": request, "user": None,
            "flash": {"type": "error", "message": "Bankroll must be > $0."},
        }, status_code=400)
    with db() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            return templates.TemplateResponse(request, "signup.html", {
                "request": request, "user": None,
                "flash": {"type": "error", "message": "Email already registered. Try logging in."},
            }, status_code=400)
        cur = conn.execute(
            "INSERT INTO users (email, password_hash, bankroll_start, bankroll_current, plan) VALUES (?, ?, ?, ?, 'free')",
            (email, hash_password(password), bankroll, bankroll),
        )
        user_id = int(cur.lastrowid or 0)
    token = create_session(user_id)
    resp = RedirectResponse("/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(resp, token)
    return resp


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {"request": request, "user": None, "flash": None})


@router.post("/login")
def login(
    request: Request,
    response: Response,
    email: str = Form(...),
    password: str = Form(...),
):
    email = email.strip().lower()
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(password, row["password_hash"]):
        return templates.TemplateResponse(request, "login.html", {
            "request": request, "user": None,
            "flash": {"type": "error", "message": "Invalid email or password."},
        }, status_code=401)
    token = create_session(int(row["id"]))
    resp = RedirectResponse("/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    set_session_cookie(resp, token)
    return resp


@router.post("/logout")
def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        destroy_session(token)
    resp = RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
    clear_session_cookie(resp)
    return resp
