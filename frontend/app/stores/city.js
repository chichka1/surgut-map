import {defineStore} from 'pinia'
import {localAnalysis} from '../utils/local.mjs'

export const useCity = defineStore('city', ()=>{
  const base=useRuntimeConfig().public.apiBase.replace(/\/$/,'')
  const api=base==='same-origin'?window.location.origin:base
  const catalog=shallowRef(null), result=shallowRef(null), busy=ref(true), error=ref(false)
  const q=ref(''), catId=ref(null), subId=ref(null), areaId=ref(null)
  const heat=ref(false), selected=shallowRef(null), borders=ref(false), resetKey=ref(0)
  const cat=computed(()=>catalog.value?.categories.find(c=>c.id===catId.value))
  const sub=computed(()=>catalog.value?.subcategories.find(s=>s.id===subId.value))
  const area=computed(()=>catalog.value?.territories.find(t=>t.id===areaId.value))
  const district=computed(()=>catalog.value?.territories.find(t=>t.id===(area.value?.parent_id||areaId.value)))
  const rows=computed(()=>result.value?.objects.features||[])
  const demo=ref(true)
  const dataset=computed(()=>!api&&demo.value&&catalog.value?{...catalog.value,features:[...catalog.value.features,...catalog.value.demo]}:catalog.value)
  let seq=0, timer, request
  function refresh(delay=0){
    const token=++seq
    clearTimeout(timer)
    request?.abort()
    busy.value=true
    error.value=false
    selected.value=null
    timer=setTimeout(async()=>{
      request=new AbortController()
      const options={signal:request.signal,timeout:12000,retry:0}
      try {
        if(!catalog.value){
          const refData=await $fetch(api?api+'/api/v1/reference':'/snapshot.json',options)
          if(token!==seq) return
          catalog.value=refData
        }
        const query={q:q.value.trim(),demo:demo.value,working:true,category_id:catId.value||undefined,
          subcategory_id:subId.value||undefined,territory_id:areaId.value||undefined}
        const data=api?await $fetch(api+'/api/v1/analysis',{...options,query}):localAnalysis(dataset.value,query)
        if(token===seq) result.value=data
      }catch{
        if(token===seq){error.value=true; result.value=null}
      }finally{if(token===seq)busy.value=false}
    },delay)
  }
  watch([q,catId,subId,areaId,resetKey,demo],([text],[old])=>refresh(text && text!==old?300:0))
  function category(id=null,child=null){catId.value=id;subId.value=child}
  function reset(){q.value='';category();areaId.value=null;selected.value=null;resetKey.value++}
  function open(f){heat.value=false;selected.value=f}
  function mode(value){heat.value=value;selected.value=null}
  return {api,catalog,result,busy,error,q,catId,subId,areaId,area,district,cat,sub,rows,
    selected,heat,borders,refresh,category,reset,open,mode,demo,dataset}
})
