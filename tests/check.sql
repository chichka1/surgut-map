SET search_path = surgut, public;
DO $$
BEGIN
 IF (SELECT count(*) FROM categories)<>6 OR (SELECT count(*) FROM subcategories)<>25
 OR (SELECT count(*) FROM territories)<>88 OR (SELECT count(boundary) FROM territories)<>87
 OR (SELECT count(*) FROM territories WHERE kind='district')<>10
 OR NOT EXISTS (SELECT FROM territories WHERE code='D09-08' AND boundary IS NULL)
 OR (SELECT count(*) FROM city_objects)<>200 OR (SELECT count(address) FROM city_objects)<>170
 OR (SELECT count(*) FROM object_details)<>200 OR (SELECT count(micro_code) FROM object_details)<>187
 OR (SELECT count(DISTINCT district_code) FROM object_details)<>10
 OR (SELECT count(DISTINCT micro_code) FROM object_details)<>76
 OR (SELECT array_agg(n ORDER BY sort_order) FROM
    (SELECT c.sort_order,count(o.id) n FROM categories c LEFT JOIN object_details o
     ON c.code=o.category_code GROUP BY c.sort_order) q) IS DISTINCT FROM ARRAY[60,50,40,20,18,12]::bigint[]
 THEN RAISE EXCEPTION 'Unexpected totals for v13 / OSM v1'; END IF;
 IF EXISTS (SELECT FROM object_details o JOIN territories t ON t.id=o.territory_id
 JOIN territories d ON d.code=o.district_code
 WHERE NOT coalesce(ST_Covers(t.boundary,o.location) AND ST_Covers(d.boundary,o.location),false))
 THEN RAISE EXCEPTION 'Point outside assigned territory'; END IF;
END $$;
SELECT postgis_lib_version(),count(*) AS objects,count(address) AS with_address,
 count(DISTINCT district_code) AS districts, count(DISTINCT micro_code) AS covered,
 md5(string_agg(id::text||':'||source_key,',' ORDER BY id)) AS id_check
 FROM object_details;
