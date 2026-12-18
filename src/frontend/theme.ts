/** Hour-driven material colors from the four approved v1.1 mockups.
 * The scene's exact smoothstep blend is the source of truth, including midnight.
 */
import { sceneBlend, type SceneKey } from '../scene/scene'

export type Palette = {
  bg:string;glow:string;edge:string;paper:string;paperGlow:string;ink:string;muted:string;text:string;
  accent:string;accent2:string;line:string;border:string;strongLine:string;barBottom:string;barTop:string;
  active:string;hover:string;thumb:string;shadow:string;frameBorder:string;frameShadow:string
}
const PALETTES: Readonly<Record<SceneKey,Palette>> = {
  dawn:{bg:'#e1e9e9',glow:'#f8f7ed',edge:'#b9cdd6',paper:'#f8f5eb',paperGlow:'#fffdf5',ink:'#283b47',muted:'#536771',text:'#415866',accent:'#38657e',accent2:'#537e91',line:'#b5c6cb',border:'#b2c5cc',strongLine:'#92acb8',barBottom:'#7d9aab',barTop:'#c5d6da',active:'#3c718c',hover:'#e7eff0',thumb:'#fffdf1',shadow:'#47667724',frameBorder:'#68818c',frameShadow:'#304f623c'},
  noon:{bg:'#e4f0e7',glow:'#fdfffa',edge:'#c3ddcb',paper:'#f8fcf7',paperGlow:'#ffffff',ink:'#243a34',muted:'#4b695d',text:'#435f53',accent:'#236c55',accent2:'#407f67',line:'#bfd0c4',border:'#b6cfc0',strongLine:'#91b39d',barBottom:'#79a78f',barTop:'#c3e0cc',active:'#287958',hover:'#e3f2e7',thumb:'#ffffff',shadow:'#36704e21',frameBorder:'#6e8f78',frameShadow:'#305a4040'},
  sunset:{bg:'#f0e1d0',glow:'#fff1da',edge:'#d8b79a',paper:'#f8efe0',paperGlow:'#fffaf0',ink:'#352a23',muted:'#6e594a',text:'#655245',accent:'#9b482e',accent2:'#ac6040',line:'#d6bda4',border:'#d4b89d',strongLine:'#bd9778',barBottom:'#b7896b',barTop:'#e7c7a5',active:'#a95534',hover:'#eedbc7',thumb:'#fff8ea',shadow:'#92562c26',frameBorder:'#986f53',frameShadow:'#5a351f46'},
  night:{bg:'#111d2b',glow:'#2b3c51',edge:'#080f1c',paper:'#1e2c3d',paperGlow:'#26384b',ink:'#f4ecdc',muted:'#bac7d3',text:'#d5dce2',accent:'#edc784',accent2:'#d9ad66',line:'#465b70',border:'#4c6072',strongLine:'#70879a',barBottom:'#566e87',barTop:'#9fb3c2',active:'#edc784',hover:'#30455a',thumb:'#253749',shadow:'#00000066',frameBorder:'#51677b',frameShadow:'#00000085'},
}
const BLACK='#000000', WHITE='#ffffff'
const components=(hex:string)=>hex.slice(1).match(/.{2}/g)!.map(c=>parseInt(c,16))
export function mixColor(from:string,to:string,t:number):string {
  const a=components(from), b=components(to), f=Math.max(0,Math.min(1,t))
  return '#'+a.map((value,i)=>Math.round(value+(b[i]-value)*f).toString(16).padStart(2,'0')).join('')
}
export function luminance(color:string):number {
  const [r,g,b]=components(color).map(c=>{const s=c/255;return s<=.04045?s/12.92:((s+.055)/1.055)**2.4})
  return .2126*r+.7152*g+.0722*b
}
export function contrast(a:string,b:string):number {
  const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)
}
function minContrast(color:string,surfaces:readonly string[]){return Math.min(...surfaces.map(s=>contrast(color,s)))}
function toneTowards(color:string,target:string,test:(v:string)=>boolean):string {
  if(test(color))return color
  let low=0,high=1
  for(let i=0;i<15;i++){const mid=(low+high)/2;if(test(mixColor(color,target,mid)))high=mid;else low=mid}
  return mixColor(color,target,high)
}
/** Inverted surfaces cannot be crossfaded with inverted foregrounds at the same
 * time without passing through unreadable mid-gray. Continuously blend surfaces,
 * then pick the accessible polarity per material and constrain only outlying
 * gradient endpoints where needed. At the mathematical boundary ink switches;
 * no color tween obscures text or focus rings, and geometry is unaffected.
 */
function surfaceFamily(primary:string,variants:string[]){
  const extreme=luminance(primary)>=Math.sqrt(.0525)-.05?BLACK:WHITE
  const surface=mixColor(primary,primary,0)
  const colors=[surface,...variants.map(s=>toneTowards(s,surface,c=>contrast(extreme,c)>=4.5))]
  return {colors,extreme,dark:extreme===WHITE}
}
function legible(color:string,surfaces:readonly string[],extreme?:string,ratio=4.5) {
  const target=extreme??(minContrast(BLACK,surfaces)>=minContrast(WHITE,surfaces)?BLACK:WHITE)
  // .01 margin prevents hex rounding from falling below WCAG AA.
  return toneTowards(color,target,c=>minContrast(c,surfaces)>=ratio)
}
/** Advance only by a bounded frame budget. A delayed browser frame must not
 * catch up by suddenly illuminating the entire viewport. Slower rendering
 * intentionally lengthens the fade while the selected data/hour remains live. */
export const CALM_THEME_DURATION_MS=800
export const CALM_THEME_FRAME_BUDGET_MS=24
export function advanceMaterialElapsed(elapsed:number,delta:number):number{
  return Math.min(CALM_THEME_DURATION_MS,Math.max(0,elapsed)+Math.min(CALM_THEME_FRAME_BUDGET_MS,Math.max(0,Number.isFinite(delta)?delta:0)))
}
export interface MaterialSeed { raw:Palette; grain:number }
function blendPalettes(a:Palette,b:Palette,amount:number):Palette{
  return Object.fromEntries(Object.keys(a).map(k=>{
    const key=k as keyof Palette;return [key,mixColor(a[key],b[key],amount)]
  })) as Palette
}
export function materialAt(hour:number):MaterialSeed{
  const {from,to,amount}=sceneBlend(hour)
  return {
    raw:blendPalettes(PALETTES[from],PALETTES[to],amount),
    grain:.22-.11*((from==='night'?1:0)*(1-amount)+(to==='night'?1:0)*amount)
  }
}
/** Blend directly between displayed material and selected target, without
 * stepping through intermediate clock phases (e.g. dawn → night via noon). */
export function blendMaterial(a:MaterialSeed,b:MaterialSeed,amount:number):MaterialSeed{
  const t=Math.max(0,Math.min(1,amount))
  return {raw:blendPalettes(a.raw,b.raw,t),grain:a.grain+(b.grain-a.grain)*t}
}
export function getTheme(hour:number){return resolveTheme(materialAt(hour))}
export function resolveTheme(seed:MaterialSeed){
  const {raw,grain}=seed
  const shell=surfaceFamily(raw.bg,[raw.glow,raw.edge,mixColor(raw.bg,luminance(raw.bg)>=Math.sqrt(.0525)-.05?BLACK:WHITE,.04)])
  const material=surfaceFamily(raw.paper,[raw.paperGlow,raw.hover,raw.thumb])
  const [bg,glow,edge,shellHover]=shell.colors
  const [paper,paperGlow,hover,thumb]=material.colors
  const fg=(c:string,ratio=4.5)=>legible(c,material.colors,material.extreme,ratio)
  const shellFg=(c:string,ratio=4.5)=>legible(c,shell.colors,shell.extreme,ratio)
  const ink=fg(raw.ink),text=fg(raw.text),muted=fg(raw.muted),accent=fg(raw.accent)
  const accentHover=fg(mixColor(raw.accent,material.extreme,.18))
  // Selected and primary surfaces retain strong contrast, including hovered text.
  const onAccent=legible(raw.thumb,[accent,accentHover])
  const control=fg(raw.strongLine,3),active=fg(raw.active,3)
  const error=fg(mixColor('#8c382e','#ffb4a7',material.dark?1:0))
  const chartBottom=fg(raw.barBottom,3),chartTop=fg(raw.barTop,3)
  return {
    bg,glow,edge,paper,paperGlow,hover,thumb,ink,text,muted,accent,accentHover,onAccent,
    control,active,chartBottom,chartTop,error,
    dark:material.dark, shellDark:shell.dark,
    accent2:fg(raw.accent2,3), line:raw.line,border:raw.border,
    shadow:raw.shadow,frameBorder:raw.frameBorder,frameShadow:raw.frameShadow,
    shellInk:shellFg(raw.ink),shellMuted:shellFg(raw.muted),
    shellAccent:shellFg(raw.accent),shellControl:shellFg(raw.strongLine,3),
    shellHover,
    focus:fg(raw.accent,3),shellFocus:shellFg(raw.accent,3),
    grain,
  }
}
export function themeStyle(hour:number):Record<string,string>{return themeStyleFor(materialAt(hour))}
export function themeStyleFor(seed:MaterialSeed):Record<string,string>{
  const t=resolveTheme(seed)
  return {
    '--theme-bg':t.bg,'--theme-glow':t.glow,'--theme-edge':t.edge,
    '--theme-paper-glow':t.paperGlow,'--theme-hover':t.hover,'--theme-thumb':t.thumb,
    '--theme-text':t.text,'--theme-control':t.control,'--theme-active':t.active,
    '--theme-chart-bottom':t.chartBottom,'--theme-chart-top':t.chartTop,
    '--theme-on-accent':t.onAccent,'--theme-error':t.error,
    '--theme-shell-ink':t.shellInk,'--theme-shell-muted':t.shellMuted,
    '--theme-shell-accent':t.shellAccent,'--theme-shell-control':t.shellControl,
    '--theme-shell-hover':t.shellHover,'--theme-shell-focus':t.shellFocus,
    '--theme-frame-border':t.frameBorder,'--theme-frame-shadow':t.frameShadow,
    '--theme-shadow':t.shadow,'--theme-grain':String(t.grain),
    '--theme-scheme':t.dark?'dark':'light','--theme-shell-scheme':t.shellDark?'dark':'light',
    '--day-paper':t.paper,'--day-paper-bright':t.paperGlow,'--day-paper-soft':t.hover,
    '--day-ink':t.ink,'--day-ink-secondary':t.text,'--day-muted':t.muted,
    '--day-accent':t.accent,'--day-accent-hover':t.accentHover,'--day-accent-soft':t.accent2,
    '--day-line':t.line,'--day-line-strong':t.control,'--day-focus':t.focus,
    '--day-sage':t.accent2,'--day-danger':t.error,'--day-white':t.onAccent,
    '--theme-border':t.border,'--theme-accent2':t.accent2
  }
}
