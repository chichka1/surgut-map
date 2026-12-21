<script setup>
import {mdiChevronDown,mdiChevronUp,mdiFormatListBulleted,mdiArrowLeft} from '@mdi/js'
import {palette,short} from '../utils/icons'
const s=useCity(), more=ref(false)
const expanded=ref(window.matchMedia('(max-width: 959px) and (orientation: portrait)').matches)
defineEmits(['list'])
const cats=computed(()=>s.result.by_category.map(c=>({...c,color:palette[(s.cat||s.catalog.categories.find(t=>t.id===c.id)).code][0]})))
const areas=computed(()=>s.result.by_territory.map(a=>({...a,label:short(a.name),color:'#1854c9'})).sort((a,b)=>b.count-a.count))
watch(()=>s.areaId,()=>more.value=false)
function chooseCat(id){if(s.cat)s.category(s.catId,s.subId===id?null:id);else s.category(id)}
</script>
<template>
  <aside class="analytics" :class="{expanded,covered:s.selected}" aria-label="Аналитика">
    <button class="only-mobile handle" :aria-expanded="expanded" @click="expanded=!expanded">Аналитика · {{s.result.total}}<Icon :path="expanded?mdiChevronDown:mdiChevronUp"/></button>
    <div class="reports">
      <div class="total">
        <div aria-live="polite"><h2>Найдено объектов</h2><strong>{{s.result.total}}</strong><div class="muted">По всем найденным объектам</div></div>
        <button class="link listing" :disabled="!s.rows.length" @click="$emit('list')"><Icon :path="mdiFormatListBulleted" :size="19"/> Список</button>
      </div>
      <DistrictStats/>
      <section>
        <p v-if="s.sub" class="muted"><button class="link" @click="s.category(s.catId)">{{s.cat.name}}</button> › {{s.sub.name}}</p>
        <h2>{{s.cat?'По подкатегориям':'По категориям'}}</h2>
        <button v-if="s.cat" class="link back" @click="s.category()"><Icon :path="mdiArrowLeft" :size="16"/>Все категории</button>
        <Bars :items="cats" :active="s.subId" @choose="chooseCat"/>
      </section>
      <section>
        <h2>{{s.area?'По микрорайонам':'По районам'}}</h2>
        <button v-if="s.area" class="link back" @click="s.areaId=s.area.parent_id"><Icon :path="mdiArrowLeft" :size="16"/>{{s.area.parent_id?s.district.name:'Все районы'}}</button>
        <Bars :items="s.area||more?areas:areas.slice(0,4)" :active="s.areaId" @choose="id=>s.areaId=s.areaId===id?s.area.parent_id:id"/>
        <button v-if="!s.area" class="link more" :aria-expanded="more" @click="more=!more">
          {{more?'Свернуть':'Показать все '+areas.length+' районов'}} <Icon :path="more?mdiChevronUp:mdiChevronDown" :size="18"/>
        </button>
        <p v-if="s.area&&!s.area.has_geometry" class="muted">Граница пока не определена.</p>
      </section>
    </div>
  </aside>
</template>
