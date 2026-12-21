<script setup>
import {mdiMagnify,mdiChevronDown,mdiChevronRight,mdiClose,mdiTuneVariant,mdiCheck} from '@mdi/js'
import {palette} from '../utils/icons'
const s=useCity(), opened=ref(''), mobile=ref(false), branch=ref(null), term=ref(''), root=ref(), input=ref()
const geo=computed(()=>opened.value==='areas')
const all=computed(()=>geo.value?'Все районы':'Все категории')
const list=computed(()=>{
  if(!s.catalog) return []
  const {categories,subcategories,territories}=s.catalog
  const search=term.value.trim().toLowerCase().replace(/[-–]/g,'–')
  const matches=x=>x.name.toLowerCase().includes(search)
  return (geo.value?territories.filter(a=>!a.parent_id):categories).map(item=>{
    const children=geo.value?territories.filter(a=>a.parent_id===item.id):subcategories.filter(c=>c.category_id===item.id)
    return {item,children:search?children.filter(matches):children}
  }).filter(({item,children})=>matches(item)||children.length)
})
function close(){opened.value='';mobile.value=false}
function toggle(key){
  opened.value=opened.value===key?'':key
  term.value=''
  branch.value=geo.value?s.district?.id:s.catId
  if(geo.value) nextTick(()=>input.value?.focus())
}
function choose(id=null,child=null){
  if(geo.value) s.areaId=child||id
  else s.category(id,child)
  close()
}
function count(id,key='categories'){return s.result?.menu[key].find(c=>c.id===id)?.count}
function outside(e){if(!root.value.contains(e.target))close()}
onMounted(()=>document.addEventListener('pointerdown',outside))
onBeforeUnmount(()=>document.removeEventListener('pointerdown',outside))
</script>
<template>
  <div ref="root" class="filters" @keydown.esc.stop="close" @focusout="e=>{if(e.relatedTarget) outside({target:e.relatedTarget})}">
    <label class="search field"><Icon :path="mdiMagnify" :size="24"/>
      <input v-model="s.q" type="search" placeholder="Название или адрес" aria-label="Название или адрес" maxlength="120" @focus="close"/>
    </label>
    <button class="only-mobile filter-toggle" :class="{active:mobile}" @click="mobile=!mobile;opened=''"><Icon :path="mdiTuneVariant"/>Фильтры</button>
    <div v-if="s.cat || s.area" class="only-mobile chips">
      <button v-if="s.cat" @click="s.category()">{{s.sub?.name||s.cat.name}} <Icon :path="mdiClose" :size="16"/></button>
      <button v-if="s.area" @click="s.areaId=null">{{s.area.name}} <Icon :path="mdiClose" :size="16"/></button>
    </div>
    <div class="filter-options" :class="{visible:mobile}">
      <div v-for="key in ['cats','areas']" :key="key" class="picker">
        <button class="field" :aria-expanded="opened===key" :disabled="!s.catalog" @click="toggle(key)">
          <span>{{key==='areas'?s.area?.name||'Район или микрорайон':s.sub?.name||s.cat?.name||'Все категории'}}</span>
          <Icon :path="mdiChevronDown"/>
        </button>
        <div v-if="opened===key" class="menu">
          <label v-if="geo" class="search field"><Icon :path="mdiMagnify"/><input :ref="el=>input=el" v-model="term" placeholder="Район, номер или название" aria-label="Поиск территории"/></label>
          <button class="link all" @click="choose()">{{all}}</button>
          <p v-if="!list.length" class="muted">Территория не найдена</p>
          <div v-for="{item,children} in list" :key="item.id">
            <div class="tree" :class="{active:item.id===(geo?s.areaId:s.catId)}">
              <button v-if="children.length && !term" :aria-label="'Подразделы · '+item.name" :aria-expanded="branch===item.id" @click="branch=branch===item.id?null:item.id">
                <Icon :path="branch===item.id?mdiChevronDown:mdiChevronRight"/>
              </button>
              <button @click="choose(item.id)">
                <Icon v-if="!geo" :path="palette[item.code][1]" :style="{color:palette[item.code][0]}" :size="18"/>
                {{item.name}}<b v-if="!geo">{{count(item.id)}}</b>
              </button>
            </div>
            <template v-if="term||branch===item.id">
              <button v-for="c in children" :key="c.id" class="child" :class="{active:c.id===(geo?s.areaId:s.subId)}" @click="choose(item.id,c.id)">
                {{c.name}}<b v-if="!geo">{{count(c.id,'subcategories')}}</b>
                <Icon v-else-if="c.id===s.areaId" :path="mdiCheck" :size="18"/>
              </button>
            </template>
          </div>
        </div>
      </div>
      <button class="link reset" @click="s.reset();close()">Сбросить</button>
    </div>
  </div>
</template>
