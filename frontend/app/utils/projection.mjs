// Inverse of the v13 drawing's local Web Mercator transform.
export function lonLat(x,y) {
  return [(x+815200.03)/11131.949,Math.atan(Math.sinh((869770.313-y)/11131.9531*Math.PI/180))*180/Math.PI]
}
export const corners=[lonLat(-298,-75),lonLat(3798,-75),lonLat(3798,2345),lonLat(-298,2345)]
export function extent(points){
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1])
  return [[Math.min(...xs),Math.min(...ys)],[Math.max(...xs),Math.max(...ys)]]
}
