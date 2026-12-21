<script setup>
import {init,use} from 'echarts/core'
import {BarChart} from 'echarts/charts'
import {GridComponent} from 'echarts/components'
import {SVGRenderer} from 'echarts/renderers'
use([BarChart,GridComponent,SVGRenderer])
const props=defineProps({items:Array,active:Number})
defineEmits(['choose'])
const element=ref(null)
let chart,observer
function render(){
  if(!chart || !element.value.clientWidth) return
  chart.resize()
  chart.setOption({
    animation:false,
    grid:{left:0,top:0,right:0,bottom:0},
    xAxis:{show:false,max:Math.max(1,...props.items.map(i=>i.count))},
    yAxis:{type:'category',show:false,inverse:true,data:props.items.map(i=>i.name)},
    series:[{type:'bar',barWidth:12,showBackground:true,backgroundStyle:{color:'#e9eef5',borderRadius:3},
      data:props.items.map(i=>({value:i.count,itemStyle:{color:i.color,borderRadius:3}}))}]
  },true)
}
onMounted(()=>{
  chart=init(element.value,null,{renderer:'svg'})
  observer=new ResizeObserver(render)
  observer.observe(element.value)
  render()
})
watch(()=>props.items,render,{flush:'post'})
onUnmounted(()=>{observer?.disconnect();chart?.dispose()})
</script>
<template>
  <div class="bars">
    <div ref="element" class="rails" aria-hidden="true"></div>
    <button v-for="i in items" :key="i.id" :disabled="i.id===null" :class="{active:active!=null && active===i.id}" @click="$emit('choose',i.id)">
      <span>{{ i.label || i.name }}</span><strong>{{ i.count }}</strong>
    </button>
  </div>
</template>
