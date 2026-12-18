import {describe,it,expect} from 'vitest'
import {contrast,getTheme,mixColor,themeStyle,materialAt,blendMaterial,resolveTheme,advanceMaterialElapsed,CALM_THEME_DURATION_MS,CALM_THEME_FRAME_BUDGET_MS} from '../../src/frontend/theme'
import {sceneBlend} from '../../src/scene/scene'

describe('v1.1 hour-linked materials',()=>{
  it('uses the four approved anchor surfaces exactly',()=>{
    const themes=[getTheme(7),getTheme(12),getTheme(18),getTheme(22)]
    expect(themes.map(t=>t.bg)).toEqual(['#e1e9e9','#e4f0e7','#f0e1d0','#111d2b'])
    expect(themes.map(t=>t.paper)).toEqual(['#f8f5eb','#f8fcf7','#f8efe0','#1e2c3d'])
    expect(themes.map(t=>t.accent)).toEqual(['#38657e','#236c55','#9b482e','#edc784'])
    expect(themes.map(t=>t.dark)).toEqual([false,false,false,true])
  })
  it('wraps at midnight, including fractional/negative and nonfinite input',()=>{
    expect(getTheme(0)).toEqual(getTheme(24))
    expect(getTheme(-.1)).toEqual(getTheme(23.9))
    expect(getTheme(48)).toEqual(getTheme(0))
    expect(getTheme(NaN)).toEqual(getTheme(18))
  })
  it('tracks exact scene blend for background while hour is dragged',()=>{
    expect(getTheme(10.5).bg).toBe(mixColor(getTheme(7).bg,getTheme(12).bg,sceneBlend(10.5).amount))
    expect(getTheme(19).bg).not.toBe(getTheme(18).bg)
    expect(getTheme(19).bg).not.toBe(getTheme(22).bg)
    expect(themeStyle(7)['--day-paper']).not.toBe(themeStyle(22)['--day-paper'])
  })
  it('maintains AA text, focus and chart visibility through complete day/night crossings',()=>{
    for(let i=0;i<2400;i++){
      const h=i/100,t=getTheme(h),paper=[t.paper,t.paperGlow,t.hover,t.thumb],shell=[t.bg,t.glow,t.edge,t.shellHover]
      for(const fg of [t.ink,t.text,t.muted,t.accent,t.error,t.accentHover]){
        for(const bg of paper)expect(contrast(fg,bg),`sheet ${h} ${fg} ${bg}`).toBeGreaterThanOrEqual(4.5)
      }
      for(const fg of [t.shellInk,t.shellMuted,t.shellAccent]){
        for(const bg of shell)expect(contrast(fg,bg),`shell ${h} ${fg} ${bg}`).toBeGreaterThanOrEqual(4.5)
      }
      for(const fg of [t.control,t.focus,t.chartBottom,t.chartTop,t.active,t.accent2]){
        for(const bg of paper)expect(contrast(fg,bg),`component ${h} ${fg} ${bg}`).toBeGreaterThanOrEqual(3)
      }
      for(const fg of [t.shellControl,t.shellFocus]){
        for(const bg of shell)expect(contrast(fg,bg),`shell control ${h} ${fg} ${bg}`).toBeGreaterThanOrEqual(3)
      }
      for(const bg of [t.accent,t.accentHover])expect(contrast(t.onAccent,bg),`action ${h}`).toBeGreaterThanOrEqual(4.5)
    }
  },20000)
})

describe('calm direct material transitions',()=>{
  it('never jumps to catch up after a delayed animation frame',()=>{
    expect(advanceMaterialElapsed(0,500)).toBe(CALM_THEME_FRAME_BUDGET_MS)
    expect(advanceMaterialElapsed(100,16.7)).toBeCloseTo(116.7)
    expect(advanceMaterialElapsed(200,-10)).toBe(200)
    expect(advanceMaterialElapsed(200,NaN)).toBe(200)
    expect(advanceMaterialElapsed(CALM_THEME_DURATION_MS-8,500)).toBe(CALM_THEME_DURATION_MS)
  })
  it('blends direct source to target, not a parade of intermediary clock themes',()=>{
    const from=materialAt(7),to=materialAt(22)
    expect(resolveTheme(blendMaterial(from,to,0))).toEqual(getTheme(7))
    expect(resolveTheme(blendMaterial(from,to,1))).toEqual(getTheme(22))
    const halfway=resolveTheme(blendMaterial(from,to,.5))
    expect(halfway.bg).toEqual(mixColor(getTheme(7).bg,getTheme(22).bg,.5))
    expect(halfway.bg).not.toBe(getTheme(12).bg)
    expect(halfway.bg).not.toBe(getTheme(18).bg)
  })
  it('retargets from the current visible material without a surface jump',()=>{
    const current=blendMaterial(materialAt(22),materialAt(12),.43)
    const retarget=blendMaterial(current,materialAt(18),0)
    expect(resolveTheme(retarget)).toEqual(resolveTheme(current))
  })
  it('keeps all four directions and arbitrary direct day/night bridges readable',()=>{
    for(const from of [0,5.5,7,12,15.5,18,20.5,22,23.9])for(const to of [7,12,18,22]){
      const a=materialAt(from),b=materialAt(to)
      for(let i=0;i<=100;i++){
        const t=resolveTheme(blendMaterial(a,b,i/100))
        for(const fg of [t.ink,t.text,t.muted,t.accent,t.error,t.accentHover])for(const bg of [t.paper,t.paperGlow,t.hover,t.thumb])
          expect(contrast(fg,bg)).toBeGreaterThanOrEqual(4.5)
        for(const fg of [t.shellInk,t.shellMuted,t.shellAccent])for(const bg of [t.bg,t.glow,t.edge,t.shellHover])
          expect(contrast(fg,bg)).toBeGreaterThanOrEqual(4.5)
        for(const fg of [t.control,t.focus,t.chartBottom,t.chartTop,t.active,t.accent2])for(const bg of [t.paper,t.paperGlow,t.hover,t.thumb])
          expect(contrast(fg,bg)).toBeGreaterThanOrEqual(3)
        for(const fg of [t.shellControl,t.shellFocus])for(const bg of [t.bg,t.glow,t.edge,t.shellHover])
          expect(contrast(fg,bg)).toBeGreaterThanOrEqual(3)
        for(const bg of [t.accent,t.accentHover])expect(contrast(t.onAccent,bg)).toBeGreaterThanOrEqual(4.5)
      }
    }
  },20000)
})
