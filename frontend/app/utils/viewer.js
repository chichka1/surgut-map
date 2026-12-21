import {corners,extent} from './projection.mjs'
const url='/surgut.png'
const reverse=([x,y])=>[y,x]
export const maxZoom=15
// Both adapters expose longitude first, using a 512 px world at zoom 0.
export async function viewer(el,redraw,close){
  if(document.createElement('canvas').getContext('webgl2')){
    const gl=await import('maplibre-gl')
    if(!el.isConnected)return
    const map=new gl.Map({container:el,style:{version:8,
      sources:{city:{type:'image',url,coordinates:corners}},
      layers:[{id:'base',source:'city',type:'raster',paint:{'raster-fade-duration':0}}]},
      center:[73.4,61.25],zoom:11,minZoom:9,maxZoom,dragRotate:false,pitchWithRotate:false,
      touchPitch:false,maxPitch:0,attributionControl:false,renderWorldCopies:false,fadeDuration:0})
    map.touchZoomRotate.disableRotation()
    map.keyboard.disableRotation()
    // Use the raster's actual frame, including inertia and animated zoom.
    map.on('render',redraw)
    map.on('click',close)
    return {
      project:p=>map.project(p), zoom:()=>map.getZoom(), resize:()=>map.resize(), destroy:()=>map.remove(),
      focus:(center,zoom,offset=0)=>map.easeTo({center,zoom,offset:[0,offset],duration:300}),
      fit:(pts,padding)=>map.fitBounds(extent(pts),{padding,maxZoom:13.6,duration:0}),
      step:delta=>map.zoomTo(map.getZoom()+delta,{duration:220})
    }
  }
  const L=await import('leaflet')
  if(!el.isConnected)return
  const map=L.map(el,{zoomControl:false,attributionControl:false,zoomSnap:0,zoomAnimation:false,
    minZoom:10,maxZoom:maxZoom+1}).setView([61.25,73.4],12)
  L.imageOverlay(url,[reverse(corners[0]),reverse(corners[2])]).addTo(map)
  map.on('move',redraw).on('click',close)
  return {
    project:p=>map.latLngToContainerPoint(reverse(p)), zoom:()=>map.getZoom()-1,
    resize:()=>map.invalidateSize({animate:false}),destroy:()=>map.remove(),
    focus:(p,z,offset=0)=>map.setView(map.unproject(map.project(reverse(p),z+1).subtract([0,offset]),z+1),z+1,{animate:false}),
    fit:(pts,p)=>map.fitBounds(extent(pts).map(reverse),{paddingTopLeft:[p.left,p.top],paddingBottomRight:[p.right,p.bottom],maxZoom:14.6,animate:false}),
    step:delta=>map.setZoom(map.getZoom()+delta)
  }
}
