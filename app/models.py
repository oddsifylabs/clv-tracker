"""Bet storage + aggregate queries (dashboard stats, bankroll curve)."""
from __future__ import annotations

from typing import Optional
from datetime import date

from .db import db

# Sport/league options — drives form dropdowns
SPORTS = [
    ("NFL", "Football"),
    ("NCAAF", "College Football"),
    ("NBA", "Basketball"),
    ("NCAAB", "College Basketball"),
    ("MLB", "Baseball"),
    ("NHL", "Hockey"),
    ("MLS", "Soccer (US)"),
    ("EPL", "Soccer (England)"),
]

LEAGUES = {
    "NFL": "NFL", "NCAAF": "NCAAF", "NBA": "NBA", "NCAAB": "NCAAB",
    "MLB": "MLB", "NHL": "NHL", "MLS": "MLS", "EPL": "EPL",
}

BOOKS = ["DraftKings", "FanDuel", "BetMGM", "Caesars", "PointsBet", "BetRivers", "Other"]

BET_TYPES = [
    ("spread", "Spread"),
    ("total", "Total (Over/Under)"),
    ("moneyline", "Moneyline"),
    ("prop", "Player Prop"),
    ("future", "Future"),
]


def create_bet(
    user_id: int,
    sport: str,
    league: str,
    book: str,
    bet_type: str,
    selection: str,
    line_received: Optional[str],
    decimal_received: float,
    stake: float,
    game_date: str,
    notes: Optional[str] = None,
) -> int:
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO bets
               (user_id, sport, league, book, bet_type, selection,
                line_received, decimal_received, stake, game_date, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, sport, league, book, bet_type, selection,
             line_received, decimal_received, stake, game_date, notes),
        )
        bid = cur.lastrowid
        return int(bid) if bid is not None else 0


def close_bet(
    bet_id: int,
    user_id: int,
    closing_line: Optional[str],
    decimal_closing: Optional[float],
    clv_pct: Optional[float],
    result: str,
    pnl: float,
) -> None:
    with db() as conn:
        conn.execute(
            """UPDATE bets SET
                 closing_line = ?, decimal_closing = ?, clv_pct = ?,
                 result = ?, pnl = ?, settled_at = CURRENT_TIMESTAMP
               WHERE id = ? AND user_id = ?""",
            (closing_line, decimal_closing, clv_pct, result, pnl, bet_id, user_id),
        )
        # Update bankroll
        conn.execute(
            "UPDATE users SET bankroll_current = bankroll_current + ? WHERE id = ?",
            (pnl, user_id),
        )


def get_bet(bet_id: int, user_id: int) -> Optional[dict]:
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM bets WHERE id = ? AND user_id = ?",
            (bet_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def list_bets(
    user_id: int,
    sport: Optional[str] = None,
    settled: Optional[str] = None,  # 'all' | 'pending' | 'settled'
    limit: int = 200,
) -> list[dict]:
    q = "SELECT * FROM bets WHERE user_id = ?"
    args: list = [user_id]
    if sport and sport != "all":
        q += " AND sport = ?"
        args.append(sport)
    if settled == "pending":
        q += " AND result IS NULL"
    elif settled == "settled":
        q += " AND result IS NOT NULL"
    q += " ORDER BY game_date DESC, id DESC LIMIT ?"
    args.append(limit)
    with db() as conn:
        rows = conn.execute(q, args).fetchall()
    return [dict(r) for r in rows]


def user_stats(user_id: int) -> dict:
    """Aggregate stats for the dashboard."""
    with db() as conn:
        # Settled
        row = conn.execute(
            """SELECT
                 COUNT(*) AS total,
                 SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) AS wins,
                 SUM(CASE WHEN result='loss' THEN 1 ELSE 0 END) AS losses,
                 SUM(CASE WHEN result='push' THEN 1 ELSE 0 END) AS pushes,
                 SUM(pnl) AS total_pnl,
                 SUM(stake) AS total_staked,
                 AVG(clv_pct) AS avg_clv,
                 SUM(CASE WHEN clv_pct > 0 THEN 1 ELSE 0 END) AS positive_clv_count
               FROM bets
               WHERE user_id = ? AND result IS NOT NULL""",
            (user_id,),
        ).fetchone()
        settled = dict(row)

        # Pending
        pending_row = conn.execute(
            """SELECT COUNT(*) AS pending, SUM(stake) AS pending_stake
               FROM bets WHERE user_id = ? AND result IS NULL""",
            (user_id,),
        ).fetchone()
        pending = dict(pending_row)

        # Per-sport breakdown
        sport_rows = conn.execute(
            """SELECT sport,
                 COUNT(*) AS n,
                 SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) AS wins,
                 SUM(pnl) AS pnl,
                 SUM(stake) AS staked,
                 AVG(clv_pct) AS avg_clv
               FROM bets
               WHERE user_id = ? AND result IS NOT NULL
               GROUP BY sport
               ORDER BY n DESC""",
            (user_id,),
        ).fetchall()
        by_sport = [dict(r) for r in sport_rows]

        # Bankroll curve: cumulative P&L over settled bets, in chronological order
        curve_rows = conn.execute(
            """SELECT id, game_date, settled_at, pnl
               FROM bets
               WHERE user_id = ? AND result IS NOT NULL
               ORDER BY COALESCE(settled_at, created_at) ASC""",
            (user_id,),
        ).fetchall()

    # Compute bankroll curve
    with db() as conn:
        start_row = conn.execute(
            "SELECT bankroll_start FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    start = float(start_row["bankroll_start"]) if start_row else 1000.0
    curve = [{"label": "Start", "value": round(start, 2)}]
    running = start
    for r in curve_rows:
        running += float(r["pnl"] or 0)
        curve.append({
            "label": str(r["game_date"]),
            "value": round(running, 2),
        })

    # Final stats
    total_settled = int(settled["total"] or 0)
    wins = int(settled["wins"] or 0)
    losses = int(settled["losses"] or 0)
    pushes = int(settled["pushes"] or 0)
    total_pnl = float(settled["total_pnl"] or 0)
    total_staked = float(settled["total_staked"] or 0)
    avg_clv = settled["avg_clv"]
    positive_clv = int(settled["positive_clv_count"] or 0)
    hit = round((wins / total_settled) * 100, 2) if total_settled else 0.0
    roi = round((total_pnl / total_staked) * 100, 2) if total_staked else 0.0
    clv_pct_avg = round(float(avg_clv), 2) if avg_clv is not None else None

    return {
        "record": {"wins": wins, "losses": losses, "pushes": pushes, "total": total_settled},
        "hit_rate": hit,
        "total_pnl": round(total_pnl, 2),
        "total_staked": round(total_staked, 2),
        "roi": roi,
        "avg_clv": clv_pct_avg,
        "positive_clv": positive_clv,
        "settled_with_clv": positive_clv + (total_settled - positive_clv - pushes),
        "pending_count": int(pending["pending"] or 0),
        "pending_stake": round(float(pending["pending_stake"] or 0), 2),
        "by_sport": by_sport,
        "bankroll_curve": curve,
    }


def update_user_bankroll_start(user_id: int, bankroll: float) -> None:
    with db() as conn:
        conn.execute(
            "UPDATE users SET bankroll_start = ?, bankroll_current = ? WHERE id = ?",
            (bankroll, bankroll, user_id),
        )


def set_user_plan(user_id: int, plan: str, expires_at: Optional[str] = None) -> None:
    with db() as conn:
        conn.execute(
            "UPDATE users SET plan = ?, plan_expires_at = ? WHERE id = ?",
            (plan, expires_at, user_id),
        )
