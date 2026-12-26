import json
from pathlib import Path as FilePath
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from . import database as db
from .analysis import calculate, feature
from .demo import demo_rows
from .models import (Analysis, Analytics, Boundary, Categories, Collection,
                     Feature, Filters, Reference, Territory)


@asynccontextmanager
async def lifespan(app):
    app.state.engine = db.make_engine()
    try:
        yield
    finally:
        app.state.engine.dispose()


swagger = FilePath(__file__).resolve().parents[1] / ".local/runtime/swagger"
app = FastAPI(title="Объекты Сургута", version="1.0.0", lifespan=lifespan,
              docs_url=None if swagger.is_dir() else "/docs",
              redoc_url=None if swagger.is_dir() else "/redoc",
              description="Выборка OpenStreetMap · 18.12.2026 · рабочие границы v13. "
                          "Группа муниципальных зданий не подтверждает форму собственности.")
if swagger.is_dir():
    app.mount("/swagger", StaticFiles(directory=swagger), name="swagger")

    @app.get("/docs", include_in_schema=False)
    def offline_docs():
        return get_swagger_ui_html(
            openapi_url=app.openapi_url, title=app.title,
            swagger_js_url="/swagger/swagger-ui-bundle.js",
            swagger_css_url="/swagger/swagger-ui.css",
            swagger_favicon_url="/swagger/favicon-32x32.png",
            swagger_ui_parameters={"validatorUrl": None},
        )


app.add_middleware(CORSMiddleware, allow_methods=["GET"],
                   allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"])


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Ошибка доступа к базе. Повторите запрос позже."})


def connection(request: Request):
    with request.app.state.engine.connect() as conn:
        yield conn


Conn = Annotated[object, Depends(connection)]
Params = Annotated[Filters, Query()]
Id = Annotated[int, Path(gt=0, le=2147483647)]


@app.get("/api/v1/reference", summary="Справочники для всех фильтров")
def reference(conn: Conn) -> Reference:
    return db.reference(conn)


@app.get("/api/categories", summary="Категории и подкатегории")
def categories(conn: Conn) -> Categories:
    return db.categories(conn)


@app.get("/api/territories", summary="Районы и вложенные территории")
def territories(conn: Conn) -> list[Territory]:
    return db.territories(conn)


def outline(conn, t, working=False):
    raw = db.geometry(conn, t.id) if t.has_geometry and (working or t.approved) else None
    return Boundary(territory_id=t.id, status=t.status, approved=t.approved,
                    source_url=t.source_url, geometry=json.loads(raw) if raw else None)


@app.get("/api/territories/{territory_id}/boundary", summary="Контур выбранной территории")
def boundary(territory_id: Id, conn: Conn, working: bool = False) -> Boundary:
    t = next((t for t in db.territories(conn) if t.id == territory_id), None)
    if t is None:
        raise HTTPException(404, "Территория не найдена")
    return outline(conn, t, working)


@app.get("/api/v1/districts", summary="Контуры районов по коду")
def districts(conn: Conn, working: bool = False) -> dict[str, dict | None]:
    return {t.code: outline(conn, t, working).geometry for t in db.territories(conn)
            if t.parent_id is None}


@app.get("/api/objects/{object_id}", summary="Карточка объекта с координатами")
def card(object_id: Id, conn: Conn) -> Feature:
    rows = db.objects(conn, object_id)
    if not rows:
        raise HTTPException(404, "Объект не найден")
    return feature(rows[0])


def selection(conn, filters):
    ref = db.reference(conn)
    rows = db.objects(conn)
    if filters.demo:
        rows.extend(demo_rows(ref))
    return calculate(ref, rows, filters)


@app.get("/api/objects", summary="Отфильтрованные объекты GeoJSON")
def objects(filters: Params, conn: Conn) -> Collection:
    rows, _, _ = selection(conn, filters)
    return Collection(features=[feature(r) for r in rows])


@app.get("/api/analytics", summary="Счётчик, диаграммы и меню")
def analytics(filters: Params, conn: Conn) -> Analytics:
    return selection(conn, filters)[1]


@app.get("/api/v1/analysis", summary="Карта и диаграммы для одной выборки")
def analysis(filters: Params, conn: Conn) -> Analysis:
    rows, stats, territory = selection(conn, filters)
    return Analysis(**stats.model_dump(), objects=Collection(features=[feature(r) for r in rows]),
                    boundary=outline(conn, territory, filters.working) if territory else None)
