"""FastAPI app entrypoint."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .db import init_db
from .routers import auth_routes, bets_routes, dashboard_routes, account_routes, public_routes
from .templates_setup import TEMPLATES

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)

# Re-export for backward-compat with routers that import `from ..main import templates`
templates = TEMPLATES


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="CLV Tracker",
    description="Closing Line Value tracker for sports bettors.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(public_routes.router)
app.include_router(auth_routes.router)
app.include_router(bets_routes.router)
app.include_router(dashboard_routes.router)
app.include_router(account_routes.router)


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=False)
