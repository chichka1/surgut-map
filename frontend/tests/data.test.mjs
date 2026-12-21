import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {localAnalysis} from '../app/utils/local.mjs'
import {extent,corners} from '../app/utils/projection.mjs'
const data=JSON.parse(readFileSync(new URL('../public/snapshot.json',import.meta.url)))
const run=(q={})=>localAnalysis(data,q)
const sum=items=>items.reduce((n,r)=>n+r.count,0)
test('Контрольные значения выборки и группировка',()=>{
  const all=run()
  assert.equal(all.total,200)
  assert.deepEqual(all.by_category.map(c=>c.count),[60,50,40,20,18,12])
  assert.equal(all.by_territory.length,10)
  assert.equal(sum(all.by_territory),200)
  assert.equal(data.features.filter(f=>!f.properties.address).length,30)
  assert.equal(data.territories.filter(t=>t.parent_id).length,78)
  assert.deepEqual(data.territories.filter(t=>!t.has_geometry).map(t=>t.code),['D09-08'])
})
test('Вложенный выбор сохраняет альтернативы в меню',()=>{
  const group=run({category_id:1,subcategory_id:1})
  assert.equal(group.total,8)
  assert.equal(group.by_category.length,6)
  assert.equal(sum(group.by_category),8)
  assert.equal(sum(group.menu.categories),200)
  assert.equal(sum(group.menu.subcategories),200)
})
test('Поиск и территория работают одновременно',()=>{
  for(const f of data.features){
    const p=f.properties
    const response=run({q:(p.address||p.name).toUpperCase(),territory_id:p.territory_id,category_id:p.category_id,subcategory_id:p.subcategory_id})
    assert.ok(response.objects.features.some(g=>g.id===f.id))
    assert.equal(sum(response.by_territory),response.total)
  }
  assert.equal(run({q:'abcdef000xyz'}).total,0)
})
test('Все районы, включая объекты без микрорайона',()=>{
  let direct=0
  for(const t of run().by_territory){
    const district=run({territory_id:t.id})
    assert.equal(district.total,t.count)
    assert.equal(sum(district.by_territory),t.count)
    direct+=district.by_territory.find(r=>r.id===null).count
  }
  assert.equal(direct,13)
})
test('Все точки попадают на подложку',()=>{
  const [[west,south],[east,north]]=extent(corners)
  for(const {geometry:{coordinates:[x,y]}} of data.features) assert.ok(x>west&&x<east&&y>south&&y<north)
})
