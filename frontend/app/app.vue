<script setup>
import {mdiMapOutline,mdiInformationOutline,mdiClose,mdiMapSearchOutline} from '@mdi/js'
import {palette} from './utils/icons'
const s=useCity(), dialog=ref(''), subset=shallowRef(null)
function showList(rows){subset.value=rows;dialog.value='Список объектов'}
function icon(f){return palette[s.catalog.categories.find(c=>c.id===f.properties.category_id).code]}
onMounted(()=>s.refresh())
</script>
<template>
  <div class="shell" @keydown.esc="!dialog && (s.selected=null)">
    <header>
      <Icon :path="mdiMapOutline" :size="38"/><h1>Объекты Сургута</h1>
      <button @click="dialog='Учебные данные'"><Icon :path="mdiInformationOutline" :size="18"/>Учебные данные</button>
    </header>
    <Filters/>
    <main>
      <VProgressLinear v-if="s.busy" indeterminate absolute color="primary" height="3" style="z-index:6"/>
      <div v-if="s.error" class="notice" role="alert">
        <h2>Не удалось загрузить данные</h2><p>{{s.api?'Проверьте подключение к API.':'Проверьте файлы выборки.'}}</p>
        <button class="link" @click="s.refresh()">Повторить</button>
      </div>
      <template v-if="s.result">
        <div class="map">
          <CityMap @legend="dialog='Категории объектов'" @list="showList"/>
          <div v-if="!s.busy&&!s.rows.length" class="notice" :class="{emptyArea:s.area?.has_geometry}" role="status">
            <Icon :path="mdiMapSearchOutline" :size="34"/><h2>Объекты не найдены</h2>
            <p>Измените запрос или снимите фильтры.</p><button class="link" @click="s.reset()">Сбросить фильтры</button>
          </div>
        </div>
        <Analytics @list="showList(s.rows)"/>
      </template>
    </main>
    <VDialog :model-value="!!dialog" max-width="510" :aria-label="dialog" @update:model-value="dialog=''">
      <div class="dialog">
        <div class="dialog-head"><h2>{{dialog}}</h2><button aria-label="Закрыть" @click="dialog=''"><Icon :path="mdiClose"/></button></div>
        <div v-if="dialog==='Учебные данные'" class="info">
          <p>В выборке 200 объектов Сургута из OpenStreetMap на 18 декабря 2026 года. Для 30 объектов адрес не указан.</p>
          <p>Добавлено 30 вымышленных организаций с условным расположением. Снимите отметку «Синтетические организации», чтобы оставить только реальные объекты.</p>
          <p>Категории отражают назначение зданий. Муниципальная собственность не проверялась.</p>
          <p>Границы районов и микрорайонов предварительные (v13). Для микрорайона XX контур пока не определён.</p>
          <p>{{s.api?'Данные загружаются с сервера.':'Открыта локальная копия данных.'}} © <a href="https://www.openstreetmap.org/copyright/ru" target="_blank" rel="noopener">Участники OpenStreetMap</a> · ODbL</p>
        </div>
        <div v-else-if="dialog==='Категории объектов'">
          <div v-for="c in s.catalog.categories" :key="c.id" class="entry"><Icon :path="palette[c.code][1]" :style="{color:palette[c.code][0]}"/>{{c.name}}</div>
        </div>
        <div v-else class="results">
          <button v-for="f in subset" :key="f.id" class="entry" @click="dialog='';s.open(f)">
            <Icon :path="icon(f)[1]" :style="{color:icon(f)[0]}"/>
            <span>{{f.properties.name}}<small>{{f.properties.synthetic?'Вымышленная организация':f.properties.address||'Адрес не указан'}} · {{f.properties.district}}</small></span>
          </button>
        </div>
      </div>
    </VDialog>
  </div>
</template>
