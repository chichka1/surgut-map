CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS surgut;
SET LOCAL search_path = surgut, public;

CREATE TABLE IF NOT EXISTS categories (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code varchar(40) UNIQUE NOT NULL,
 name varchar(100) UNIQUE NOT NULL CHECK (btrim(name) <> ''),
 color varchar(7) NOT NULL CHECK (color ~ '^#[0-9a-fA-F]{6}$'),
 icon_key varchar(40) NOT NULL,
 sort_order integer NOT NULL CHECK (sort_order >= 0)
);

CREATE TABLE IF NOT EXISTS subcategories (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 category_id integer NOT NULL REFERENCES categories,
 code varchar(40) UNIQUE NOT NULL,
 name varchar(100) NOT NULL CHECK (btrim(name) <> ''),
 sort_order integer NOT NULL CHECK (sort_order >= 0),
 UNIQUE(category_id,name)
);

CREATE TABLE IF NOT EXISTS territories (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code varchar(64) UNIQUE NOT NULL,
 name varchar(100) NOT NULL CHECK (btrim(name) <> ''),
 parent_id integer,
 kind text NOT NULL CHECK (kind IN ('district','microdistrict','quarter','settlement','zone')),
 district_type text CHECK (district_type IN ('residential','industrial')),
 parent_kind text GENERATED ALWAYS AS ('district'::text) STORED,
 UNIQUE (id,kind),
 FOREIGN KEY (parent_id,parent_kind) REFERENCES territories(id,kind),
 CHECK ((kind='district') = (parent_id IS NULL)),
 CHECK ((kind='district') = (district_type IS NOT NULL)),
 UNIQUE NULLS NOT DISTINCT(parent_id,kind,name),
 sort_order integer NOT NULL CHECK (sort_order >= 0),
 status text NOT NULL,
 approved boolean NOT NULL DEFAULT false,
 boundary geometry(MultiPolygon,4326),
 metadata jsonb NOT NULL,
 CHECK (boundary IS NULL OR (NOT ST_IsEmpty(boundary) AND ST_IsValid(boundary))),
 CHECK (NOT approved OR boundary IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS city_objects (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 source_key varchar(64) UNIQUE NOT NULL CHECK (btrim(source_key) <> ''),
 name varchar(200) NOT NULL CHECK (btrim(name) <> ''),
 address varchar(300) CHECK (btrim(address) <> ''),
 subcategory_id integer NOT NULL REFERENCES subcategories,
 territory_id integer NOT NULL REFERENCES territories,
 location geometry(Point,4326) NOT NULL,
 source_url text NOT NULL,
 snapshot_date date NOT NULL,
 metadata jsonb NOT NULL,
 CHECK (NOT ST_IsEmpty(location) AND ST_X(location) BETWEEN -180 AND 180 AND ST_Y(location) BETWEEN -90 AND 90)
);
CREATE INDEX IF NOT EXISTS city_objects_sub ON city_objects(subcategory_id);
CREATE INDEX IF NOT EXISTS city_objects_territory ON city_objects(territory_id);
CREATE INDEX IF NOT EXISTS city_objects_location ON city_objects USING gist(location);
CREATE INDEX IF NOT EXISTS territories_boundary ON territories USING gist(boundary);
CREATE OR REPLACE VIEW object_details AS
 SELECT o.*, c.code AS category_code, c.name AS category, s.code AS subcategory_code,
 s.name AS subcategory, t.code AS territory_code, t.name AS territory,
 d.code AS district_code, d.name AS district, d.district_type,
 CASE WHEN t.parent_id IS NOT NULL THEN t.code END AS micro_code
 FROM city_objects o JOIN subcategories s ON s.id=o.subcategory_id
 JOIN categories c ON c.id=s.category_id JOIN territories t ON t.id=o.territory_id
 JOIN territories d ON d.id=coalesce(t.parent_id,t.id);
