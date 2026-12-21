import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from backend.main import app


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.addClassCleanup(cls.client.__exit__, None, None, None)
        response = cls.client.get("/api/v1/reference")
        response.raise_for_status()
        cls.ref = response.json()
        cls.ids = {r["code"]: r["id"] for rows in cls.ref.values() for r in rows}

    def get(self, route="/api/v1/analysis", status=200, **params):
        response = self.client.get(route, params=params)
        self.assertEqual(response.status_code, status, response.text[:300])
        return response.json()

    def totals(self, result, count):
        self.assertEqual(result["total"], count)
        self.assertEqual(len(result["objects"]["features"]), count)
        for group in ("by_category", "by_territory"):
            self.assertEqual(sum(r["count"] for r in result[group]), count)

    def test_reference(self):
        cats = self.get("/api/categories")
        self.assertEqual(len(cats["categories"]), 6)
        self.assertEqual(len(cats["subcategories"]), 25)
        self.assertEqual(cats["categories"], self.ref["categories"])
        ts = self.get("/api/territories")
        self.assertEqual(ts, self.ref["territories"])
        self.assertEqual(sum(t["has_geometry"] for t in ts), 87)
        self.assertEqual(len(ts), 88)

    def test_city(self):
        result = self.get()
        self.totals(result, 200)
        self.assertEqual([r["count"] for r in result["by_category"]], [60,50,40,20,18,12])
        self.assertEqual(len(result["by_territory"]), 10)
        features = result["objects"]["features"]
        self.assertEqual(sum(f["properties"]["address"] is None for f in features), 30)
        self.assertEqual(len({f["id"] for f in features}), 200)
        for f in features:
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(73 < lon < 74 and 61 < lat < 62)
        self.assertEqual(self.get("/api/objects"), result["objects"])
        self.assertEqual(self.get("/api/objects/" + str(features[0]["id"])), features[0])
        self.get("/api/objects/2147483647", 404)

    def test_search(self):
        for q in ["  гОроДСКАЯ Администрация ", "майская улица, 8/1"]:
            r = self.get(q=q)
            self.assertGreater(r["total"], 0)
            for f in r["objects"]["features"]:
                p = f["properties"]
                self.assertIn(q.strip().lower(), (p["name"] + " " + (p["address"] or "")).lower())
        self.totals(self.get(q="   "), 200)
        self.totals(self.get(q="%_несуществующий%"), 0)

    def test_categories(self):
        r = self.get(category_id=self.ids["municipal"])
        self.totals(r,60)
        self.assertEqual(len(r["by_category"]), 6)
        self.assertEqual(sum(g["count"] for g in r["menu"]["categories"]), 200)
        self.totals(self.get(subcategory_id=self.ids["administration"]), 8)
        self.totals(self.get(subcategory_id=self.ids["depots"]), 0)

    def test_territories(self):
        direct = 0
        for district in self.get()["by_territory"]:
            r = self.get(territory_id=district["id"])
            self.totals(r, district["count"])
            self.assertIsNone(r["boundary"]["geometry"])
            direct += sum(g["count"] for g in r["by_territory"] if g["id"] is None)
        self.assertEqual(direct, 13)
        for code in ("D09-08", "D03-05"):
            self.totals(self.get(territory_id=self.ids[code]), 0)
        code = self.ids["D01"]
        path = f"/api/territories/{code}/boundary"
        self.assertIsNone(self.get(path)["geometry"])
        self.assertEqual(self.get(path, working=True)["geometry"]["type"], "MultiPolygon")
        self.assertIsNone(self.get("/api/territories/%d/boundary" % self.ids["D09-08"], working=True)["geometry"])

    def test_combined(self):
        item = self.get()["objects"]["features"][0]
        p = item["properties"]
        params = dict(category_id=p["category_id"], subcategory_id=p["subcategory_id"],
                      territory_id=p["territory_id"], q=p["name"][:30])
        r = self.get(**params)
        self.assertIn(item, r["objects"]["features"])
        self.totals(r, r["total"])
        stats = self.get("/api/analytics", **params)
        self.assertEqual(stats, {k:v for k,v in r.items() if k not in ("objects","boundary")})

    def test_application(self):
        combined = self.get(demo=True, working=True)
        self.totals(combined, 230)
        demo = [f for f in combined["objects"]["features"] if f["properties"]["synthetic"]]
        self.assertEqual(len(demo), 30)
        self.assertTrue(all(f["properties"]["source_url"] is None for f in demo))
        self.assertEqual(len({f["id"] for f in combined["objects"]["features"]}), 230)
        districts = self.get("/api/v1/districts", working=True)
        self.assertEqual(len(districts), 10)
        for t in self.ref["territories"]:
            if t["parent_id"] is not None:
                continue
            args = dict(territory_id=t["id"], working=True)
            selected = self.get(**args, demo=True)
            self.totals(selected, self.get(**args)["total"] + 3)
            self.assertEqual(selected["boundary"]["geometry"], districts[t["code"]])
        self.assertIsNone(self.get(territory_id=self.ids["D09-08"], working=True)["boundary"]["geometry"])
        self.assertEqual(self.get(demo=True, q="Тёплый берег")["total"], 1)

    def test_invalid(self):
        for params in [dict(q="a"*121), dict(territory_id=0), dict(category_id=999999),
                       dict(category_id=self.ids["housing"], subcategory_id=self.ids["schools"]),
                       dict(subcategory_id="abc"), dict(unknown=3)]:
            self.assertIn("detail", self.get(status=422, **params))

    def test_unavailable(self):
        with patch("backend.database.categories", side_effect=OperationalError("private", {}, Exception())):
            self.assertNotIn("private", self.get("/api/categories", 503)["detail"])
