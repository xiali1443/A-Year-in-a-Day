<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { advanceSceneFade, blendSceneCompositions, coverRect, drawSceneCompositionSync, dominantScene, getSceneImage, normalizeHour, preloadScenes, sameSceneComposition, sceneComposition, SCENE_FADE_MS, type SceneComposition } from './scene';

const props=withDefaults(defineProps<{hour:number;closed?:boolean;reducedMotion?:boolean;scrubbing?:boolean}>(),{closed:false,reducedMotion:false,scrubbing:false});
const host=ref<HTMLElement|null>(null);
const curtainStyle=ref<Record<string,string>>({});
const base=ref<HTMLCanvasElement|null>(null);
const effects=ref<HTMLCanvasElement|null>(null);
const ready=ref(false);
const failed=ref(false);
const systemReduced=ref(false);
const active=ref(false);
const transitioning=ref(false);
const isVisible=ref(true);
const pageVisible=ref(true);
const motionOff=computed(()=>props.reducedMotion||systemReduced.value);
const fallbackBroken=ref(false);
const fallback=computed(()=>getSceneImage(fallbackBroken.value?18:props.hour));
const shownHour=computed(()=>normalizeHour(props.hour));
const artKey=computed(()=>dominantScene(props.hour));
const sceneName=computed(()=>({dawn:'清晨薄雾',noon:'午后晴光',sunset:'江边落日',night:'深夜灯火'})[artKey.value]);
let width=0,height=0,dpr=1;
let frame=0,last=0,dead=false;
// The last actually rendered mixture, never an interpolated hour. Scrubbing
// freezes this value, and rapid targets begin here rather than at old anchors.
let displayed=sceneComposition(props.hour);
let target=displayed;
let fade:{from:SceneComposition;to:SceneComposition;elapsed:number;lastStep:number|null}|null=null;
let sizeObserver:ResizeObserver|undefined,intersectionObserver:IntersectionObserver|undefined,mq:MediaQueryList|undefined;
function updateSystem(){systemReduced.value=Boolean(mq?.matches);}
function updateVisibility(){pageVisible.value=!document.hidden;}
function clearEffects(){effects.value?.getContext('2d')?.clearRect(0,0,width,height);}
function stopAnimation(preserveEffects=false){
  if(frame)cancelAnimationFrame(frame);
  frame=0;active.value=false;last=0;
  if(fade)fade.lastStep=null; // preserve rendered elapsed time across pause/resume
  if(!preserveEffects)clearEffects();
}
function resize(){
  const b=host.value?.getBoundingClientRect();if(!b||!base.value||!effects.value)return;
  width=b.width;height=b.height;
  if(width<=0||height<=0)return;
  const fit=coverRect(width,height);
  // Physical curtain panel coordinates registered to the actual authoring image,
  // even if responsive layout chooses a landscape crop on report chapters.
  curtainStyle.value={
    left:`${fit.x+.205*fit.width}px`,top:`${fit.y+.05*fit.height}px`,
    width:`${.727*fit.width}px`,height:`${.592*fit.height}px`,
    '--art-width':`${fit.width}px`,'--art-height':`${fit.height}px`,
    '--art-left':`${-.205*fit.width}px`,'--art-top':`${-.05*fit.height}px`,
    '--art-right':`${-(.205+.727*.493)*fit.width}px`,
    '--curtain-image':`url("${new URL(`${import.meta.env.BASE_URL || './'}art/window-curtain.webp`,document.baseURI).href}")`,
  };
  // Scalable at 320px phones, avoids huge backing buffers on 3x/4x screens.
  dpr=Math.min(1.8,window.devicePixelRatio||1,2000/Math.max(width,height));
  for(const c of [base.value,effects.value]){
    c.width=Math.max(1,Math.round(width*dpr));c.height=Math.max(1,Math.round(height*dpr));
    c.getContext('2d')?.setTransform(c.width/width,0,0,c.height/height,0,0);
  }
  renderBase();
}
function renderBase(){
  if(dead||!base.value||width<=0||height<=0)return;
  const ctx=base.value.getContext('2d');
  if(ctx)ready.value=drawSceneCompositionSync(ctx,0,0,width,height,displayed);
}
function settleTarget(){
  fade=null;transitioning.value=false;displayed=target;renderBase();
}
function setTarget(){
  fallbackBroken.value=false;
  const next=sceneComposition(props.hour);
  if(sameSceneComposition(next,target))return;
  target=next;
  if(!ready.value||motionOff.value||props.closed||sameSceneComposition(displayed,target)){
    settleTarget();
  }else{
    fade={from:displayed,to:target,elapsed:0,lastStep:null};transitioning.value=true;
  }
  updateAnimation();
}
const toPoint=(rect:ReturnType<typeof coverRect>,p:[number,number]):[number,number]=>[rect.x+p[0]*rect.width,rect.y+p[1]*rect.height];
/**
 * A localized 2.5D effect: resample the actual rendered reflection in a
 * polygon, displacing thin horizontal strips. The city, boat and window
 * frame are outside the mask. No procedural confetti or artificial stars.
 */
function water(ctx:CanvasRenderingContext2D,rect:ReturnType<typeof coverRect>,time:number){
  const source=base.value!;
  const sx=source.width/width,sy=source.height/height;
  // Reflection below bridge; exclude ferry at x≈.69-.77, and foreground leaves.
  const masks:[number,number][][]=[
    [[.265,.49],[.625,.486],[.647,.565],[.598,.611],[.42,.607],[.395,.569],[.285,.543]],
    [[.795,.493],[.920,.49],[.920,.593],[.831,.602],[.790,.568]],
  ];
  const unit=Math.max(.7,rect.width/520);
  for (let idx=0;idx<masks.length;idx++){
    const points=masks[idx].map(p=>toPoint(rect,p));
    const minX=Math.max(0,Math.min(...points.map(p=>p[0]))),maxX=Math.min(width,Math.max(...points.map(p=>p[0])));
    const minY=Math.max(0,Math.min(...points.map(p=>p[1]))),maxY=Math.min(height,Math.max(...points.map(p=>p[1])));
    if(maxX<=minX||maxY<=minY)continue;
    ctx.save();ctx.beginPath();
    points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.clip();
    const top=Math.floor(minY),bottom=Math.ceil(maxY);
    const step=Math.max(2,Math.round(height/225));
    const padding=4*unit;
    const left=Math.max(padding,minX-padding),right=Math.min(width-padding,maxX+padding);
    if(right>left){
      for(let y=top;y<bottom;y+=step){
        const phase=(y-top)/Math.max(1,bottom-top);
        const edge=Math.sin(Math.PI*phase);
        const dx=(Math.sin(time*1.24+y*.17+idx)*.91+Math.sin(time*.64-y*.09)*.52)*unit*.92*edge;
        ctx.globalAlpha=.64*edge;
        ctx.drawImage(source,(left-dx)*sx,y*sy,(right-left)*sx,Math.min(step,bottom-y)*sy,left,y,right-left,Math.min(step,bottom-y));
      }
    }
    ctx.restore();
  }
}
/** Slight coherent light breathing over actual curtain folds, not a moving background. */
function curtainLight(ctx:CanvasRenderingContext2D,rect:ReturnType<typeof coverRect>,time:number){
  const outline:[number,number][]=[[.01,.02],[.204,.02],[.188,.21],[.14,.43],[.095,.455],[.01,.445]];
  const pts=outline.map(p=>toPoint(rect,p));
  const a=toPoint(rect,[.015,.1]),b=toPoint(rect,[.19,.15]);
  const grad=ctx.createLinearGradient(a[0],a[1],b[0],b[1]);
  grad.addColorStop(0,'rgba(255,229,190,0)');
  grad.addColorStop(.45,`rgba(255,229,190,${.018+.014*(.5+.5*Math.sin(time*.48))})`);
  grad.addColorStop(.72,`rgba(20,24,38,${.018+.013*(.5+.5*Math.cos(time*.48))})`);
  grad.addColorStop(1,'rgba(20,24,38,0)');
  ctx.save();ctx.beginPath();pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();
  ctx.fillStyle=grad;ctx.fill();ctx.restore();
}
function canAnimate(){
  return !dead&&!motionOff.value&&isVisible.value&&pageVisible.value&&ready.value&&!props.closed&&!props.scrubbing;
}
function tick(ts:number){
  if(!canAnimate()){stopAnimation(props.scrubbing&&!motionOff.value&&!props.closed);return;}
  frame=requestAnimationFrame(tick);
  if(ts-last<32)return;last=ts;
  if(fade){
    // Blend two image mixtures directly. No traversal of intervening hours,
    // independent animation loop, or live water/curtain shimmer during a fade.
    if(fade.lastStep===null){fade.lastStep=ts;clearEffects();}
    active.value=false;
    // Limit advance per rendered frame, so a long paint stall cannot cause
    // an abrupt full-scene brightness jump. Nominal time may extend.
    fade.elapsed=advanceSceneFade(fade.elapsed,ts-fade.lastStep);
    fade.lastStep=ts;
    displayed=blendSceneCompositions(fade.from,fade.to,fade.elapsed/SCENE_FADE_MS);
    if(fade.elapsed===SCENE_FADE_MS)settleTarget();else renderBase();
    return;
  }
  const ctx=effects.value?.getContext('2d');if(!ctx)return;
  ctx.clearRect(0,0,width,height);
  if(width<=0||height<=0||!base.value)return;
  const rect=coverRect(width,height);
  water(ctx,rect,ts*.001);curtainLight(ctx,rect,ts*.001);
  active.value=true;
}
function updateAnimation(){
  if((motionOff.value||props.closed)&&fade)settleTarget();
  if(!canAnimate()){
    stopAnimation(props.scrubbing&&!motionOff.value&&!props.closed&&pageVisible.value&&isVisible.value);
    return;
  }
  if(!frame)frame=requestAnimationFrame(tick);
}
watch(()=>props.hour,setTarget);
watch([motionOff,isVisible,pageVisible,ready,()=>props.closed,()=>props.scrubbing],updateAnimation);
onMounted(async()=>{
  mq=window.matchMedia('(prefers-reduced-motion: reduce)');updateSystem();
  mq.addEventListener?.('change',updateSystem);
  document.addEventListener('visibilitychange',updateVisibility);updateVisibility();
  window.addEventListener('resize',resize);
  if(typeof ResizeObserver!=='undefined'){sizeObserver=new ResizeObserver(resize);if(host.value)sizeObserver.observe(host.value);}
  if(typeof IntersectionObserver!=='undefined'){
    intersectionObserver=new IntersectionObserver(entries=>{isVisible.value=Boolean(entries[0]?.isIntersecting)});
    if(host.value)intersectionObserver.observe(host.value);
  }
  resize();
  try{await preloadScenes();if(dead)return;resize();renderBase();updateAnimation();}
  catch{if(!dead){failed.value=true;renderBase();updateAnimation();}}
});
onBeforeUnmount(()=>{
  dead=true;stopAnimation();
  mq?.removeEventListener?.('change',updateSystem);document.removeEventListener('visibilitychange',updateVisibility);
  window.removeEventListener('resize',resize);sizeObserver?.disconnect();intersectionObserver?.disconnect();
});
</script>

<template>
  <div ref="host" class="window-scene"
       role="img" :aria-label="`同一扇窗的${sceneName}`"
       :data-scene-ready="ready" :data-scene-hour="shownHour.toFixed(3)"
       :data-scene-dominant="artKey" :data-motion-active="active"
       :data-scene-transitioning="transitioning"
       :data-scene-fallback="failed" :class="{ 'is-closed': closed, 'reduce-motion': motionOff }">
    <img class="scene-fallback" :src="fallback" alt="" draggable="false" decoding="async" @error="fallbackBroken=true" />
    <canvas ref="base" class="scene-canvas" :class="{visible:ready}" aria-hidden="true"></canvas>
    <canvas ref="effects" class="scene-effects" aria-hidden="true"></canvas>
    <div class="curtain-area" :style="curtainStyle" aria-hidden="true">
      <div class="curtain curtain-left"></div>
      <div class="curtain curtain-right"></div>
    </div>
  </div>
</template>

<style scoped>
.window-scene{position:relative;isolation:isolate;display:block;width:100%;height:100%;min-height:0;overflow:hidden;background:#273342;aspect-ratio:4 / 5;}
.scene-fallback,.scene-canvas,.scene-effects{position:absolute;inset:0;width:100%;height:100%;display:block;pointer-events:none;}
.scene-fallback{object-fit:cover;object-position:center;user-select:none}
.scene-canvas{opacity:0;transition:opacity 220ms ease}
.scene-canvas.visible{opacity:1}
.scene-effects{z-index:1}
.curtain-area{position:absolute;z-index:2;left:20.4%;top:4.8%;width:72.6%;height:58.7%;overflow:hidden;pointer-events:none;clip-path:inset(0);visibility:hidden;transition:visibility 0s linear 1.85s}
.is-closed .curtain-area{visibility:visible;transition-delay:0s}
.curtain{position:absolute;top:0;bottom:0;width:49.3%;opacity:0;transform:translate3d(-104%,0,0) scaleX(.58);transform-origin:left center;
  background-color:#bd8863;
  background-image:var(--curtain-image);
  background-size:var(--art-width) var(--art-height);background-repeat:no-repeat;
  background-position:var(--art-left) var(--art-top);
  transition:transform 1.8s cubic-bezier(.2,.65,.18,1),opacity .25s ease 1.55s;
}
.curtain-left{left:0}
.curtain-right{right:0;width:50.7%;background-position:var(--art-right) var(--art-top);transform:translate3d(106%,0,0) scaleX(.58);transform-origin:right center}
.is-closed .curtain{transform:translate3d(0,0,0) scaleX(1);opacity:1;transition-delay:0s}
.reduce-motion .scene-canvas,.reduce-motion .curtain,.reduce-motion .curtain-area{transition:none!important}
@media(prefers-reduced-motion:reduce){.scene-canvas,.curtain,.curtain-area{transition:none!important}}
</style>
