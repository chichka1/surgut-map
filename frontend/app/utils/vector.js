import {corners} from './projection.mjs'

// A separate tree keeps the original cartographic stylesheet local to the SVG.
export async function vectorLayer(host){
  const response=await fetch('/surgut.svg')
  if(!response.ok) throw Error('Подложка недоступна')
  const svg=new DOMParser().parseFromString(await response.text(),'image/svg+xml').documentElement
  if(svg.localName!=='svg') throw Error('Ошибка формата карты')
  svg.setAttribute('width','100%')
  svg.setAttribute('height','100%')
  svg.setAttribute('preserveAspectRatio','none')
  host.attachShadow({mode:'open'}).append(svg)
  return (project,width,height)=>{
    const start=project(corners[0]),end=project(corners[2])
    const dx=4096/(end.x-start.x),dy=2420/(end.y-start.y)
    svg.setAttribute('viewBox',[-298-start.x*dx,-75-start.y*dy,width*dx,height*dy].join(' '))
  }
}
