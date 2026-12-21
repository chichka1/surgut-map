"""Optional training layer. Never insert fictional organizations into OSM tables."""
import json
from pathlib import Path

ITEMS = json.loads((Path(__file__).resolve().parents[1] / "data/demo.json").read_text("utf8"))
CODES = {11: "stores", 12: "offices", 14: "dining", 23: "production",
         24: "workshops", 25: "warehouses"}


def demo_rows(ref):
    territories = {t.code: t for t in ref.territories}
    categories = {c.id: c for c in ref.categories}
    subcategories = {s.code: s for s in ref.subcategories}
    for i, item in enumerate(ITEMS, 1):
        area = territories[item["code"]]
        district = territories[area.code.split("-")[0]]
        sub = subcategories[CODES[item["subcategory"]]]
        cat = categories[sub.category_id]
        lon, lat = item["coordinates"]
        yield dict(id=-i, name=item["name"], synthetic=True, address=None,
                   source_key=f"demo-{i}", source_url=None, snapshot_date=None,
                   name_origin="synthetic", address_origin="none", ownership_status="unknown",
                   lon=lon, lat=lat, category_id=cat.id, category=cat.name,
                   subcategory_id=sub.id, subcategory=sub.name,
                   territory_id=area.id, territory=area.name,
                   district_id=district.id, district=district.name)
