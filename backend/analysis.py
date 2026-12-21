from collections import Counter

from fastapi import HTTPException

from .models import Analytics, Card, Feature, Group, Menu, Point


def find(items, key, field):
    if key is None:
        return None
    for item in items:
        if item.id == key:
            return item
    raise HTTPException(422, [{"loc": ["query", field], "msg": "Неизвестный идентификатор"}])


def feature(row):
    return Feature(id=row["id"], properties=Card.model_validate(row),
                   geometry=Point(coordinates=(row["lon"], row["lat"])))


def groups(items, rows, key):
    counts = Counter(row[key] for row in rows)
    return [Group(id=item.id, name=item.name, count=counts[item.id]) for item in items]


def calculate(ref, rows, filters):
    cat = find(ref.categories, filters.category_id, "category_id")
    sub = find(ref.subcategories, filters.subcategory_id, "subcategory_id")
    territory = find(ref.territories, filters.territory_id, "territory_id")
    if sub:
        if cat and cat.id != sub.category_id:
            raise HTTPException(422, [{"loc": ["query", "subcategory_id"],
                                       "msg": "Подкатегория не входит в выбранную категорию"}])
        cat = find(ref.categories, sub.category_id, "category_id")

    # The menu keeps alternatives visible when a category is selected.
    q = filters.q.casefold()
    pool = [r for r in rows
            if (not territory or territory.id in (r["territory_id"], r["district_id"]))
            and (q in r["name"].casefold() or q in (r["address"] or "").casefold())]
    menu = Menu(categories=groups(ref.categories, pool, "category_id"),
                subcategories=groups(ref.subcategories, pool, "subcategory_id"))
    result = [r for r in pool if (not cat or cat.id == r["category_id"])
              and (not sub or sub.id == r["subcategory_id"])]
    if cat:
        children = [s for s in ref.subcategories if s.category_id == cat.id]
        by_category = groups(children, result, "subcategory_id")
    else:
        by_category = menu.categories

    if territory:
        district_id = territory.parent_id or territory.id
        children = [t for t in ref.territories if t.parent_id == district_id]
        by_territory = groups(children, result, "territory_id")
        if not territory.parent_id:
            direct = sum(r["territory_id"] == district_id for r in result)
            by_territory.append(Group(id=None, name="Только район", count=direct))
    else:
        districts = [t for t in ref.territories if t.parent_id is None]
        by_territory = groups(districts, result, "district_id")

    stats = Analytics(total=len(result), menu=menu,
                      category_level="subcategory" if cat else "category",
                      territory_level="child" if territory else "district",
                      by_category=by_category, by_territory=by_territory)
    return result, stats, territory
