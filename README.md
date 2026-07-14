# CLV Tracker

Closing Line Value tracker for sports bettors. Multi-user, web-based, ready to deploy on Railway.

## What it does

- Sign up with email + password + starting bankroll
- Log a bet (sport, book, selection, line you got, stake, game date)
- Settle a bet later (closing line + result) — **CLV% and P&L are computed automatically**
- Dashboard shows record, hit rate, ROI, average CLV, current bankroll, bankroll curve, and per-sport breakdown

## The math

- **CLV%** = `(your_decimal - closing_decimal) / closing_decimal * 100`
- **P&L on win** = `stake * (decimal - 1)`
- **P&L on loss** = `-stake`
- **ROI** = `total_pnl / total_staked * 100`
- **Bankroll curve** = cumulative P&L on top of starting bankroll

See `tests/test_pricing.py` for the canonical formulas and unit tests.

## Local development

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
# open http://localhost:8000
```

Run tests:

```bash
pytest -v
```

## Deploy to Railway

1. Push to GitHub
2. New Project → Deploy from GitHub → select this repo
3. Railway auto-detects the Procfile and uses Nixpacks
4. **Add a Volume**: Settings → Volumes → mount at `/app/data` (this is where the SQLite DB lives — without it, your DB is wiped on every redeploy)
5. Set environment variable: `CLV_DB_PATH=/app/data/clv.db`
6. Deploy. Done.

Healthcheck hits `/` (the landing page).

## v1 data sources

- **Closing line**: manual entry (you log it at settle time — this is the sharp practice anyway)
- **Results**: manual entry (the form asks for win/loss/push)
- **Migration path**: when you're ready, swap the manual closing-line entry for an API fetch from The Odds API or similar. The schema already stores `decimal_received` and `decimal_closing` separately, so an API can fill `closing_line` retroactively.

## Subscription model (planned)

- **Free**: full bet log, dashboard, CLV calc
- **Pro ($5/mo or $45/yr)**: unlimited history, advanced charts, sport-by-sport deep dives, CSV export
- Stripe is not wired in v1 — `users.plan` is a `free`/`pro` flag that can be set manually in `/account` for now. Wire the Stripe webhook in `routers/account_routes.py` to fully automate.

## File layout

```
clv-tracker/
├── app/
│   ├── main.py            # FastAPI app
│   ├── db.py              # SQLite + schema
│   ├── auth.py            # bcrypt + session cookies
│   ├── pricing.py         # Odds, CLV, P&L math (tested)
│   ├── models.py          # Bet + user queries, aggregate stats
│   ├── routers/           # Route handlers
│   ├── templates/         # Jinja2 HTML
│   └── static/            # CSS, JS, images
├── tests/                 # Unit tests for pricing
├── data/                  # SQLite db lives here
├── requirements.txt
├── Procfile
├── railway.json
└── README.md
```
