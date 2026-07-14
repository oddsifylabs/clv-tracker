"""Bet routes: add, list, settle (close)."""
from datetime import date
from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse

from ..templates_setup import TEMPLATES as templates
from ..auth import require_login
from ..db import db
from ..models import create_bet, close_bet, get_bet, list_bets, SPORTS, BOOKS, BET_TYPES
from ..pricing import american_to_decimal, calc_clv_pct, calc_pnl

router = APIRouter()


def _parse_american(raw: str) -> float:
    s = raw.strip()
    if s.startswith("+"):
        s = s[1:]
    val = int(s)
    return american_to_decimal(val)


@router.get("/bets/new", response_class=HTMLResponse)
def new_bet_form(request: Request, user: dict = Depends(require_login)):
    return templates.TemplateResponse(request, "bet_new.html", {
        "request": request, "user": user,
        "sports": SPORTS, "books": BOOKS, "bet_types": BET_TYPES,
        "today": date.today().isoformat(),
        "flash": None,
    })


@router.post("/bets/new")
def new_bet_submit(
    request: Request,
    user: dict = Depends(require_login),
    sport: str = Form(...),
    book: str = Form(...),
    bet_type: str = Form(...),
    selection: str = Form(...),
    line_received: str = Form(...),
    stake: float = Form(...),
    game_date: str = Form(...),
    notes: str = Form(""),
):
    try:
        decimal_received = _parse_american(line_received)
    except Exception:
        return templates.TemplateResponse(request, "bet_new.html", {
            "request": request, "user": user,
            "sports": SPORTS, "books": BOOKS, "bet_types": BET_TYPES,
            "today": date.today().isoformat(),
            "flash": {"type": "error", "message": f"Couldn't parse odds: '{line_received}'. Use American (e.g. -110, +150)."},
        }, status_code=400)

    if stake <= 0:
        return templates.TemplateResponse(request, "bet_new.html", {
            "request": request, "user": user,
            "sports": SPORTS, "books": BOOKS, "bet_types": BET_TYPES,
            "today": date.today().isoformat(),
            "flash": {"type": "error", "message": "Stake must be > 0."},
        }, status_code=400)

    bet_id = create_bet(
        user_id=int(user["id"]),
        sport=sport, league=sport, book=book, bet_type=bet_type,
        selection=selection, line_received=line_received.strip(),
        decimal_received=decimal_received, stake=stake,
        game_date=game_date, notes=notes or None,
    )
    return RedirectResponse(f"/bets?settled=ok&id={bet_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/bets", response_class=HTMLResponse)
def bets_list(
    request: Request,
    user: dict = Depends(require_login),
    sport: str = Query("all"),
    status: str = Query("all", alias="status"),
):
    rows = list_bets(int(user["id"]), sport=sport, settled=status, limit=500)
    return templates.TemplateResponse(request, "bets_list.html", {
        "request": request, "user": user,
        "bets": rows, "sports": SPORTS,
        "sport": sport, "status_filter": status,
        "flash": None,
    })


@router.get("/bets/{bet_id}/close", response_class=HTMLResponse)
def close_bet_form(bet_id: int, request: Request, user: dict = Depends(require_login)):
    bet = get_bet(bet_id, int(user["id"]))
    if not bet:
        raise HTTPException(status_code=404, detail="Bet not found")
    if bet["result"]:
        return RedirectResponse("/bets", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(request, "bet_close.html", {
        "request": request, "user": user, "bet": bet, "flash": None,
    })


@router.post("/bets/{bet_id}/close")
def close_bet_submit(
    bet_id: int,
    request: Request,
    user: dict = Depends(require_login),
    closing_line: str = Form(...),
    result: str = Form(...),
):
    bet = get_bet(bet_id, int(user["id"]))
    if not bet:
        raise HTTPException(status_code=404, detail="Bet not found")
    if bet["result"]:
        return RedirectResponse("/bets", status_code=status.HTTP_303_SEE_OTHER)

    try:
        decimal_closing = _parse_american(closing_line)
        clv = calc_clv_pct(float(bet["decimal_received"]), decimal_closing)
    except Exception:
        return templates.TemplateResponse(request, "bet_close.html", {
            "request": request, "user": user, "bet": bet,
            "flash": {"type": "error", "message": f"Couldn't parse closing odds: '{closing_line}'."},
        }, status_code=400)

    pnl = calc_pnl(result, float(bet["stake"]), float(bet["decimal_received"]))

    close_bet(
        bet_id=bet_id, user_id=int(user["id"]),
        closing_line=closing_line.strip(), decimal_closing=decimal_closing,
        clv_pct=clv, result=result, pnl=pnl,
    )
    return RedirectResponse("/bets?settled=ok", status_code=status.HTTP_303_SEE_OTHER)
