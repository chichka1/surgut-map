INSERT INTO categories(code,name,color,icon_key,sort_order) VALUES
('municipal','Муниципальные здания','#195ed4','mdi-bank',1),
('housing','Жилой фонд','#168060','mdi-home-city',2),
('commerce','Коммерческая недвижимость','#a03ab0','mdi-store',3),
('utilities','Коммунальные предприятия','#b6490f','mdi-pipe',4),
('transport','Транспорт','#016a8b','mdi-bus',5),
('industry','Промышленность','#544855','mdi-factory',6)
ON CONFLICT(code) DO UPDATE SET name=excluded.name, color=excluded.color, icon_key=excluded.icon_key, sort_order=excluded.sort_order;

INSERT INTO subcategories(category_id,code,name,sort_order)
SELECT c.id,v.code,v.name,v.ord FROM (VALUES
('municipal','administration','Административные здания',1),
('municipal','schools','Школы',2),
('municipal','kindergartens','Детские сады',3),
('municipal','medicine','Медицина',4),
('municipal','sports','Спорт',5),
('municipal','libraries','Библиотеки',6),
('housing','apartments','Многоквартирные дома',7),
('housing','houses','Индивидуальные дома',8),
('housing','dormitories','Общежития',9),
('commerce','malls','Торговые центры',10),
('commerce','stores','Магазины',11),
('commerce','offices','Офисные здания',12),
('commerce','hotels','Гостиницы',13),
('commerce','dining','Общественное питание',14),
('utilities','water','Водоснабжение',15),
('utilities','sewage','Водоотведение',16),
('utilities','heating','Теплоснабжение',17),
('utilities','waste','Обращение с отходами',18),
('transport','stations','Вокзалы',19),
('transport','depots','Депо',20),
('transport','bus_stations','Автостанции',21),
('transport','parking','Паркинги',22),
('industry','production','Производственные корпуса',23),
('industry','workshops','Мастерские',24),
('industry','warehouses','Промышленные склады',25)
) v(parent,code,name,ord) JOIN categories c ON c.code=v.parent
ON CONFLICT(code) DO UPDATE SET category_id=excluded.category_id, name=excluded.name, sort_order=excluded.sort_order;

-- Insert parents first, then resolve child codes against their persistent IDs.
DO $$
DECLARE roots boolean;
BEGIN
 FOREACH roots IN ARRAY ARRAY[true,false] LOOP
  INSERT INTO territories(code,name,kind,parent_id,district_type,sort_order,status,approved,boundary,metadata)
  SELECT p->>'territory_id',p->>'name',p->>'level',d.id,
    CASE WHEN roots THEN CASE WHEN p->>'territory_id' IN ('D08','D09','D10')
      THEN 'industrial' ELSE 'residential' END END,
    (p->>'sort_order')::int,p->>'status',(p->>'approved')::boolean,
    ST_Multi(ST_GeomFromGeoJSON(NULLIF(g,'null'::jsonb))),p
  FROM (SELECT f->'properties' p,f->'geometry' g FROM areas) a
  LEFT JOIN territories d ON d.code=p->>'parent_id'
  WHERE (p->>'level'='district')=roots
  ON CONFLICT(code) DO UPDATE SET name=excluded.name,kind=excluded.kind,
   parent_id=excluded.parent_id,district_type=excluded.district_type,
   sort_order=excluded.sort_order,status=excluded.status,approved=excluded.approved,
   boundary=excluded.boundary,metadata=excluded.metadata;
 END LOOP;
END $$;

CREATE TEMP VIEW incoming AS
 SELECT line_no,p,t.id AS tid,s.id AS sid,ST_GeomFromGeoJSON(g) AS pt,
        t.boundary,d.boundary AS outer_boundary,d.code AS dc
 FROM (SELECT line_no,f->'properties' p,f->'geometry' g FROM points) x
 LEFT JOIN territories t ON t.code=p->>'territory_code'
 LEFT JOIN territories d ON d.id=coalesce(t.parent_id,t.id)
 LEFT JOIN categories c ON c.name=p->>'category'
 LEFT JOIN subcategories s ON s.category_id=c.id AND s.name=p->>'subcategory';

DO $$
DECLARE bad record;
BEGIN
 SELECT line_no,p->>'source_key' AS key INTO bad FROM incoming
 WHERE sid IS NULL OR tid IS NULL OR dc IS DISTINCT FROM p->>'district_code'
    OR NOT coalesce(ST_Covers(boundary,pt) AND ST_Covers(outer_boundary,pt),false)
 ORDER BY line_no LIMIT 1;
 IF FOUND THEN
   RAISE EXCEPTION 'Invalid reference or coordinates in objects.geojson feature % (%)',bad.line_no,bad.key;
 END IF;
END $$;

INSERT INTO city_objects(source_key,name,address,subcategory_id,territory_id,location,source_url,snapshot_date,metadata)
SELECT p->>'source_key',p->>'name',nullif(btrim(p->>'address'),''),sid,tid,pt,
 p->>'source_url',(p->>'osm_snapshot')::date,
 p - ARRAY['source_key','name','address','category','subcategory','territory_code','district_code',
           'district','micro_code','micro','source_url','osm_snapshot']
FROM incoming
ON CONFLICT(source_key) DO UPDATE SET name=excluded.name,address=excluded.address,
 subcategory_id=excluded.subcategory_id,territory_id=excluded.territory_id,
 location=excluded.location,source_url=excluded.source_url,snapshot_date=excluded.snapshot_date,
 metadata=excluded.metadata;
