import { onBeforeUnmount, onMounted, ref, watch, type Ref } from 'vue';
import { normalizeHour } from './scene';

export interface SoundProfile {
  /** A single adaptive instrument changes filter, spacing and level continuously. */
  cutoff:number; brightness:number; pad:number; pluck:number; hush:number; noteGap:number; octave:number;
}
const profiles: ReadonlyArray<readonly [number, SoundProfile]> = [
  [0,{cutoff:510,brightness:.14,pad:.028,pluck:.036,hush:.010,noteGap:2.04,octave:0}],
  [4,{cutoff:510,brightness:.14,pad:.028,pluck:.036,hush:.010,noteGap:2.04,octave:0}],
  [7,{cutoff:1450,brightness:.45,pad:.020,pluck:.052,hush:.006,noteGap:1.48,octave:12}],
  [12,{cutoff:2300,brightness:.72,pad:.018,pluck:.053,hush:.008,noteGap:1.18,octave:12}],
  [18,{cutoff:1180,brightness:.31,pad:.027,pluck:.044,hush:.010,noteGap:1.65,octave:0}],
  [22,{cutoff:600,brightness:.16,pad:.028,pluck:.038,hush:.010,noteGap:1.95,octave:0}],
  [24,{cutoff:510,brightness:.14,pad:.028,pluck:.036,hush:.010,noteGap:2.04,octave:0}],
];
export function soundProfile(hour:number): SoundProfile {
  const h=normalizeHour(hour);
  for(let i=1;i<profiles.length;i++){
    const [a,x]=profiles[i-1],[b,y]=profiles[i];
    if(h<=b){
      let t=(h-a)/(b-a);t=t*t*(3-2*t);
      const mix=(k:keyof SoundProfile)=>x[k]+(y[k]-x[k])*t;
      return {cutoff:mix('cutoff'),brightness:mix('brightness'),pad:mix('pad'),pluck:mix('pluck'),hush:mix('hush'),noteGap:mix('noteGap'),octave:mix('octave')};
    }
  }
  return {...profiles[0][1]};
}
const hz=(midi:number)=>440*Math.pow(2,(midi-69)/12);
// Original restrained theme. No externally sourced sound or recorded music.
const progression=[
  [48,55,59,64],  // Cmaj7 (open voicing)
  [45,52,55,60],  // Am7
  [41,48,52,57],  // Fmaj7
  [43,50,57,62],  // Gadd9
] as const;
const motif=[0,7,12,14,11,7,4,2] as const;
type Pad={osc:OscillatorNode; gain:GainNode};
interface Engine {
  ctx:AudioContext;
  master:GainNode; dry:GainNode; filter:BiquadFilterNode; pad:Pad[];
  air:AudioBufferSourceNode; airGain:GainNode; room:ConvolverNode;
}
function noise(n:number){let s=n>>>0;return()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)/4294967295*2-1;};}
function makeEngine(ctx:AudioContext):Engine {
  const master=ctx.createGain();master.gain.value=0;
  const dry=ctx.createGain();dry.gain.value=.86;
  const limiter=ctx.createDynamicsCompressor();
  limiter.threshold.value=-25;limiter.ratio.value=2.4;limiter.attack.value=.03;limiter.release.value=.4;
  dry.connect(limiter);limiter.connect(master);master.connect(ctx.destination);
  const room=ctx.createConvolver();
  const ir=ctx.createBuffer(2,Math.ceil(ctx.sampleRate*1.38),ctx.sampleRate);
  for(let ch=0;ch<2;ch++){
    const r=noise(2027+ch*13),samples=ir.getChannelData(ch);
    for(let i=0;i<samples.length;i++) samples[i]=r()*Math.pow(1-i/samples.length,3.4)*.36;
  }
  room.buffer=ir;
  const wet=ctx.createGain();wet.gain.value=.20;room.connect(wet);wet.connect(limiter);
  const filter=ctx.createBiquadFilter();filter.type='lowpass';filter.frequency.value=1000;filter.Q.value=.45;
  filter.connect(dry);filter.connect(room);
  const pad:Pad[]=[];
  for(let i=0;i<4;i++){
    const osc=ctx.createOscillator();osc.type=i===3?'triangle':'sine';osc.frequency.value=hz(progression[0][i]);
    const gain=ctx.createGain();gain.gain.value=.0001;osc.connect(gain);gain.connect(filter);osc.start();pad.push({osc,gain});
  }
  // Brown-ish noise, precomputed, used only as quiet ambient river room-tone.
  const air=ctx.createBufferSource();
  const buf=ctx.createBuffer(1,ctx.sampleRate*2,ctx.sampleRate),arr=buf.getChannelData(0),rand=noise(718);
  let v=0;for(let i=0;i<arr.length;i++){v=.977*v+.023*rand();arr[i]=v*.7;}
  // Fade cyclic boundaries to avoid loop clicks.
  const fade=Math.min(500,Math.floor(arr.length/8));
  for(let i=0;i<fade;i++){const g=i/fade;arr[i]*=g;arr[arr.length-1-i]*=g;}
  air.buffer=buf;air.loop=true;
  const low=ctx.createBiquadFilter();low.type='lowpass';low.frequency.value=350;low.Q.value=.3;
  const airGain=ctx.createGain();airGain.gain.value=0;
  air.connect(low);low.connect(airGain);airGain.connect(dry);air.start();
  return {ctx,master,dry,filter,pad,air,airGain,room};
}
export function useSceneAudio(hour:Readonly<Ref<number>>) {
  const enabled=ref(false),playing=ref(false),error=ref<string|null>(null);
  let engine:Engine|undefined, note:OscillatorNode|undefined, noteGain:GainNode|undefined;
  let timer:ReturnType<typeof setTimeout>|undefined, suspendTimer:ReturnType<typeof setTimeout>|undefined;
  let generation=0,step=0,chord=0,disposed=false;
  const clearNoteTimer=()=>{if(timer!==undefined){clearTimeout(timer);timer=undefined;}};
  const clearSuspendTimer=()=>{if(suspendTimer!==undefined){clearTimeout(suspendTimer);suspendTimer=undefined;}};
  const stopNote=()=>{
    if(!note)return;
    try{if(noteGain&&engine){const t=engine.ctx.currentTime;noteGain.gain.cancelScheduledValues(t);noteGain.gain.setValueAtTime(.0001,t);}note.stop();}
    catch{/* Already ended. */}
    note=undefined;noteGain=undefined;
  };
  function retune(){
    const e=engine;if(!e||e.ctx.state==='closed')return;
    const p=soundProfile(hour.value),t=e.ctx.currentTime;
    e.filter.frequency.setTargetAtTime(p.cutoff,t,.8);
    e.airGain.gain.setTargetAtTime(p.hush,t,.8);
    const notes=progression[chord];
    e.pad.forEach(({osc,gain},i)=>{
      osc.frequency.setTargetAtTime(hz(notes[i]+(i===3?12:0)),t,.55);
      gain.gain.setTargetAtTime(p.pad*(i===3?.6+.24*p.brightness:1),t,.65);
    });
  }
  function nextNote(){
    const e=engine;timer=undefined;
    if(!e||!playing.value||!enabled.value||document.hidden||e.ctx.state!=='running')return;
    const p=soundProfile(hour.value),ctx=e.ctx,t=ctx.currentTime;
    if(step>0&&step%8===0){chord=(chord+1)%progression.length;retune();}
    // Exactly one melodic voice; repeated taps/seek never allocate additional beds.
    stopNote();
    const osc=ctx.createOscillator();osc.type='triangle';
    osc.frequency.value=hz(progression[chord][0]+24+motif[step%motif.length]+Math.round(p.octave));
    const filt=ctx.createBiquadFilter();filt.type='lowpass';filt.frequency.value=800+p.cutoff*.8;filt.Q.value=.35;
    const g=ctx.createGain();g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(Math.max(.001,p.pluck),t+.045);
    g.gain.exponentialRampToValueAtTime(.0001,t+p.noteGap*.86);
    osc.connect(filt);filt.connect(g);g.connect(e.dry);g.connect(e.room);
    note=osc;noteGain=g;
    osc.onended=()=>{osc.disconnect();filt.disconnect();g.disconnect();if(note===osc){note=undefined;noteGain=undefined;}};
    osc.start(t);osc.stop(t+p.noteGap*.91);
    step++;timer=setTimeout(nextNote,Math.round(p.noteGap*1000));
  }
  function silence(keepEnabled:boolean,immediate=false){
    const id=++generation;clearNoteTimer();clearSuspendTimer();stopNote();playing.value=false;
    if(!keepEnabled)enabled.value=false;
    const e=engine;if(!e||e.ctx.state==='closed')return;
    const t=e.ctx.currentTime;
    e.master.gain.cancelScheduledValues(t);e.master.gain.setTargetAtTime(0,t,immediate?.001:.028);
    const suspend=()=>{if(generation===id&&e.ctx.state==='running')void e.ctx.suspend().catch(()=>{});};
    if(immediate)suspend();else suspendTimer=setTimeout(suspend,140);
  }
  async function resume(){
    if(disposed||!enabled.value||document.hidden)return;
    clearSuspendTimer();const id=++generation;
    try{
      if(!engine){
        const Constructor=window.AudioContext||(window as unknown as {webkitAudioContext?:typeof AudioContext}).webkitAudioContext;
        if(!Constructor)throw new Error('此浏览器暂不支持 Web Audio');
        engine=makeEngine(new Constructor());
      }
      const e=engine;
      if(e.ctx.state!=='running')await e.ctx.resume();
      if(disposed||id!==generation||!enabled.value||document.hidden)return;
      if(e.ctx.state!=='running')throw new Error('浏览器未允许播放环境音乐');
      retune();
      const t=e.ctx.currentTime;e.master.gain.cancelScheduledValues(t);e.master.gain.setTargetAtTime(.78,t,.09);
      playing.value=true;error.value=null;
      if(timer===undefined)nextNote();
    }catch(err){
      if(id===generation&&!disposed){silence(false,true);error.value=err instanceof Error?err.message:'环境音乐暂时不可用';}
    }
  }
  /** Must be invoked by a user gesture; initial page entry is always silent. */
  async function toggle(){
    if(enabled.value){silence(false);return;}
    enabled.value=true;error.value=null;await resume();
  }
  function stop(){silence(false);}
  function visibility(){
    if(document.hidden)silence(true,true);
    else if(enabled.value)void resume();
  }
  watch(()=>hour.value,retune);
  onMounted(()=>document.addEventListener('visibilitychange',visibility));
  onBeforeUnmount(()=>{
    disposed=true;document.removeEventListener('visibilitychange',visibility);
    silence(false,true);clearSuspendTimer();
    const e=engine;if(!e)return;
    e.pad.forEach(({osc})=>{try{osc.stop();}catch{}});
    try{e.air.stop();}catch{}
    if(e.ctx.state!=='closed')void e.ctx.close().catch(()=>{});
    engine=undefined;
  });
  return { enabled,playing,error,toggle,stop,
    /** Read-only evidence, useful in a dedicated QA harness without page globals. */
    diagnostics:()=>({contextState:engine?.ctx.state??'uninitialized',activeVoiceCount:engine?(engine.pad.length+1+Number(Boolean(note))):0,schedulerActive:timer!==undefined,enabled:enabled.value,playing:playing.value})
  };
}
