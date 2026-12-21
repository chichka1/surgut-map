function groups(items, rows, key) {
  const sums = new Map()
  for (const {properties:p} of rows) sums.set(p[key], (sums.get(p[key]) || 0)+1)
  return items.map(({id,name})=>({id,name,count:sums.get(id)||0}))
}

// Match /api/v1/analysis when browsing the packaged OSM snapshot.
export function localAnalysis(ref, {q='',category_id,subcategory_id,territory_id}) {
  const {categories,subcategories,territories,features}=ref
  const t=territories.find(t=>t.id===territory_id)
  const cat=category_id || subcategories.find(s=>s.id===subcategory_id)?.category_id
  const text=q.trim().toLowerCase()
  const scope=features.filter(({properties:p})=>
    (!t || t.id===p.district_id || t.id===p.territory_id) &&
    [p.name,p.address||''].some(v=>v.toLowerCase().includes(text)))
  const rows=scope.filter(({properties:p})=>(!cat||cat===p.category_id) &&
    (!subcategory_id||subcategory_id===p.subcategory_id))
  const menu={categories:groups(categories,scope,'category_id'), subcategories:groups(subcategories,scope,'subcategory_id')}
  const parent=t?.parent_id || t?.id || null
  const by_territory=groups(territories.filter(r=>r.parent_id===parent),rows,t?'territory_id':'district_id')
  if(t && !t.parent_id) by_territory.push({id:null,name:'Только район',count:rows.filter(r=>r.properties.territory_id===t.id).length})
  return {total:rows.length,menu,by_territory,objects:{type:'FeatureCollection',features:rows},
    by_category:cat?groups(subcategories.filter(s=>s.category_id===cat),rows,'subcategory_id'):menu.categories}
}
