"""Serve the built Nuxt UI and FastAPI on the same local origin."""
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from .main import app

public = Path(__file__).resolve().parents[1] / ".local/web"
app.mount("/", StaticFiles(directory=public, html=True), name="frontend")
