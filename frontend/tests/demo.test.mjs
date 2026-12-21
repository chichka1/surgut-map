import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {localAnalysis} from '../app/utils/local.mjs'
const read=name=>JSON.parse(readFileSync(new URL('../public/'+name+'.json',import.meta.url)))
const d=read('snapshot'), b=read('boundaries')
function inside([x,y],g){
  return (g.type==='Polygon'?[g.coordinates]:g.coordinates).some(poly=>poly.reduce((inside,ring)=>{
    for(let i=1;i<ring.length;i++){
      const [a,c]=ring[i-1],[u,v]=ring[i]
      if((c>y)!=(v>y)&&x<(u-a)*(y-c)/(v-c)+a)inside=!inside
    }
    return inside
  },false))
}
test('Учебные точки находятся внутри своих территорий и районов',()=>{
  for(const f of d.demo){
    assert.ok(f.properties.synthetic)
    for(const id of [f.properties.district_id,f.properties.territory_id]){
      assert.ok(inside(f.geometry.coordinates,b[d.territories.find(t=>t.id===id).code]))
    }
  }
})
test('Каждый район получает три учебные точки',()=>{
  const all=localAnalysis({...d,features:[...d.features,...d.demo]}, {})
  assert.equal(all.total,230)
  localAnalysis(d,{}).by_territory.forEach((r,i)=>assert.equal(all.by_territory[i].count,r.count+3))
})
