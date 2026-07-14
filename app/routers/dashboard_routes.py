"""Dashboard route: KPIs + bankroll curve + sport breakdown."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from ..templates_setup import TEMPLATES as templates
from ..auth import require_login
from ..models import user_stats

router = APIRouter()


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user: dict = Depends(require_login)):
    stats = user_stats(int(user["id"]))
    return templates.TemplateResponse(request, "dashboard.html", {
        "request": request, "user": user, "stats": stats,
    })
