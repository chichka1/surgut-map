// Accumulate equal Gaussian kernels. The reference intensity depends on
// zoom only, so changing filters never rescales the remaining objects.
export const ramp=['#3435dd','#008bff','#00d5c5','#ffe42c','#ff8316','#ef1839','#a0003b']
export function densityLayer(canvas){
  const ctx=canvas.getContext('2d')
  const gradient=ctx.createLinearGradient(0,0,256,0)
  ramp.forEach((c,i)=>gradient.addColorStop(i/(ramp.length-1),c))
  canvas.width=256
  ctx.fillStyle=gradient
  ctx.fillRect(0,0,256,1)
  const palette=ctx.getImageData(0,0,256,1).data
  let field, image
  return (points,width,height,zoom)=>{
    const w=Math.ceil(width/2), h=Math.ceil(height/2)
    if(!w||!h)return
    if(!field||canvas.width!==w||canvas.height!==h){
      canvas.width=w
      canvas.height=h
      field=new Float32Array(w*h)
      image=ctx.createImageData(w,h)
    }
    field.fill(0)
    const sigma=Math.max(4.5,Math.min(12,6+(zoom-11)*1.6))
    const r=Math.ceil(3*sigma), k=-.5/(sigma*sigma)
    for(const point of points){
      const x=point.x/2,y=point.y/2
      if(x<-r||y<-r||x>w+r||y>h+r)continue
      for(let j=Math.max(0,Math.floor(y)-r);j<Math.min(h,y+r+1);j++){
        const dy=(j-y)**2
        for(let i=Math.max(0,Math.floor(x)-r);i<Math.min(w,x+r+1);i++){
          field[j*w+i]+=Math.exp(k*((i-x)**2+dy))
        }
      }
    }
    const peak=Math.max(4,Math.min(18,8*2**((11-zoom)*.8)))
    const pixels=image.data
    for(let i=0;i<field.length;i++){
      const n=field[i],p=i*4
      if(!n){pixels[p+3]=0;continue}
      const offset=4*Math.min(255,Math.round(255*Math.sqrt(n/peak)))
      pixels[p]=palette[offset]
      pixels[p+1]=palette[offset+1]
      pixels[p+2]=palette[offset+2]
      pixels[p+3]=203*(1-Math.exp(-1.9*n))
    }
    ctx.putImageData(image,0,0)
  }
}
