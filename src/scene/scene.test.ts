import {describe,it,expect} from 'vitest';
import {sceneBlend,dominantScene,normalizeHour,coverRect,getSceneImage,sceneComposition,blendSceneCompositions,sameSceneComposition,SCENE_FADE_MS,advanceSceneFade,SCENE_FADE_STEP_MS} from './scene';
import {soundProfile} from './useSceneAudio';

describe('registered time scene',()=>{
  it.each([[7,'dawn'],[12,'noon'],[18,'sunset'],[22,'night']])('keeps authored %s:00 anchor %s',(hour,key)=>{
    expect(dominantScene(Number(hour))).toBe(key);
    expect(getSceneImage(Number(hour))).toContain(`window-${key}.webp`);
  });
  it('wraps hours and handles invalid user input',()=>{
    expect(normalizeHour(24)).toBe(0);
    expect(normalizeHour(-1)).toBe(23);
    expect(normalizeHour(49)).toBe(1);
    expect(normalizeHour(Infinity)).toBe(18);
  });
  it('blends continuously with matching midnight color at the wrap',()=>{
    for(let h=0;h<24;h+=.032){
      const b=sceneBlend(h);expect(b.amount).toBeGreaterThanOrEqual(0);expect(b.amount).toBeLessThanOrEqual(1);
      expect(Number.isFinite(b.midnight)).toBe(true);
    }
    expect(sceneBlend(0).midnight).toBeCloseTo(sceneBlend(23.9999).midnight,5);
    expect(sceneBlend(0).from).toBe(sceneBlend(23.9999).to);
  });
  it('covers viewport dimensions without distorting source aspect',()=>{
    for(const [w,h] of [[320,400],[500,500],[1080,1440],[1600,900]]){
      const r=coverRect(w,h);expect(r.width).toBeGreaterThanOrEqual(w-.001);expect(r.height).toBeGreaterThanOrEqual(h-.001);
      expect(r.width/r.height).toBeCloseTo(1122/1402,8);
    }
  });
});
describe('direct comfortable image transitions',()=>{
  it('retains exact original keyframes and normalized color mixtures',()=>{
    expect(sceneComposition(7)).toEqual({dawn:1,noon:0,sunset:0,night:0,tint:0});
    expect(sceneComposition(12)).toEqual({dawn:0,noon:1,sunset:0,night:0,tint:0});
    expect(sceneComposition(18)).toEqual({dawn:0,noon:0,sunset:1,night:0,tint:0});
    expect(sceneComposition(22)).toEqual({dawn:0,noon:0,sunset:0,night:1,tint:0});
    for(let h=0;h<24;h+=.071){
      expect(Object.values(sceneComposition(h)).reduce((a,b)=>a+b,0)).toBeCloseTo(1,10);
    }
  });
  it('never traverses hour anchors between source and destination and has smooth endpoints',()=>{
    const night=sceneComposition(22),dawn=sceneComposition(7);
    expect(SCENE_FADE_MS).toBe(800);
    expect(blendSceneCompositions(night,dawn,0)).toEqual(night);
    expect(blendSceneCompositions(night,dawn,1)).toEqual(dawn);
    for(let i=0;i<=100;i++){
      const mix=blendSceneCompositions(night,dawn,i/100);
      expect(mix.noon).toBe(0);expect(mix.sunset).toBe(0);
      expect(mix.night+mix.dawn).toBeCloseTo(1,10);
    }
    expect(blendSceneCompositions(night,dawn,.01).dawn).toBeLessThan(.001);
    expect(blendSceneCompositions(night,dawn,.99).night).toBeLessThan(.001);
  });
  it('limits delayed paint progress but always settles to the exact endpoint',()=>{
    expect(advanceSceneFade(0,800)).toBe(SCENE_FADE_STEP_MS);
    expect(advanceSceneFade(204,16)).toBe(220);
    expect(advanceSceneFade(204,-100)).toBe(204);
    expect(advanceSceneFade(799,500)).toBe(SCENE_FADE_MS);
    let elapsed=0;
    for(let i=0;i<30;i++)elapsed=advanceSceneFade(elapsed,500);
    expect(elapsed).toBe(SCENE_FADE_MS);
  });
  it('retargets from the current displayed mixture without a jump',()=>{
    const source=sceneComposition(0),target=sceneComposition(12),late=sceneComposition(18);
    const current=blendSceneCompositions(source,target,.47);
    expect(blendSceneCompositions(current,late,0)).toEqual(current);
    expect(blendSceneCompositions(current,late,1)).toEqual(late);
    const next=blendSceneCompositions(current,late,.32);
    expect(Object.values(next).reduce((a,b)=>a+b,0)).toBeCloseTo(1,10);
    expect(sameSceneComposition(next,current)).toBe(false);
    expect(sameSceneComposition(sceneComposition(7),sceneComposition(8))).toBe(true);
    expect(sameSceneComposition(sceneComposition(0),sceneComposition(24))).toBe(true);
  });
});
describe('adaptive original audio',()=>{
  it('crossfades tone parameters continuously over midnight and all hours',()=>{
    for(let h=0;h<24;h+=.125){
      const p=soundProfile(h);
      expect(p.cutoff).toBeGreaterThan(0);
      expect(p.noteGap).toBeGreaterThan(1);
      expect(p.pad).toBeGreaterThan(0);
    }
    expect(soundProfile(0).cutoff).toBeCloseTo(soundProfile(23.99999).cutoff,5);
  });
  it('is lighter and more energetic at noon than night',()=>{
    expect(soundProfile(12).cutoff).toBeGreaterThan(soundProfile(22).cutoff);
    expect(soundProfile(12).noteGap).toBeLessThan(soundProfile(22).noteGap);
  });
});
