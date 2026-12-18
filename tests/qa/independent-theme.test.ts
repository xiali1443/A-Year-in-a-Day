// Independent v1.1 QA oracle. The contrast calculation here intentionally does
// not use theme.ts's exported contrast, so implementation arithmetic is checked.
import { describe, expect, it } from 'vitest'
import { getTheme } from '../../src/frontend/theme'

const rgb=(s:string)=>{if(!/^#[0-9A-Fa-f]{6}$/.test(s))throw new Error('invalid RGB '+s);return [1,3,5].map(i=>parseInt(s.slice(i,i+2),16))}
const Y=(s:string)=>rgb(s).map(v=>v<10.31475?v/3294.6:((v/255+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0)
const ratio=(f:string,b:string)=>(Math.max(Y(f),Y(b))+.05)/(Math.min(Y(f),Y(b))+.05)
const dist=(a:string,b:string)=>Math.hypot(...rgb(a).map((v,i)=>v-rgb(b)[i]))
const anchor=[7,12,18,22].map(getTheme)

describe('independent approved four-theme acceptance',()=>{
  it('four distinct anchor accent hues and light/dark materials match reference semantics',()=>{
    const [dawn,noon,dusk,night]=anchor
    const [dr,dg,db]=rgb(dawn.accent),[nr,ng,nb]=rgb(noon.accent),[sr,sg,sb]=rgb(dusk.accent),[xr,xg,xb]=rgb(night.accent)
    expect(db).toBeGreaterThan(dr);expect(db).toBeGreaterThanOrEqual(dg)
    expect(ng).toBeGreaterThan(nr);expect(ng).toBeGreaterThan(nb)
    expect(sr).toBeGreaterThan(sg);expect(sg).toBeGreaterThan(sb)
    expect(xr).toBeGreaterThan(xg);expect(xg).toBeGreaterThan(xb)
    for(const a of [dawn,noon,dusk])expect(Y(a.paper)).toBeGreaterThan(.70)
    expect(Y(night.paper)).toBeLessThan(.12);expect(Y(night.ink)).toBeGreaterThan(.65)
    expect(dist(dawn.accent,noon.accent)).toBeGreaterThan(30)
    expect(dist(noon.accent,dusk.accent)).toBeGreaterThan(60)
    expect(dist(dusk.accent,night.accent)).toBeGreaterThan(80)
  })

  it('all 240 tenth-hour samples meet contrast for every relevant surface role',()=>{
    const failures:string[]=[]
    const check=(h:number,name:string,f:string,bs:string[],required:number)=>{
      const actual=Math.min(...bs.map(b=>ratio(f,b)))
      if(actual<required-.01)failures.push(h+' '+name+' '+actual.toFixed(3)+' < '+required)
    }
    for(let n=0;n<240;n++){
      const h=n/10,t=getTheme(h),paper=[t.paper,t.paperGlow,t.hover,t.thumb],shell=[t.bg,t.glow,t.edge]
      for(const role of ['ink','text','muted','accent','accentHover','error'] as const)check(h,role,t[role],paper,4.5)
      for(const role of ['shellInk','shellMuted','shellAccent'] as const)check(h,role,t[role],shell,4.5)
      for(const role of ['control','active','chartBottom','chartTop','focus'] as const)check(h,role,t[role],paper,3)
      for(const role of ['shellControl','shellFocus'] as const)check(h,role,t[role],shell,3)
      check(h,'onAccent',t.onAccent,[t.accent,t.accentHover],4.5)
    }
    expect(failures).toEqual([])
  })

  it('base surfaces evolve continuously through every decimal hour and midnight',()=>{
    const failures:string[]=[]
    for(let n=0;n<2400;n++){
      const h=n/100,t=getTheme(h),next=getTheme((h+.01)%24)
      for(const role of ['paper','bg'] as const){
        if(dist(t[role],next[role])>5.0)failures.push(h+' '+role+' '+dist(t[role],next[role]).toFixed(2))
      }
    }
    expect(failures).toEqual([])
    const a=getTheme(23.99),b=getTheme(0)
    expect(dist(a.bg,b.bg)).toBeLessThan(5)
    expect(dist(a.paper,b.paper)).toBeLessThan(5)
  })
})
