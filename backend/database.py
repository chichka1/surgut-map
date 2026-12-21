import os
from pathlib import Path

from geoalchemy2 import Geometry
from geoalchemy2.functions import ST_AsGeoJSON
from sqlalchemy import URL, column, create_engine, select, table, text

from .models import Categories, Reference, Territory


def make_engine():
    url = os.getenv("SURGUT_DATABASE_URL")
    if not url:
        password = Path(__file__).resolve().parents[1] / ".local/api-password"
        url = URL.create("postgresql+psycopg", username="surgut_reader",
                         password=password.read_text("ascii").strip(),
                         host="127.0.0.1", port=55432, database="surgut_map")
    return create_engine(url, pool_pre_ping=True, pool_timeout=5,
                         isolation_level="REPEATABLE READ", hide_parameters=True,
                         connect_args={"connect_timeout": 4,
                                       "options": "-c default_transaction_read_only=on -c statement_timeout=5000"})


def categories(conn):
    cats = conn.execute(text("SELECT * FROM surgut.categories ORDER BY sort_order,id"))
    subs = conn.execute(text("SELECT * FROM surgut.subcategories ORDER BY sort_order,id"))
    return Categories(categories=cats.mappings().all(), subcategories=subs.mappings().all())


def territories(conn):
    rows = conn.execute(text("""
        SELECT id, code, name, sort_order, parent_id, kind, district_type,
               status, approved, boundary IS NOT NULL AS has_geometry,
               coalesce(metadata->>'source_url',metadata->>'osm_url',metadata->>'plan_url') AS source_url
        FROM surgut.territories ORDER BY parent_id NULLS FIRST, sort_order, id
    """))
    return [Territory.model_validate(r) for r in rows.mappings()]


def reference(conn):
    return Reference(**categories(conn).model_dump(), territories=territories(conn))


def geometry(conn, territory_id):
    t = table("territories", column("id"), column("boundary", Geometry("MULTIPOLYGON", srid=4326)),
              schema="surgut")
    query = select(ST_AsGeoJSON(t.c.boundary, 9)).where(t.c.id == territory_id)
    return conn.scalar(query)


def objects(conn, object_id=None):
    query = """
        SELECT o.id, o.source_key, o.name, o.address, s.category_id, o.category,
               o.subcategory_id, o.subcategory, o.territory_id, o.territory,
               coalesce(t.parent_id,t.id) AS district_id, o.district, o.source_url,
               o.snapshot_date, o.metadata->>'name_origin' AS name_origin,
               o.metadata->>'address_origin' AS address_origin,
               o.metadata->>'ownership_status' AS ownership_status,
               ST_X(o.location) AS lon, ST_Y(o.location) AS lat
        FROM surgut.object_details o
        JOIN surgut.subcategories s ON s.id=o.subcategory_id
        JOIN surgut.territories t ON t.id=o.territory_id
    """
    if object_id is not None:
        query += " WHERE o.id=:object_id"
    return conn.execute(text(query + " ORDER BY o.id"), {"object_id": object_id}).mappings().all()
