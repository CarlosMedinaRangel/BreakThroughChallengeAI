"""Punto de entrada de la aplicación FastAPI para Breakthrough AI Challenge."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router as api_router

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"

app = FastAPI(
    title="Breakthrough AI Challenge - Equipo 08",
    description="Juego Breakthrough reducido 5x5 con arquitectura lista para agentes de búsqueda.",
    version="0.2.0",
)

app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))

app.include_router(api_router)


@app.get("/", response_class=HTMLResponse)
def serve_home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html")
