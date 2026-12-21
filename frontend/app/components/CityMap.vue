<script setup>
import Supercluster from 'supercluster'
import {densityLayer,ramp} from '../utils/density'
import {vectorLayer} from '../utils/vector'
const vector=ref()
let paintMap,paintHeat
import {mdiPlus,mdiMinus,mdiFitToScreenOutline,mdiLayersOutline,mdiClose,mdiFormatListBulleted,mdiOpenInNew} from '@mdi/js'
import {viewer,maxZoom} from '../utils/viewer'
import {lonLat} from '../utils/projection.mjs'
import {palette} from '../utils/icons'
const emit=defineEmits(['list','legend'])
const s=useCity(), surface=ref(), canvas=ref(), pins=shallowRef([]), labels=shallowRef([]), paths=shallowRef([])
const selected=computed(()=>s.selected?.properties)
const showOutline=computed(()=>!!s.area||s.borders)
const scale=ref({}), anchor=ref({}), failed=ref(false)
let map, index, observer, streets=[], outlines={}, frame, zoomBucket
function clusters(zoom){
  // Account for fractional zoom so the distance between icons stays in screen pixels.
  const bucket=Math.floor(zoom*8)/8
  if(!index || zoomBucket!==bucket){
    const points=s.selected?s.rows.filter(f=>f.id!==s.selected.id):s.rows
    zoomBucket=bucket
    const radius=36/2**(bucket-Math.floor(bucket))
    index=new Supercluster({radius,extent:512,maxZoom}).load(points)
  }
  return index.getClusters([-180,-85,180,85],Math.floor(zoom))
}
const colors=computed(()=>Object.fromEntries(s.catalog.categories.map(c=>[c.id,palette[c.code]])))
function activate(f){
  const p=f.properties
  if(!p.cluster) return s.open(f)
  s.selected=null
  const z=index.getClusterExpansionZoom(p.cluster_id)
  if(z>maxZoom || map.zoom()>=maxZoom-.01) return emit('list',index.getLeaves(p.cluster_id,Infinity))
  map.focus(f.geometry.coordinates,Math.min(maxZoom,z+.25))
}
function fit(){
  if(!map) return
  s.selected=null
  const points=s.rows.length?s.rows:s.catalog.features||[]
  const geom=s.area?(s.api?s.result.boundary?.geometry:outlines[s.area.code]):null
  const coords=(geom?s.rows:points).map(f=>f.geometry.coordinates)
  if(geom) coords.push(...geom.coordinates.flat(geom.type==='Polygon'?1:2))
  if(!coords.length) return
  const pad=Math.min(48,Math.round(surface.value.clientHeight*.15))
  map.fit(coords,{left:pad,right:pad,top:pad+20,bottom:pad})
  schedule()
}
function update(){
  index=null
  fit()
}
function focus(){
  if(!map||!s.selected)return
  map.focus(s.selected.geometry.coordinates,Math.max(13.5,map.zoom()),window.innerWidth<960?-80:108)
}
function schedule(){cancelAnimationFrame(frame);frame=requestAnimationFrame(draw)}
function draw(){
  if(!map||!surface.value)return
  const w=surface.value.clientWidth,h=surface.value.clientHeight,z=map.zoom()
  const project=map.project
  paintMap?.(project,w,h)
  const inside=({x,y})=>x>=-30&&y>=-30&&x<w+30&&y<h+30
  const pos=({x,y})=>({left:x+'px',top:y+'px'})
  const mpp=40075016.686*Math.cos(61.25*Math.PI/180)/(512*2**z)
  const meters=[5000,2000,1000,500,200,100,50,20,10].find(d=>d/mpp<=105)||10
  scale.value={width:meters/mpp+'px',title:meters>=1000?meters/1000+' км':meters+' м'}
  const visible=[]
  for(const [x,y,a,name] of streets){
    const p=project(lonLat(x,y))
    if(!inside(p)||visible.some(l=>Math.abs(p.x-l.x)<145&&Math.abs(p.y-l.y)<65)) continue
    visible.push({x:p.x,y:p.y,name,style:{...pos(p),transform:'translate(-50%,-50%) rotate('+a+'deg)'}})
  }
  labels.value=visible
  const lines=[]
  if(showOutline.value){
    for(const t of s.area?[s.area]:s.catalog.territories.filter(t=>!t.parent_id)){
      const geo=s.area && s.api?s.result.boundary?.geometry:outlines[t.code]
      if(!geo)continue
      const rings=geo.type==='Polygon'?geo.coordinates:geo.coordinates.flat()
      lines.push(rings.map(r=>'M'+r.map(c=>{const p=project(c);return p.x.toFixed(1)+','+p.y.toFixed(1)}).join('L')+'Z').join(' '))
    }
  }
  paths.value=lines
  if(s.heat){
    paintHeat??=densityLayer(canvas.value)
    paintHeat(s.rows.map(f=>project(f.geometry.coordinates)),w,h,z)
    pins.value=[]
  }else{
    const features=clusters(z)
    pins.value=features.map(f=>{
      const p=project(f.geometry.coordinates)
      if(!inside(p))return null
      const [color,icon]=colors.value[f.properties.category_id]||[]
      return {f,style:{...pos(p),backgroundColor:color},icon,n:f.properties.point_count}
    }).filter(Boolean)
  }
  if(s.selected){
    const p=project(s.selected.geometry.coordinates)
    anchor.value=pos(p)
  }
}
watch(()=>s.rows,update)
watch(()=>s.borders,()=>{if(s.area && !s.selected)fit();schedule()})
watch(()=>s.heat,schedule)
watch(()=>s.selected,()=>{index=null;focus();schedule()})
function esc(e){if(e.key==='Escape')s.selected=null}
onMounted(async()=>{
  window.addEventListener('keydown',esc)
  try {
    map=await viewer(surface.value,draw,()=>s.selected=null)
    if(!map)return
    update()
    observer=new ResizeObserver(()=>{map.resize();if(s.selected)focus();else fit()})
    observer.observe(surface.value)
    ;[streets,outlines,paintMap]=await Promise.all([
      $fetch('/streets.json'),$fetch(s.api?s.api+'/api/v1/districts?working=true':'/boundaries.json'),
      vectorLayer(vector.value).catch(err=>{console.warn('Используется растровая карта',err)})
    ])
    if(s.area && !s.selected)fit()
    schedule()
  }catch(e){failed.value=true;console.error(e)}
})
onBeforeUnmount(()=>{window.removeEventListener('keydown',esc);observer?.disconnect();map?.destroy();cancelAnimationFrame(frame)})
</script>
<template>
  <div ref="surface" class="surface" aria-label="Карта Сургута"></div>
  <div class="overlays" :class="{density:s.heat}">
    <div ref="vector" class="vector" aria-hidden="true"></div>
    <canvas v-show="s.heat" ref="canvas"></canvas>
    <svg v-if="showOutline" width="100%" height="100%" class="outlines" :class="{chosen:s.area}"><path v-for="(d,i) in paths" :key="i" :d="d"/></svg>
    <span v-for="l in labels" :key="l.name" class="street" :style="l.style">{{l.name}}</span>
    <button v-for="p in pins" :key="(p.n?'c':'p')+p.f.id" class="pin" :class="{cluster:p.n}"
      :style="p.style" :title="p.n?'Объектов в группе · '+p.n:p.f.properties.name" :aria-label="p.n?'Объектов в группе · '+p.n:p.f.properties.name" @click="activate(p.f)">
      <template v-if="p.n">{{p.n}}</template><Icon v-else :path="p.icon" :size="18"/>
    </button>
    <div v-if="selected" class="tip" :style="anchor">
      <div class="dot" :style="{background:colors[selected.category_id][0]}"></div>
      <article class="card">
        <button class="dismiss" aria-label="Закрыть карточку" @click="s.selected=null"><Icon :path="mdiClose"/></button>
        <h3>{{selected.name}}</h3>
        <p v-if="selected.synthetic" class="demo-note">Вымышленная организация · точка условная</p>
        <p v-else>{{selected.address||'Адрес не указан'}}</p>
        <small>{{selected.category}} · {{selected.subcategory}}</small>
        <p>{{selected.district}}<br v-if="selected.territory_id!==selected.district_id"/>{{selected.territory_id!==selected.district_id?selected.territory:''}}</p>
        <a v-if="selected.source_url" :href="selected.source_url" target="_blank" rel="noopener">OpenStreetMap <Icon :path="mdiOpenInNew" :size="14"/></a>
      </article>
    </div>
  </div>
  <div class="switch">
    <button v-for="(title,i) in ['Объекты','Тепловая карта']" :key="title" :aria-pressed="s.heat===!!i" @click="s.mode(!!i)">{{title}}</button>
  </div>
  <div class="tools">
    <button title="Приблизить" @click="map?.step(1)"><Icon :path="mdiPlus" :size="24"/></button>
    <button title="Отдалить" @click="map?.step(-1)"><Icon :path="mdiMinus" :size="24"/></button>
    <button title="Показать все найденные" @click="fit"><Icon :path="mdiFitToScreenOutline"/></button>
    <button v-if="!s.area" title="Границы всех районов" :aria-pressed="s.borders" @click="s.borders=!s.borders"><Icon :path="mdiLayersOutline"/></button>
    <button title="Легенда" class="only-mobile" @click="emit('legend')"><Icon :path="mdiFormatListBulleted"/></button>
  </div>
  <div class="keys">
    <div v-if="showOutline">{{s.area&&!s.area.has_geometry?'Контур не определён':'Рабочие границы v13'}}</div>
    <div v-if="s.heat" class="heatkey">Реже <i :style="{background:'linear-gradient(to right,'+ramp.join(',')+')'}"></i> Плотнее</div>
    <div class="scale">{{scale.title}}<div :style="{width:scale.width}"></div></div>
  </div>
  <div class="credits"><a href="https://openfreemap.org/" target="_blank">OpenFreeMap</a> © <a href="https://openmaptiles.org/" target="_blank">OpenMapTiles</a> © <a href="https://www.openstreetmap.org/copyright/ru" target="_blank">OpenStreetMap</a></div>
  <div v-if="failed" class="notice" role="alert">Не удалось загрузить карту</div>
</template>
