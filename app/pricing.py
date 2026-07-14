"""Core betting math: odds conversion, CLV, P&L.

All odds stored as DECIMAL in the DB. American odds are converted at the
edge (form input) so everything downstream is uniform.
"""
from __future__ import annotations


def american_to_decimal(american: int | float | str) -> float:
    """Convert American odds to decimal (including stake).

    +150 -> 2.50
    -110 -> 1.9091 (rounded to 4 decimals)
    """
    a = float(american)
    if a == 0:
        raise ValueError("American odds cannot be 0")
    if a > 0:
        return round(1.0 + (a / 100.0), 4)
    # Negative
    return round(1.0 + (100.0 / abs(a)), 4)


def decimal_to_american(decimal: float) -> int:
    """Inverse of american_to_decimal, rounded to nearest int."""
    if decimal <= 1.0:
        raise ValueError("Decimal must be > 1.0")
    if decimal >= 2.0:
        return int(round((decimal - 1.0) * 100))
    # 1.01 - 1.99: negative odds
    return int(round(-100.0 / (decimal - 1.0)))


def calc_clv_pct(decimal_received: float, decimal_closing: float) -> float:
    """Closing Line Value as a percent.

    Positive means you beat the close (sharp).
    CLV% = (received - closing) / closing * 100
    """
    if decimal_closing <= 1.0:
        raise ValueError("Closing decimal must be > 1.0")
    return round((decimal_received - decimal_closing) / decimal_closing * 100.0, 2)


def calc_pnl(result: str, stake: float, decimal: float) -> float:
    """Profit/loss for a settled bet.

    result: 'win' | 'loss' | 'push'
    Returns signed P&L in dollars (stake NOT included in win amount by convention;
    we record NET profit, so win = stake * (decimal - 1)).
    """
    if result == "push":
        return 0.0
    if result == "win":
        return round(stake * (decimal - 1.0), 2)
    if result == "loss":
        return round(-stake, 2)
    raise ValueError(f"Unknown result: {result}")


def roi_pct(total_pnl: float, total_risked: float) -> float:
    """Return on investment as percent. 0 if no action."""
    if total_risked <= 0:
        return 0.0
    return round((total_pnl / total_risked) * 100.0, 2)


def hit_rate(wins: int, total: int) -> float:
    """Win percent. 0 if no action."""
    if total <= 0:
        return 0.0
    return round((wins / total) * 100.0, 2)
