from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .config import STATIC_DIR
from .services.jobs import init_db

app = FastAPI(title="iQTestSense", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/api")
def api_root() -> dict:
    return {"service": "test-reporting-agent", "docs": "/docs"}


def _spa_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# Serve built frontend when present
if STATIC_DIR.exists():
    assets = STATIC_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/")
    def spa_index() -> FileResponse:
        return _spa_index()

    @app.get("/favicon.ico")
    def favicon() -> FileResponse:
        # Avoid noisy 404s in the browser console
        index = STATIC_DIR / "index.html"
        return FileResponse(index)
else:

    @app.get("/")
    def root_fallback() -> dict:
        return {
            "message": "Frontend not built yet. Run the Vite build or use Docker.",
            "docs": "/docs",
            "health": "/api/health",
        }
