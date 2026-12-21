<script setup>
import {mdiClose,mdiChartBar} from '@mdi/js'
import {localAnalysis} from '../utils/local.mjs'
import {short} from '../utils/icons'
const s=useCity(), opened=ref(false), data=shallowRef(null), error=ref(false)
async function show(){
  opened.value=true
  error.value=false
  data.value=null
  const query={q:s.q.trim(),demo:s.demo,category_id:s.catId||undefined,subcategory_id:s.subId||undefined}
  try{
    data.value=!s.area?s.result:s.api?await $fetch(s.api+'/api/v1/analysis',{query,timeout:12000}):localAnalysis(s.dataset,query)
  }catch{error.value=true}
}
const rows=computed(()=>data.value.by_territory.map(t=>{
  const list=data.value.objects.features.filter(f=>f.properties.district_id===t.id)
  return {...t,demo:list.filter(f=>f.properties.synthetic).length,
    counts:s.catalog.categories.map(c=>list.filter(f=>f.properties.category_id===c.id).length)}
}).sort((a,b)=>b.count-a.count))
const heads=['Здания','Жильё','Бизнес','ЖКХ','Транспорт','Пром.']
</script>
<template>
  <div class="stats-tools">
    <label><input v-model="s.demo" type="checkbox"/> Синтетические организации (+30)</label>
    <button class="link" @click="show"><Icon :path="mdiChartBar" :size="18"/>Сравнить районы</button>
  </div>
  <VDialog v-model="opened" max-width="950" aria-label="Статистика по районам">
    <div class="dialog">
      <div class="dialog-head"><h2>Статистика по районам</h2><button aria-label="Закрыть" @click="opened=false"><Icon :path="mdiClose"/></button></div>
      <p class="muted">Все районы Сургута с учётом поиска и категории. Доля рассчитана от общего числа найденных объектов по городу.</p>
      <div v-if="data" class="matrix">
        <table>
          <thead><tr><th>Район</th><th>Всего</th><th>Доля</th><th v-if="s.demo">Из них<br>синтетических</th>
            <th v-for="(c,i) in s.catalog.categories" :key="c.id" :title="c.name">{{heads[i]}}</th>
          </tr></thead>
          <tbody><tr v-for="r in rows" :key="r.id" :class="{active:s.district?.id===r.id}">
            <th><button class="link" @click="s.areaId=r.id;opened=false">{{short(r.name)}}</button></th>
            <td><b>{{r.count}}</b></td><td>{{data.total?(100*r.count/data.total).toFixed(1).replace('.',',')+'%':'—'}}</td>
            <td v-if="s.demo">{{r.demo}}</td><td v-for="(n,j) in r.counts" :key="j">{{n}}</td>
          </tr></tbody>
          <tfoot><tr><th>Сургут</th><td>{{data.total}}</td><td>{{data.total?'100%':'—'}}</td>
            <td v-if="s.demo">{{rows.reduce((n,r)=>n+r.demo,0)}}</td>
            <td v-for="(c,i) in s.catalog.categories" :key="c.id">{{rows.reduce((n,r)=>n+r.counts[i],0)}}</td>
          </tr></tfoot>
        </table>
      </div>
      <button v-else-if="error" class="link" @click="show">Повторить загрузку</button>
      <p v-else>Загрузка…</p>
    </div>
  </VDialog>
</template>
<style scoped>
.stats-tools{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;margin-top:10px;gap:8px;font-size:13px}
label{display:flex;align-items:center;gap:6px;cursor:pointer}
input{accent-color:var(--blue);width:16px;height:16px}
.matrix{overflow:auto;margin-top:14px;max-height:55dvh}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:13px;font-variant-numeric:tabular-nums}
td,th{padding:10px 8px;text-align:right;border-bottom:1px solid var(--line)}
th:first-child,th button{text-align:left}
th:first-child{position:sticky;left:0;background:white;min-width:145px}
thead th,tfoot td,tfoot th:first-child,thead th:first-child{background:#edf4ff;font-weight:600}
thead th{position:sticky;top:0;z-index:1}
thead th:first-child{z-index:2}
tbody th{font-weight:500}
</style>
