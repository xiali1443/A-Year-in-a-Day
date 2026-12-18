/** Original hours/illustrations are all registered to a fixed camera. */
export type SceneKey = 'dawn' | 'noon' | 'sunset' | 'night';
export const ART_WIDTH = 1122;
export const ART_HEIGHT = 1402;
const file = (key: SceneKey) => `${import.meta.env.BASE_URL || '/'}art/window-${key}.webp`;
export const sceneImages: Readonly<Record<SceneKey,string>> = Object.freeze({
  dawn: file('dawn'), noon: file('noon'), sunset: file('sunset'), night: file('night'),
});
export interface SceneBlend {
  from: SceneKey;
  to: SceneKey;
  amount: number;
  hour: number;
  /** Very subtle cool deepening at midnight, zero at authored anchor times. */
  midnight: number;
}
const anchors: ReadonlyArray<readonly [number, SceneKey]> = [
  [0,'night'], [4.3,'night'], [7,'dawn'], [9,'dawn'], [12,'noon'],
  [14,'noon'], [18,'sunset'], [22,'night'], [24,'night'],
];
export function normalizeHour(value:number): number {
  return Number.isFinite(value) ? ((value % 24) + 24) % 24 : 18;
}
const smooth = (t:number) => {const x=Math.min(1,Math.max(0,t));return x*x*(3-2*x);};
export function sceneBlend(value:number): SceneBlend {
  const h=normalizeHour(value);
  let from:SceneKey='night',to:SceneKey='night',amount=0;
  for(let i=1;i<anchors.length;i++){
    const [a,keyA]=anchors[i-1], [b,keyB]=anchors[i];
    if(h<=b){
      from=keyA;to=keyB;amount=keyA===keyB?0:smooth((h-a)/(b-a));
      break;
    }
  }
  const midnight = h>=22 ? smooth((h-22)/2) : h<4.3 ? 1-smooth(h/4.3) : 0;
  return {from,to,amount,hour:h,midnight};
}
export function dominantScene(hour:number): SceneKey {
  const b=sceneBlend(hour);return b.amount<.5?b.from:b.to;
}
/** A non-composited representative path, suitable for simple cards or preloading. */
export function getSceneImage(hour:number):string {return sceneImages[dominantScene(hour)];}

const cache=new Map<SceneKey,Promise<HTMLImageElement>>();
const loaded=new Map<SceneKey,HTMLImageElement>();
function loadScene(key:SceneKey):Promise<HTMLImageElement> {
  const existing=cache.get(key);if(existing)return existing;
  const promise = new Promise<HTMLImageElement>((resolve,reject)=>{
    const im=new Image();
    im.onload=()=>{loaded.set(key,im);resolve(im);};
    im.onerror=()=>reject(new Error(`窗景素材无法加载：${key}`));
    im.src=sceneImages[key];
  });
  cache.set(key,promise);
  promise.catch(()=>{if(cache.get(key)===promise)cache.delete(key);});
  return promise;
}
export async function preloadScenes(): Promise<void> {
  await Promise.all((Object.keys(sceneImages) as SceneKey[]).map(loadScene));
}
export function coverRect(width:number,height:number,sourceWidth=ART_WIDTH,sourceHeight=ART_HEIGHT) {
  const scale=Math.max(width/sourceWidth,height/sourceHeight);
  const w=sourceWidth*scale,h=sourceHeight*scale;
  return { x:(width-w)/2, y:(height-h)/2, width:w, height:h, scale };
}
/**
 * Draw decoded assets only; returns false when images are not yet ready.
 * This lets the scene component manage rapid pointer input without asynchronous
 * stale draws, and avoids each animation frame allocating or decoding anything.
 */
export function drawSceneFrameSync(ctx:CanvasRenderingContext2D,x:number,y:number,width:number,height:number,hour:number):boolean {
  const b=sceneBlend(hour);
  const a=loaded.get(b.from),z=loaded.get(b.to);
  if(!a||(!z&&b.amount>0)) return false;
  const rect=coverRect(width,height);
  ctx.save();
  ctx.beginPath();ctx.rect(x,y,width,height);ctx.clip();
  ctx.globalAlpha=1;
  ctx.drawImage(a,x+rect.x,y+rect.y,rect.width,rect.height);
  if(z&&b.from!==b.to&&b.amount>0) {
    ctx.globalAlpha=b.amount;
    ctx.drawImage(z,x+rect.x,y+rect.y,rect.width,rect.height);
  }
  if(b.midnight>0) {
    ctx.globalAlpha=b.midnight*.065;
    ctx.fillStyle='#090f26';ctx.fillRect(x,y,width,height);
  }
  ctx.restore();return true;
}
/** Same composition and time interpolation used on the viewport. Not a DOM screenshot. */
export async function drawSceneFrame(ctx:CanvasRenderingContext2D,x:number,y:number,width:number,height:number,hour:number):Promise<void> {
  const b=sceneBlend(hour);
  await Promise.all([loadScene(b.from),loadScene(b.to)]);
  if(!drawSceneFrameSync(ctx,x,y,width,height,hour))throw new Error('窗景尚未完成解码');
}
