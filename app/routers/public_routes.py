"""Public routes: landing page."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from ..templates_setup import TEMPLATES as templates
from ..auth import get_current_user

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def landing(request: Request):
    user = get_current_user(request.cookies.get("clv_session"))
    return templates.TemplateResponse(request, "landing.html", {"request": request, "user": user})
