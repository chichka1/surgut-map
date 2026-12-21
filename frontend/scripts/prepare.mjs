import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
const root = new URL('../', import.meta.url)
const read = file => readFileSync(new URL(file, root), 'utf8').replace(/^\uFEFF/, '')
const seed = read('../db/002_load.sql')
const categories = [...seed.matchAll(/\('([a-z]+)','([^']+)','(#[0-9a-f]+)','([^']+)',(\d+)\)/g)]
  .map(([,code,name,color,icon_key,i])=>({id:+i,code,name,color,icon_key,sort_order:+i}))
const subcategories = [...seed.matchAll(/\('([a-z]+)','([a-z_]+)','([^']+)',(\d+)\)/g)]
  .map(([,parent,code,name,i])=>({id:+i,code,name,category_id: categories.find(c=>c.code===parent).id,sort_order:+i}))
if (categories.length!==6 || subcategories.length!==25) throw Error('Проверьте справочники в db/002_load.sql')
const areas = JSON.parse(read('../data/territories.geojson')).features
const idFor = code => code ? areas.findIndex(a=>a.id===code)+1 : null
const boundaries = {}
const territories = areas.map(({id:code,properties:p,geometry},i)=>{
  boundaries[code] = geometry
  return {id:i+1,code,name:p.name,sort_order:p.sort_order,parent_id:idFor(p.parent_id),kind:p.level,
    district_type:p.parent_id?null:(code>='D08'?'industrial':'residential'),approved:p.approved,
    status:p.status,source_url:p.source_url||p.osm_url||p.plan_url,has_geometry:!!geometry}
})
const features = JSON.parse(read('../data/objects.geojson')).features.map(({properties:p,geometry},i)=>{
  const category_id=categories.find(c=>c.name===p.category).id
  const subcategory_id=subcategories.find(s=>s.name===p.subcategory && s.category_id===category_id).id
  const territory_id=idFor(p.territory_code), district_id=idFor(p.district_code)
  if(!territory_id || !district_id) throw Error(p.source_key)
  return {type:'Feature',id:i+1,geometry,properties:{...p,category_id,subcategory_id,territory_id,district_id,
    territory:p.micro||p.district,snapshot_date:p.osm_snapshot}}
})
const demo=JSON.parse(read('../data/demo.json')).map(({coordinates,name,code,subcategory},i)=>{
  const t=territories.find(t=>t.code===code)
  const district=territories.find(r=>r.id===(t.parent_id||t.id))
  const sub=subcategories.find(c=>c.id===subcategory)
  const cat=categories.find(c=>c.id===sub.category_id)
  return {type:'Feature',id:features.length+i+1,geometry:{type:'Point',coordinates},
    properties:{name,synthetic:true,address:null,category_id:cat.id,category:cat.name,
      subcategory_id:sub.id,subcategory:sub.name,territory_id:t.id,territory:t.name,
      district_id:district.id,district:district.name}}
})
mkdirSync(new URL('public/',root),{recursive:true})
for (const [file,data] of Object.entries({snapshot:{categories,subcategories,territories,features,demo},boundaries}))
  writeFileSync(new URL('public/'+file+'.json',root),JSON.stringify(data))
