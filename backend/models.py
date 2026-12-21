from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    q: str = Field("", max_length=120, description="Фрагмент названия или адреса")
    category_id: int | None = Field(None, gt=0)
    subcategory_id: int | None = Field(None, gt=0)
    territory_id: int | None = Field(None, gt=0)
    demo: bool = False
    working: bool = False


class Entry(BaseModel):
    id: int
    code: str
    name: str
    sort_order: int


class Category(Entry):
    color: str
    icon_key: str


class Subcategory(Entry):
    category_id: int


class Territory(Entry):
    parent_id: int | None
    kind: str
    district_type: str | None
    status: str
    approved: bool
    has_geometry: bool
    source_url: str | None


class Categories(BaseModel):
    categories: list[Category]
    subcategories: list[Subcategory]


class Reference(Categories):
    territories: list[Territory]


class Card(BaseModel):
    source_key: str
    name: str
    address: str | None
    category_id: int
    category: str
    subcategory_id: int
    subcategory: str
    territory_id: int
    territory: str
    district_id: int
    district: str
    synthetic: bool = False
    source_url: str | None
    snapshot_date: date | None
    name_origin: str
    address_origin: str
    ownership_status: str


class Point(BaseModel):
    type: Literal["Point"] = "Point"
    coordinates: tuple[float, float]


class Feature(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: int
    geometry: Point
    properties: Card


class Collection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[Feature]


class Group(BaseModel):
    id: int | None
    name: str
    count: int


class Menu(BaseModel):
    categories: list[Group]
    subcategories: list[Group]


class Analytics(BaseModel):
    total: int
    category_level: Literal["category", "subcategory"]
    territory_level: Literal["district", "child"]
    by_category: list[Group]
    by_territory: list[Group]
    menu: Menu


class Boundary(BaseModel):
    territory_id: int
    approved: bool
    status: str
    source_url: str | None
    geometry: dict | None


class Analysis(Analytics):
    objects: Collection
    boundary: Boundary | None
