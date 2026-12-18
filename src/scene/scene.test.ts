import {describe,it,expect} from 'vitest';
import {sceneBlend,dominantScene,normalizeHour,coverRect,getSceneImage} from './scene';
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
