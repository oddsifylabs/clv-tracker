"""Account routes: view/update bankroll, plan status."""
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from ..templates_setup import TEMPLATES as templates
from ..auth import require_login
from ..models import update_user_bankroll_start, set_user_plan

router = APIRouter()


@router.get("/account", response_class=HTMLResponse)
def account(request: Request, user: dict = Depends(require_login)):
    return templates.TemplateResponse(request, "account.html", {
        "request": request, "user": user, "flash": None,
    })


@router.post("/account/bankroll")
def update_bankroll(
    request: Request,
    user: dict = Depends(require_login),
    bankroll: float = Form(...),
):
    if bankroll < 0:
        return templates.TemplateResponse(request, "account.html", {
            "request": request, "user": user,
            "flash": {"type": "error", "message": "Bankroll must be >= 0."},
        }, status_code=400)
    update_user_bankroll_start(int(user["id"]), bankroll)
    return RedirectResponse("/account?updated=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/account/upgrade")
def upgrade_to_pro(
    request: Request,
    user: dict = Depends(require_login),
):
    # v1: manual upgrade path. In production, this is the Stripe webhook.
    set_user_plan(int(user["id"]), "pro")
    return RedirectResponse("/account?upgraded=1", status_code=status.HTTP_303_SEE_OTHER)
