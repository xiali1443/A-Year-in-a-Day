<script setup lang="ts">
/** A bounded raster representing the exact theme gradient, instead of asking
 * the browser to evaluate a huge CSS gradient on every dragged hour. Canvas
 * is decorative, paint-only and never participating in layout or hit-testing.
 */
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
const props=defineProps<{variant:'shell'|'paper'; colors:readonly string[]}>()
const canvas=ref<HTMLCanvasElement|null>(null)
let observer:ResizeObserver|undefined
let width=0,height=0,lastKey=''
function draw(){
  const c=canvas.value
  if(!c||!width||!height)return
  const key=[width,height,...props.colors].join(':')
  if(key===lastKey)return
  lastKey=key
  const context=c.getContext('2d',{alpha:false})
  if(!context)return
  const ctx=context
  const [base,glow,edge]=props.colors
  ctx.setTransform(1,0,0,1,0,0)
  ctx.fillStyle=base;ctx.fillRect(0,0,width,height)
  if(props.variant==='paper'){
    // 135 degree physical gradient, matching CSS magic-corner endpoints.
    const half=(width+height)/4
    const gradient=ctx.createLinearGradient(width/2-half,height/2-half,width/2+half,height/2+half)
    gradient.addColorStop(0,glow);gradient.addColorStop(.74,base);gradient.addColorStop(1,base)
    ctx.fillStyle=gradient;ctx.fillRect(0,0,width,height)
  }else{
    // CSS ellipse farthest-corner. Paint bottom first, then top (same layer
    // order as the approved 2-radial shell); transparent hue retains RGB.
    function radial(x:number,y:number,stop:number,color:string){
      const cx=x*width,cy=y*height
      const rx=Math.SQRT2*Math.max(cx,width-cx),ry=Math.SQRT2*Math.max(cy,height-cy)
      ctx.save();ctx.translate(cx,cy);ctx.scale(rx,ry)
      const g=ctx.createRadialGradient(0,0,0,0,0,1)
      g.addColorStop(0,color);g.addColorStop(stop,color+'00');g.addColorStop(1,color+'00')
      ctx.fillStyle=g;ctx.fillRect(-cx/rx,-cy/ry,width/rx,height/ry);ctx.restore()
    }
    radial(.84,.85,.59,edge);radial(.13,.08,.49,glow)
  }
}
function resize(){
  const c=canvas.value;if(!c)return
  const rect=c.getBoundingClientRect();if(!rect.width||!rect.height)return
  // A gradient is low-frequency material, not content. A bounded 256px raster
  // is enough to retain the approved surface while avoiding full-screen paint.
  const scale=256/Math.max(rect.width,rect.height)
  const w=Math.max(48,Math.round(rect.width*scale)),h=Math.max(48,Math.round(rect.height*scale))
  if(w===width&&h===height)return
  c.width=width=w;c.height=height=h;lastKey='';draw()
}
watch(()=>props.colors,draw,{flush:'post'})
onMounted(()=>{resize();observer=new ResizeObserver(resize);if(canvas.value)observer.observe(canvas.value)})
onBeforeUnmount(()=>{observer?.disconnect()})
</script>
<template>
  <canvas ref="canvas" class="material-backdrop" :class="'material-backdrop--'+variant" aria-hidden="true"></canvas>
</template>
<style scoped>
.material-backdrop{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;display:block;transform:translateZ(0);will-change:transform;border-radius:inherit}
.material-backdrop--shell{z-index:-2}
.material-backdrop--paper{z-index:-1}
</style>
