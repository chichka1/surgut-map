"""Serve the built Nuxt UI and FastAPI on the same local origin."""
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from .main import app

local = Path(__file__).resolve().parents[1] / ".local"
public = local / "web"
if not (public / "index.html").exists():
    public = local / "runtime/web"
app.mount("/", StaticFiles(directory=public, html=True), name="frontend")
