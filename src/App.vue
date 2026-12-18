<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import WindowScene from './scene/WindowScene.vue'
import MaterialBackdrop from './frontend/MaterialBackdrop.vue'
import DurationText from './frontend/DurationText.vue'
import { useSceneAudio } from './scene/useSceneAudio'
import {
  makeDemoData, analyseListens, parseListeningFile, parsePlaylistLink, parsePlaylistFile, analysePlaylist,
  LISTEN_CSV_TEMPLATE, LISTEN_JSON_TEMPLATE, PLAYLIST_CSV_TEMPLATE, PLAYLIST_JSON_TEMPLATE,
  type ListeningEvent, type PlaylistTrack, type TrackStat
} from './data'
import { barRatio, clampHour, findRecordMatches, formatDuration, graphemes, hourLabel, limitGraphemes, normaliseHour, periodLabel, saveBlob, timeUnit, timezoneLabel } from './frontend/experience'
import { renderPostcard } from './frontend/postcard'
import { dayIntro, memoryStory, openingStory, peakStory, selectedHourStory, songStory, topCollectionStory, yearStory } from './frontend/narrative'
import { advanceMaterialElapsed, blendMaterial, CALM_THEME_DURATION_MS, materialAt, themeStyleFor } from './frontend/theme'

type Mode='demo'|'listening'|'playlist'
const YEAR=2026
const chapters=[
  {number:'01',roman:'I',title:'推开这扇窗',english:'THE WINDOW'},
  {number:'02',roman:'II',title:'有音乐的日子',english:'THE YEAR'},
  {number:'03',roman:'III',title:'最常听歌的时刻',english:'THE HOUR'},
  {number:'04',roman:'IV',title:'用手指拨动时间',english:'THE DAY'},
  {number:'05',roman:'V',title:'那些反复听过的歌',english:'THE SONGS'},
  {number:'06',roman:'VI',title:'你想留下几点',english:'THE MEMORY'},
  {number:'07',roman:'VII',title:'把这一刻带走',english:'THE POSTCARD'}
]
const chapter=ref(0), opened=ref(false)
const mode=ref<Mode>('demo')
const reportYear=ref(YEAR), reportOffset=ref(480)
const events=shallowRef<ListeningEvent[]>(makeDemoData(YEAR))
const collection=shallowRef<PlaylistTrack[]>([])
const playlistSourceId=ref(''), playlistExpected=ref<number|null>(null), playlistExpectedIds=shallowRef<string[]|null>(null), playlistMetadataConflict=ref(false)
const importSkipped=ref(0)
const listenReport=computed(()=>analyseListens(events.value,reportYear.value,reportOffset.value))
const playlistReport=computed(()=>analysePlaylist(collection.value,playlistExpected.value,playlistExpectedIds.value,playlistMetadataConflict.value))
const allSongs=computed(()=>mode.value==='playlist'?playlistReport.value.tracks:listenReport.value.tracks)
const viewHour=ref(18), memoryHour=ref(18), memoryTrackId=ref(''), memoryNote=ref('')
const hourIndex=computed(()=>clampHour(viewHour.value))
const memoryIndex=computed(()=>clampHour(memoryHour.value))
const selectedHour=computed(()=>chapter.value>=5?memoryIndex.value:chapter.value===0?18:hourIndex.value)
const sceneHour=ref(selectedHour.value)
const scrubbing=ref(false)
const material=shallowRef(materialAt(sceneHour.value))
const themeVariables=computed(()=>themeStyleFor(material.value))
const reducedMotion=ref(typeof window!=='undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches)
// Live data selection is separate from the full-screen visual commitment.
// During a native pointer gesture the large surfaces hold still. Once chosen,
// crossfade directly to that material, never accelerate through unrelated hours.
const DIRECT_COALESCE_MS=72
let themeFrame=0,commitTimer:ReturnType<typeof setTimeout>|undefined,activePointer:number|null=null
let scrubMemory=false
const visualTransitioning=ref(false)
const visualPending=ref(false)
function pauseVisual(){
  if(commitTimer!==undefined){clearTimeout(commitTimer);commitTimer=undefined}
  if(themeFrame){cancelAnimationFrame(themeFrame);themeFrame=0}
  visualTransitioning.value=false;visualPending.value=false
}
function commitVisual(hour:number){
  pauseVisual()
  sceneHour.value=hour
  const target=materialAt(hour)
  if(reducedMotion.value||document.hidden){
    material.value=target;return
  }
  const from=material.value
  if(Object.keys(from.raw).every(k=>from.raw[k as keyof typeof from.raw]===target.raw[k as keyof typeof target.raw]) && from.grain===target.grain)return
  visualTransitioning.value=true
  let elapsed=0,last:number|undefined
  function animate(ts:number){
    if(last!==undefined)elapsed=advanceMaterialElapsed(elapsed,ts-last)
    last=ts
    const p=elapsed/CALM_THEME_DURATION_MS
    const eased=p*p*(3-2*p)
    material.value=p===1?target:blendMaterial(from,target,eased)
    if(p<1)themeFrame=requestAnimationFrame(animate)
    else{themeFrame=0;visualTransitioning.value=false}
  }
  themeFrame=requestAnimationFrame(animate)
}
function queueVisual(hour:number){
  pauseVisual()
  if(reducedMotion.value||document.hidden)commitVisual(hour)
  else{visualPending.value=true;commitTimer=setTimeout(()=>commitVisual(hour),DIRECT_COALESCE_MS)}
}
watch(selectedHour,h=>{if(!scrubbing.value)queueVisual(h)},{flush:'sync'})
watch(reducedMotion,value=>{
  if(value){pauseVisual();if(!scrubbing.value)commitVisual(selectedHour.value)}
})
function beginScrub(event:PointerEvent,memory=false){
  if(!event.isPrimary||event.button!==0)return
  activePointer=event.pointerId;scrubMemory=memory
  pauseVisual();scrubbing.value=true
}
function finishScrub(event?:PointerEvent){
  if(activePointer===null)return
  if(event&&event.pointerId!==activePointer)return
  // Range positions are bounded 0..23 for mouse, touch and keyboard.
  // Only the explicit previous/next buttons cycle through midnight.
  // Keep the large surfaces frozen until this single visual commit.
  if(scrubMemory)memoryHour.value=clampHour(memoryHour.value)
  else viewHour.value=clampHour(viewHour.value)
  activePointer=null;scrubbing.value=false
  commitVisual(selectedHour.value)
}
function finishBlur(){finishScrub()}
function backgrounded(){
  if(document.hidden){finishScrub();pauseVisual();commitVisual(selectedHour.value)}
}

const audio=useSceneAudio(sceneHour)
const soundBusy=ref(false)
const modeLabel=computed(()=>mode.value==='demo'?'模拟数据':mode.value==='listening'?'我的播放记录':'我的收藏歌单')
const chapterTitle=computed(()=>mode.value==='playlist'?['推开这扇窗','收藏里的音乐','收藏最多的歌手','把喜欢的歌安放在一天','收藏里的声音','你想留下几点','把这一刻带走'][chapter.value]:chapters[chapter.value].title)
const peakHours=computed(()=>listenReport.value.peakHours)
const duration=timeUnit
const annualTime=computed(()=>duration(listenReport.value.totalSeconds))
const assignment=ref<Record<number,string>>({})
const selectedAssignment=ref(''), assignQuery=ref(''), memoryQuery=ref('')
const filterSongOptions=(query:string,current:string)=>{
  const q=query.trim().toLocaleLowerCase()
  const list=q?allSongs.value.filter(s=>(s.title+' '+s.artist).toLocaleLowerCase().includes(q)):allSongs.value
  const limited=list.slice(0,200)
  const existing=allSongs.value.find(s=>s.track_id===current)
  if(existing&&!limited.some(s=>s.track_id===existing.track_id))limited.unshift(existing)
  return limited
}
const assignmentOptions=computed(()=>filterSongOptions(assignQuery.value,selectedAssignment.value))
const memoryOptions=computed(()=>filterSongOptions(memoryQuery.value,memoryTrackId.value))
const currentAssigned=computed(()=>allSongs.value.find(s=>s.track_id===assignment.value[hourIndex.value]))
const currentHourSongs=computed(()=>listenReport.value.hourTracks[hourIndex.value]||[])
const currentHourSong=computed(()=>mode.value==='playlist'?currentAssigned.value:currentHourSongs.value[0])
const memoryDefaultSong=computed(()=>mode.value==='playlist'?allSongs.value.find(s=>s.track_id===assignment.value[memoryIndex.value]):listenReport.value.hourTracks[memoryIndex.value]?.[0])
const memorySong=computed(()=>allSongs.value.find(s=>s.track_id===memoryTrackId.value)??memoryDefaultSong.value)
const noteLength=computed(()=>graphemes(memoryNote.value).length)
const trackIndex=ref(0)
const recordTracks=computed(()=>allSongs.value)
const featuredTrack=computed(()=>recordTracks.value[Math.min(trackIndex.value,Math.max(0,recordTracks.value.length-1))])
const featuredListening=computed(()=>listenReport.value.tracks.find(t=>t.track_id===featuredTrack.value?.track_id))
const openStory=computed(()=>openingStory(mode.value,reportYear.value))
const annualStory=computed(()=>yearStory(mode.value,listenReport.value,playlistReport.value))
const hourPeakStory=computed(()=>peakStory(mode.value,listenReport.value))
const collectionPeakStory=computed(()=>topCollectionStory(playlistReport.value))
const collectionTopTie=computed(()=>playlistReport.value.artists.filter(a=>a.count===playlistReport.value.artists[0]?.count).length>1)
const timelineStory=computed(()=>dayIntro(mode.value))
const liveHourStory=computed(()=>selectedHourStory(mode.value,listenReport.value,hourIndex.value))
const recordStory=computed(()=>songStory(mode.value,featuredListening.value))
const rememberedStory=computed(()=>memoryStory(mode.value,listenReport.value,memoryIndex.value))
const recordSearch=ref(''), recordJumpNotice=ref('')
const recordSearchInput=ref<HTMLInputElement|null>(null)
const recordSearchResults=ref<HTMLElement|null>(null)
const recordMatches=computed(()=>findRecordMatches<TrackStat|PlaylistTrack>(recordTracks.value,recordSearch.value))
function jumpRecord(index:number){
  if(!recordTracks.value[index])return
  trackIndex.value=index
  recordSearch.value=''
  recordJumpNotice.value='已跳转到第 '+(index+1)+' 首。'
  nextTick(()=>recordSearchInput.value?.focus({preventScroll:true}))
}
function recordSearchKey(event:KeyboardEvent){
  if(event.isComposing)return
  if(event.key==='Escape'){event.preventDefault();recordSearch.value='';recordJumpNotice.value='';return}
  if(event.key==='ArrowDown'&&recordMatches.value.matches.length){
    event.preventDefault();recordSearchResults.value?.querySelector('button')?.focus();return
  }
  if(event.key==='Enter'&&recordMatches.value.matches.length){
    event.preventDefault();jumpRecord(recordMatches.value.matches[0].index)
  }
}
const paper=ref<HTMLElement|null>(null)

function resetSelections(){
  viewHour.value=18;memoryHour.value=18;memoryTrackId.value='';memoryNote.value='';assignment.value={};selectedAssignment.value='';assignQuery.value='';memoryQuery.value='';trackIndex.value=0;recordSearch.value='';recordJumpNotice.value='';shareNotice.value='';showShareField.value=false;clearPostcard()
}
function go(index:number){
  finishScrub()
  const next=Math.min(6,Math.max(0,index))
  if(next===2 && mode.value!=='playlist' && peakHours.value.length) viewHour.value=peakHours.value[0]
  if(next===0) opened.value=false
  else opened.value=true
  chapter.value=next
  nextTick(()=>{
    if(window.matchMedia('(max-width: 820px)').matches){
      // Every chapter starts at the same window; don't lock body scroll.
      window.scrollTo({top:0,behavior:'instant'})
    }
    paper.value?.scrollTo({top:0})
  })
}
function afterChapterEnter(){
  if(window.matchMedia('(max-width: 820px)').matches)window.scrollTo({top:0,behavior:'instant'})
  paper.value?.scrollTo({top:0})
}
function start(){go(1)}
function demo(){
  mode.value='demo';reportYear.value=YEAR;reportOffset.value=480;events.value=makeDemoData(YEAR)
  collection.value=[];playlistExpected.value=null;playlistExpectedIds.value=null;playlistMetadataConflict.value=false;playlistSourceId.value='';importSkipped.value=0
  resetSelections();closeImport();go(1)
}
function moveHour(delta:number,memory=false){
  if(memory)memoryHour.value=normaliseHour(memoryHour.value+delta)
  else viewHour.value=normaliseHour(viewHour.value+delta)
}
function rangeKey(event:KeyboardEvent,memory=false){
  finishScrub()
  const target=memory?memoryHour:viewHour
  const delta:Record<string,number>={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1,PageDown:-4,PageUp:4}
  if(event.key in delta){event.preventDefault();target.value=clampHour(target.value+delta[event.key])}
  else if(event.key==='Home'||event.key==='End'){event.preventDefault();target.value=event.key==='Home'?0:23}
}
function chooseHour(hour:number,memory=false){if(memory)memoryHour.value=clampHour(hour);else viewHour.value=clampHour(hour)}
function assignSong(){
  if(selectedAssignment.value && allSongs.value.some(s=>s.track_id===selectedAssignment.value)) assignment.value={...assignment.value,[hourIndex.value]:selectedAssignment.value}
}
function clearAssigned(){
  const copy={...assignment.value}; delete copy[hourIndex.value];assignment.value=copy
}
function moveRecord(delta:number){
  if(!recordTracks.value.length)return
  trackIndex.value=(trackIndex.value+delta+recordTracks.value.length)%recordTracks.value.length;recordJumpNotice.value=''
}
async function toggleAudio(){
  if(soundBusy.value)return
  soundBusy.value=true
  try { await audio.toggle() } finally { soundBusy.value=false }
}
function toggleMotion(){reducedMotion.value=!reducedMotion.value}
function onMemoryInput(event:Event){
  const el=event.target as HTMLTextAreaElement
  if((event as InputEvent).isComposing)return
  const next=limitGraphemes(el.value)
  if(next!==el.value)el.value=next
  memoryNote.value=next
}
function onMemoryHourChange(){memoryHour.value=clampHour(memoryHour.value)}

// Import only happens in the browser: no network connector or personal upload.
const importDialog=ref<HTMLDialogElement|null>(null)
const importTab=ref<'listening'|'playlist'>('listening')
const importRaw=ref(''), importFilename=ref(''), importYear=ref(YEAR), importOffset=ref(480)
const playlistUrl=ref(''), expectedCount=ref<number|string>(''), acceptIncomplete=ref(false)
const loadingFile=ref(false), importError=ref(''), previewStatus=ref<string>('')
let fileReadSequence=0
function cancelFileRead(){fileReadSequence++;loadingFile.value=false}
const listenPreview=shallowRef<ReturnType<typeof parseListeningFile>|null>(null)
const playlistPreview=shallowRef<ReturnType<typeof parsePlaylistFile>|null>(null)
const parsedLink=computed(()=>parsePlaylistLink(playlistUrl.value.trim()))
const offsetChoices=Array.from({length:105},(_,i)=>-720+i*15)
const activePreview=computed(()=>importTab.value==='listening'?listenPreview.value:playlistPreview.value)
// A manual declaration cannot overwrite contradictory metadata from the file.
const metadataConflict=computed(()=>{
  const p=playlistPreview.value
  if(!p)return false
  const manual=expectedCount.value!==''?Number(expectedCount.value):null
  return p.metadataConflict ||
    (manual!==null && p.expectedCount!==null && manual!==p.expectedCount)
})
const effectiveExpected=computed(()=>{
  if(metadataConflict.value)return null
  const numeric=Number(expectedCount.value)
  if(expectedCount.value!=='' && Number.isInteger(numeric) && numeric>0 && numeric<=100000)return numeric
  return playlistPreview.value?.expectedCount??null
})
const effectiveExpectedIds=computed(()=>metadataConflict.value?null:playlistPreview.value?.expectedTrackIds??null)
const previewPlaylistReport=computed(()=>playlistPreview.value?analysePlaylist(playlistPreview.value.records,effectiveExpected.value,effectiveExpectedIds.value,metadataConflict.value):null)
const incomplete=computed(()=>previewPlaylistReport.value && previewPlaylistReport.value.completeness!=='complete')
function openImport(tab: 'listening'|'playlist' = mode.value==='playlist'?'playlist':'listening'){
  cancelFileRead();importTab.value=tab;importRaw.value='';importFilename.value='';importYear.value=reportYear.value;importOffset.value=reportOffset.value
  playlistUrl.value='';expectedCount.value='';acceptIncomplete.value=false;importError.value='';previewStatus.value=''
  listenPreview.value=null;playlistPreview.value=null
  nextTick(()=>{if(importDialog.value&&!importDialog.value.open)importDialog.value.showModal()})
}
function closeImport(){cancelFileRead();if(importDialog.value?.open)importDialog.value.close()}
function setImportTab(tab:'listening'|'playlist'){
  if(importTab.value===tab)return
  cancelFileRead();importTab.value=tab;importRaw.value='';importFilename.value='';previewStatus.value='';importError.value='';acceptIncomplete.value=false;listenPreview.value=null;playlistPreview.value=null
}
function invalidatePreview(){listenPreview.value=null;playlistPreview.value=null;importError.value='';previewStatus.value='';acceptIncomplete.value=false}
function editRawImport(){cancelFileRead();importFilename.value='';invalidatePreview()}
async function readFile(event:Event){
  const input=event.target as HTMLInputElement
  const file=input.files?.[0]
  if(!file)return
  input.value=''
  cancelFileRead();invalidatePreview();importRaw.value='';importFilename.value=file.name
  if(file.size>20*1024*1024){importError.value='文件超过 20 MB，请拆分记录后再导入。';return}
  const sequence=++fileReadSequence
  loadingFile.value=true
  try{
    const raw=await file.text()
    if(sequence!==fileReadSequence)return
    importRaw.value=raw;previewImport()
  }
  catch{if(sequence===fileReadSequence)importError.value='无法读取文件，请确认文件格式或使用文本粘贴。'}
  finally{if(sequence===fileReadSequence)loadingFile.value=false}
}
function previewImport(){
  importError.value='';previewStatus.value=''
  if(!importRaw.value.trim()){importError.value='请先选择 CSV / JSON 文件，或粘贴实际记录。';return false}
  try{
    if(importTab.value==='listening'){
      listenPreview.value=parseListeningFile(importRaw.value);playlistPreview.value=null
    }else{
      if(playlistUrl.value.trim()&&!parsedLink.value){importError.value='无法识别网易云公开歌单链接。可清空链接，仅导入文件。';return false}
      if(expectedCount.value!==''&&(!Number.isInteger(Number(expectedCount.value))||Number(expectedCount.value)<1||Number(expectedCount.value)>100000)){importError.value='歌单总数应为 1 到 100,000 之间的整数。';return false}
      playlistPreview.value=parsePlaylistFile(importRaw.value);listenPreview.value=null
    }
    if(!activePreview.value?.records.length){importError.value='没有可以使用的有效记录，请检查格式或下载模板。';return false}
    previewStatus.value='已读取 '+activePreview.value.records.length.toLocaleString('zh-CN')+' 条有效记录。'
    return true
  }catch(error){importError.value=error instanceof Error?error.message:'无法识别此数据。';return false}
}
function confirmImport(){
  if(!previewImport())return
  if(importTab.value==='listening'){
    if(!Number.isInteger(importYear.value)||importYear.value<1900||importYear.value>2100){importError.value='请选择 1900–2100 之间的统计年份。';return}
    if(!listenPreview.value)return
    events.value=listenPreview.value.records;reportYear.value=importYear.value;reportOffset.value=importOffset.value;mode.value='listening';importSkipped.value=listenPreview.value.invalidCount
    collection.value=[];playlistExpected.value=null;playlistExpectedIds.value=null;playlistMetadataConflict.value=false;playlistSourceId.value=''
  }else{
    if(!playlistPreview.value)return
    if(incomplete.value&&!acceptIncomplete.value){
      importError.value='尚未确认歌单完整性。请勾选同意生成基于已导入资料的报告，或补齐数据。'
      return
    }
    collection.value=playlistPreview.value.records;playlistExpected.value=effectiveExpected.value;playlistExpectedIds.value=effectiveExpectedIds.value;playlistMetadataConflict.value=metadataConflict.value;playlistSourceId.value=parsedLink.value?.id??'';mode.value='playlist';importSkipped.value=playlistPreview.value.invalidCount
    events.value=[]
  }
  resetSelections();closeImport();go(1)
}
function downloadTemplate(format:'csv'|'json'){
  const data=importTab.value==='listening'?(format==='csv'?LISTEN_CSV_TEMPLATE:LISTEN_JSON_TEMPLATE):(format==='csv'?PLAYLIST_CSV_TEMPLATE:PLAYLIST_JSON_TEMPLATE)
  saveBlob(new Blob([typeof data==='string'?data:JSON.stringify(data,null,2)],{type:format==='csv'?'text/csv;charset=utf-8':'application/json;charset=utf-8'}),`${importTab.value}-template.${format}`)
}
const coverageLabel=computed(()=>{
  const r=playlistReport.value
  if(r.completeness==='complete')return r.verification==='ids'?'与来源提供的曲目 ID 清单一致':'与声明的曲目总数一致（仅数量校验）'
  if(r.completeness==='partial')return '部分歌单 · 缺 '+(r.missingCount??'未知')+' 首'
  if(r.completeness==='over')return '数量与声明总数不一致'
  return '总曲目数未知 · 仅分析已导入数据'
})

// Our postcard is drawn from the same scene assets in a separate 1080×1440 canvas.
const postcardBlob=shallowRef<Blob|null>(null),postcardUrl=ref(''),postcardBusy=ref(false),postcardError=ref('')
let postcardSequence=0
function clearPostcard(){
  postcardSequence++;postcardBusy.value=false
  if(postcardUrl.value)URL.revokeObjectURL(postcardUrl.value)
  postcardBlob.value=null;postcardUrl.value='';postcardError.value=''
}
async function makePostcard(){
  if(postcardBusy.value)return
  clearPostcard()
  const seq=++postcardSequence;postcardBusy.value=true
  try{
    const result=await renderPostcard({hour:memoryHour.value,title:memorySong.value?.title,artist:memorySong.value?.artist,note:memoryNote.value.trim()?memoryNote.value:rememberedStory.value.cardLine,mode:mode.value,year:mode.value==='playlist'?undefined:reportYear.value})
    if(seq!==postcardSequence)return
    postcardBlob.value=result;postcardUrl.value=URL.createObjectURL(result)
  }catch(e){if(seq===postcardSequence)postcardError.value=e instanceof Error?e.message:'生成失败，请重试。'}
  finally{if(seq===postcardSequence)postcardBusy.value=false}
}
async function finishMemory(){go(6);await makePostcard()}
function savePostcard(){
  if(postcardBlob.value) saveBlob(postcardBlob.value,`一年听成一天-${hourLabel(memoryHour.value).replace(':','')}.png`)
}
const shareNotice=ref(''),showShareField=ref(false),shareInput=ref<HTMLInputElement|null>(null)
const shareUrl=computed(()=>typeof window==='undefined'?'':window.location.origin+window.location.pathname)
const localPreview=computed(()=>typeof window==='undefined'||!/^https?:$/.test(window.location.protocol)||['localhost','127.0.0.1','[::1]'].includes(window.location.hostname))
async function sharePage(){
  shareNotice.value='';showShareField.value=false
  if(!/^https?:/.test(shareUrl.value)){shareNotice.value='当前是本地文件，部署后可分享网页链接。';return}
  try{
    if(!localPreview.value&&navigator.share){await navigator.share({title:'一年，听成一天',text:'把这一年的每个钟点，重新听一遍。',url:shareUrl.value});shareNotice.value='链接分享完成。'}
    else{await navigator.clipboard.writeText(shareUrl.value);shareNotice.value=localPreview.value?'已复制本机预览链接；部署后才可以分享给其他人。':'已复制页面链接，不包含你的个人记录。'}
  }catch(error){
    if(error instanceof DOMException&&error.name==='AbortError')return
    showShareField.value=true;shareNotice.value=localPreview.value?'当前是本机预览。可手动复制链接，部署后再分享。':'请手动复制以下链接。';await nextTick();shareInput.value?.select()
  }
}
watch([memoryHour,memoryTrackId,memoryNote,mode,()=>memorySong.value?.track_id,()=>rememberedStory.value.cardLine],()=>{if(postcardBlob.value||postcardBusy.value)clearPostcard()})
watch(hourIndex,()=>{selectedAssignment.value=assignment.value[hourIndex.value]||''})
watch(chapter,index=>{if(index===6&&!postcardUrl.value&&!postcardBusy.value)void makePostcard()})
let motionQuery:MediaQueryList|null=null
function motionChanged(e:MediaQueryListEvent){reducedMotion.value=e.matches}
onMounted(()=>{
  motionQuery=window.matchMedia('(prefers-reduced-motion: reduce)');motionQuery.addEventListener('change',motionChanged)
  window.addEventListener('pointerup',finishScrub)
  window.addEventListener('pointercancel',finishScrub)
  window.addEventListener('blur',finishBlur)
  document.addEventListener('visibilitychange',backgrounded)
})
onBeforeUnmount(()=>{
  clearPostcard();pauseVisual();motionQuery?.removeEventListener('change',motionChanged);audio.stop()
  window.removeEventListener('pointerup',finishScrub);window.removeEventListener('pointercancel',finishScrub);window.removeEventListener('blur',finishBlur)
  document.removeEventListener('visibilitychange',backgrounded)
})
</script>

<template>
  <div class="experience" :class="{ 'motion-reduced':reducedMotion, 'intro':chapter===0 }" :style="{...themeVariables,'--active-hour':sceneHour}" data-testid="experience" :data-chapter="chapter" :data-selected-hour="selectedHour" :data-scrubbing="scrubbing" :data-theme-transitioning="visualTransitioning" :data-visual-pending="visualPending">
    <MaterialBackdrop variant="shell" :colors="[themeVariables['--theme-bg'],themeVariables['--theme-glow'],themeVariables['--theme-edge']]" />
    <header class="masthead">
      <a href="#" class="wordmark" @click.prevent="go(0)" aria-label="一年，听成一天，返回开场">
        <span class="brand-glyph" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
        <span>一年，听成一天<small>A YEAR IN A DAY</small></span>
      </a>
      <div class="header-center"><span class="tiny-rule"></span>一扇窗 · 一整年<span class="tiny-rule"></span></div>
      <div class="utility-bar">
        <button v-if="chapter!==0" type="button" class="import-shortcut" data-testid="open-import" @click="openImport()">导入记录</button>
        <button type="button" class="icon-button" data-testid="sound-toggle" :aria-pressed="audio.enabled.value" :disabled="soundBusy" @click="toggleAudio" :aria-label="audio.enabled.value?'关闭原创场景配乐':'开启原创场景配乐'" :title="audio.enabled.value?'关闭原创场景配乐':'开启原创场景配乐'">
          <svg v-if="audio.enabled.value" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M3 9v6h4l5 4V5L7 9H3Z" stroke="currentColor" stroke-width="1.5"/><path d="M15 8c3 2 3 6 0 8m2-11c5 4 5 10 0 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
          <svg v-else viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M3 9v6h4l5 4V5L7 9H3Z" stroke="currentColor" stroke-width="1.5"/><path d="m16 10 5 5m0-5-5 5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
        </button>
        <button type="button" class="icon-button motion-button" data-testid="motion-toggle" :aria-pressed="reducedMotion" @click="toggleMotion" :aria-label="reducedMotion?'恢复动态效果':'减少动态效果'" :title="reducedMotion?'恢复动态效果':'减少动态效果'">
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M3 15c4 0 3-7 7-7s3 7 7 7c2 0 3-2 4-5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><path v-if="reducedMotion" d="m4 20 16-16" stroke="currentColor" stroke-width="1.5"/></svg>
        </button>
      </div>
    </header>

    <main class="stage">
      <div class="scene-column">
        <div class="scene-frame" aria-label="窗外随时间变化的电影感江景">
          <WindowScene :hour="sceneHour" :scrubbing="scrubbing || visualPending" :closed="chapter===0 && !opened" :reduced-motion="reducedMotion" />
          <div class="scene-veil"></div>
          <button v-if="chapter===0" class="scene-open-button" type="button" @click="start"><span>推开这扇窗</span><span aria-hidden="true">→</span></button>
          <div class="scene-caption">
            <div><span class="scene-clock">{{ hourLabel(sceneHour) }}</span><span class="scene-period">{{ periodLabel(sceneHour) }}</span></div>
            <span class="scene-print">CITY BY THE RIVER<br>TIME · LIGHT · SOUND</span>
          </div>
        </div>
        <div class="scene-bookmark"><span>{{ scrubbing?'正在选时 · 松手后换景':visualTransitioning?'窗景缓缓变化中':'FIG. '+chapters[chapter].number+' / 07' }}</span><span>原创场景配乐 · {{ audio.enabled.value ? (audio.playing.value?'播放中':'已暂停') : '静音' }}</span></div>
        <p v-if="audio.error.value" class="sound-error" role="status">{{ audio.error.value }}，你仍可继续浏览。</p>
      </div>

      <section ref="paper" class="paper" aria-label="音乐报告">
        <MaterialBackdrop variant="paper" :colors="[themeVariables['--day-paper'],themeVariables['--theme-paper-glow']]" />
        <div class="paper-top">
          <span class="eyebrow">CHAPTER {{ chapters[chapter].roman }} <i></i> {{ chapters[chapter].english }}</span>
          <span class="source-badge" data-testid="source-badge" :class="mode"> <i></i>{{ modeLabel }}</span>
        </div>

        <Transition name="chapter" mode="out-in" @after-enter="afterChapterEnter">
          <div class="chapter-body" :key="chapter" data-testid="chapter" :data-step="chapter">
            <!-- I -->
            <div v-if="chapter===0" class="intro-content">
              <p class="intro-date">{{ mode==='playlist'?'一份收藏，许多时刻':reportYear+' · 音乐记忆' }}</p>
              <h1>一年，<br><span>听成一天。</span></h1>
              <p class="intro-sub">{{ openStory.sub }}</p>
              <p class="intro-description">{{ openStory.description }}</p>
              <div class="intro-actions">
                <button type="button" class="primary-button" data-testid="start-demo" @click="start"><span>{{ mode==='demo'?'开始体验':'继续我的报告' }}</span><span class="arrow-icon">→</span></button>
                <button type="button" class="text-button" data-testid="open-import" @click="openImport()">导入我的记录 <span>↗</span></button>
              </div>
              <div class="intro-note"><span>数据仅在此浏览器处理</span><span>·</span><button type="button" class="plain-link" @click="go(1)">跳过开场</button></div>
            </div>

            <!-- II -->
            <div v-else-if="chapter===1" class="report-section">
              <h2>{{ chapterTitle }}</h2>
              <template v-if="mode!=='playlist'">
                <p class="chapter-lede" data-testid="story-year">{{ annualStory }}</p>
                <div class="metric-hero" :class="{'long-metric':annualTime.number.length>=6}" data-testid="total-duration"><strong>{{ annualTime.number }}</strong><span>{{ annualTime.unit }}</span></div>
                <div class="metric-caption">年度有效播放时长 · <DurationText :seconds="listenReport.totalSeconds" /></div>
                <div class="stat-strip">
                  <div><strong data-testid="days">{{ listenReport.days }}</strong><span>有音乐的日子</span></div>
                  <div><strong data-testid="track-count">{{ listenReport.trackCount }}</strong><span>首不同的歌</span></div>
                  <div><strong data-testid="artist-count">{{ listenReport.artistCount }}</strong><span>位歌手</span></div>
                </div>
                <div class="month-section">
                  <div class="section-label"><span>窗台上的十二道光</span><span>MONTH BY MONTH</span></div>
                  <div class="month-bars" role="img" aria-label="十二个月的实际播放时长">
                    <div v-for="(value,idx) in listenReport.months" :key="idx" class="month-column" :title="(idx+1)+'月：'+formatDuration(value)">
                      <div class="light-well"><div class="light-bar" :style="{height:Math.max(value?4:0,barRatio(value,listenReport.months)*100)+'%'}"></div></div><span>{{ idx+1 }}</span>
                    </div>
                  </div>
                  <p v-if="!listenReport.totalSeconds" class="soft-note">本年度没有有效播放时长，仍可慢慢探索窗景。</p>
                </div>
                <p class="fineprint">{{ reportYear }} · {{ timezoneLabel(reportOffset) }} · 按实际秒数计算，跨年记录按边界裁剪。</p>
              </template>
              <template v-else>
                <p class="chapter-lede" data-testid="story-year">{{ annualStory }}</p>
                <div class="metric-hero" :class="{'long-metric':String(playlistReport.trackCount).length>=6}"><strong data-testid="playlist-track-count">{{ playlistReport.trackCount }}</strong><span>首收藏</span></div>
                <div class="metric-caption" data-testid="playlist-coverage">{{ coverageLabel }}</div>
                <div class="stat-strip">
                  <div><strong>{{ playlistReport.artistCount }}</strong><span>位歌手</span></div>
                  <div><strong>{{ playlistReport.albumCount }}</strong><span>张已知专辑</span></div>
                  <div><strong>{{ playlistReport.knownDurationCount }}</strong><span>首有时长信息</span></div>
                </div>
                <div class="paper-note" v-if="playlistReport.catalogSeconds!==null">
                  <span>已知歌曲的总曲长</span><b><DurationText :seconds="playlistReport.catalogSeconds" /></b><small>这是曲目自身的长度，不是年度听歌时长。</small>
                </div>
                <div v-if="playlistReport.genres.length" class="tag-line"><span v-for="g in playlistReport.genres.slice(0,5)" :key="g.genre">{{ g.genre }} · {{ g.count }}</span></div>
                <p class="fineprint">歌单 {{ playlistSourceId||'本地导入' }} · 分析范围仅为已导入曲目。不会推断实际播放日期、时段或次数。</p>
              </template>
            </div>

            <!-- III -->
            <div v-else-if="chapter===2" class="report-section peak-section">
              <template v-if="mode!=='playlist'">
                <h2>总有一个钟点，<br>有更多音乐经过。</h2>
                <template v-if="peakHours.length">
                  <div class="clock-highlight" data-testid="peak-hour">{{ hourLabel(peakHours[0]) }}<span>{{ periodLabel(peakHours[0]) }}</span></div>
                  <p class="chapter-lede" data-testid="story-hour">{{ hourPeakStory }}</p>
                  <div class="paper-note"><span>此钟点累计播放时长</span><b><DurationText :seconds="listenReport.hours[peakHours[0]]" /></b></div>
                  <div v-if="listenReport.hourTracks[peakHours[0]]?.length" class="representative">
                    <span class="mini-disc" aria-hidden="true"><i></i></span><div><small>此时段播放时长最多的歌曲</small><b>{{ listenReport.hourTracks[peakHours[0]][0].title }}</b><span>{{ listenReport.hourTracks[peakHours[0]][0].artist }}</span></div>
                  </div>
                </template>
                <template v-else><div class="clock-highlight">—<span>没有高峰时段</span></div><p class="chapter-lede" data-testid="story-hour">{{ hourPeakStory }}</p></template>
              </template>
              <template v-else>
                <h2>反复收藏的声音，<br>是你留下的线索。</h2>
                <div class="clock-highlight artist-highlight">{{ playlistReport.artists[0]?.artist||'—' }}<span>{{ collectionTopTie?'并列收藏曲目数最多的歌手之一':'收藏曲目数最多的歌手' }}</span></div>
                <p class="chapter-lede" data-testid="story-hour">{{ collectionPeakStory }}</p>
                <div class="paper-note"><span>不推断听歌钟点</span><small>收藏链接本身并不提供播放时间。下一页，把喜欢的歌亲手放进属于你的一天。</small></div>
              </template>
            </div>

            <!-- IV -->
            <div v-else-if="chapter===3" class="report-section timeline-section">
              <h2>{{ mode==='playlist'?'把喜欢的歌安放在一天':'用手指拨动时间' }}</h2>
              <p class="chapter-lede">{{ timelineStory }}</p>
              <div class="timeline-heading"><span class="current-time" data-testid="current-hour">{{ hourLabel(viewHour) }}</span><span>{{ periodLabel(viewHour) }}<small> / {{ mode==='playlist'?'我的收藏时刻':mode==='demo'?'模拟数据时段':'实际数据时段' }}</small></span></div>
              <div class="timeline">
                <div class="hour-bars">
                  <button v-for="h in 24" :key="h" type="button" class="hour-mark" :class="{active:hourIndex===h-1,assigned:assignment[h-1]}" :data-testid="'hour-'+(h-1)" :aria-label="hourLabel(h-1)" :aria-pressed="hourIndex===h-1" @click="chooseHour(h-1)">
                    <span class="bar" :style="{height:(mode==='playlist'?(assignment[h-1]?90:12):barRatio(listenReport.hours[h-1]||0,listenReport.hours)*100)+'%'}"></span>
                  </button>
                </div>
                <div class="timeline-ticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>23</span></div>
                <label class="range-label" for="time-range">拖动时间刻度 · 松手后换景</label>
                <input id="time-range" v-model.number="viewHour" data-testid="timeline-range" class="time-range" type="range" min="0" max="23" step="1" :aria-valuetext="hourLabel(viewHour)" @pointerdown="beginScrub($event)" @change="chooseHour(viewHour)" @pointerup="finishScrub($event)" @pointercancel="finishScrub($event)" @keydown="rangeKey($event)">
              </div>
              <div class="hour-controls">
                <button type="button" data-testid="prev-hour" class="outline-button" @click="moveHour(-1)" aria-label="上一小时">← <span>上一小时</span></button>
                <span>{{ hourLabel(viewHour) }}</span>
                <button type="button" data-testid="next-hour" class="outline-button" @click="moveHour(1)" aria-label="下一小时"><span>下一小时</span> →</button>
              </div>
              <template v-if="mode!=='playlist'">
                <template v-if="listenReport.hours[hourIndex]>0">
                  <div class="hour-detail"><div><small>这一个钟点，累计听歌</small><b><DurationText :seconds="listenReport.hours[hourIndex]" /></b></div><div v-if="currentHourSong"><small>代表歌曲</small><b>{{ currentHourSong.title }}</b><span>{{ currentHourSong.artist }}</span></div></div>
                  <p class="fineprint hour-story" data-testid="story-selected-hour">{{ liveHourStory }}</p>
                </template>
                <div v-else class="paper-note" data-testid="story-selected-hour">{{ liveHourStory }}</div>
              </template>
              <template v-else>
                <div class="assign-box">
                  <label for="assign-song">为此刻选一首收藏歌曲</label>
                  <input v-if="allSongs.length>200" v-model="assignQuery" type="search" class="song-search" placeholder="搜索曲名或歌手" aria-label="筛选收藏歌曲"><div class="select-row"><select id="assign-song" v-model="selectedAssignment" data-testid="assign-song"><option value="">选择一首歌</option><option v-for="song in assignmentOptions" :key="song.track_id" :value="song.track_id">{{ song.title }} · {{ song.artist }}</option></select><button type="button" class="outline-button" :disabled="!selectedAssignment" data-testid="assign-confirm" @click="assignSong">安放</button></div>
                  <p v-if="currentAssigned" class="fineprint">你在 {{ hourLabel(viewHour) }} 放下了《{{ currentAssigned.title }}》<button type="button" class="plain-link" @click="clearAssigned">移除</button></p><p v-else class="fineprint">此刻未安放歌曲。所有安放都来自你的主动选择。</p>
                </div>
              </template>
            </div>

            <!-- V -->
            <div v-else-if="chapter===4" class="report-section songs-section">
              <h2>{{ mode==='playlist'?'收藏里的声音':'那些反复听过的歌' }}</h2>
              <p class="chapter-lede" data-testid="story-song">{{ recordStory }}</p>
              <template v-if="featuredTrack">
                <div class="record-spread">
                  <div class="vinyl" aria-hidden="true"><div class="vinyl-center"><small>TRACK</small><b>{{ String(trackIndex+1).padStart(2,'0') }}</b><i></i></div></div>
                  <div class="track-copy"><p class="eyebrow">{{ mode==='playlist'?'COLLECTION':'PLAYED BY TIME' }}</p><h3 data-testid="featured-track">{{ featuredTrack.title }}</h3><p>{{ featuredTrack.artist }}</p><small v-if="mode!=='playlist'&&featuredListening"><DurationText :seconds="featuredListening.seconds" /> · <span class="play-count">{{ featuredListening.plays }} 次有效播放</span></small></div>
                </div>
                <div class="record-navigation"><button type="button" class="outline-button" @click="moveRecord(-1)" aria-label="上一首">←</button><span>{{ trackIndex+1 }} / {{ recordTracks.length }}</span><button type="button" class="outline-button" @click="moveRecord(1)" aria-label="下一首">→</button></div>
                <div v-if="mode!=='playlist'&&featuredListening" class="date-line"><span>本年可计入最早日期 · {{ featuredListening.firstDate }}</span><span>本年可计入最晚日期 · {{ featuredListening.lastDate }}</span></div>
                <div class="record-find">
                  <label for="record-search">查找歌名或歌手</label>
                  <input id="record-search" ref="recordSearchInput" v-model="recordSearch" data-testid="record-search" type="search" placeholder="输入关键词，快速跳转" aria-describedby="record-search-status" @input="recordJumpNotice=''" @keydown="recordSearchKey">
                  <p id="record-search-status" class="fineprint record-find-status" role="status" data-testid="record-search-status">{{ recordSearch.trim()?(recordMatches.total?'找到 '+recordMatches.total+' 首'+(recordMatches.total>recordMatches.matches.length?'（显示前 '+recordMatches.matches.length+' 首，可继续筛选）':'')+'。回车跳到首个结果。':'没有匹配的歌曲，试试其他关键词。'):recordJumpNotice }}</p>
                  <ul v-if="recordMatches.matches.length" ref="recordSearchResults" class="record-results" aria-label="匹配歌曲">
                    <li v-for="match in recordMatches.matches" :key="match.song.track_id">
                      <button type="button" data-testid="record-result" :data-track-id="match.song.track_id" :data-record-index="match.index" @click="jumpRecord(match.index)"><span class="record-result-position">{{ match.index+1 }}</span><span class="record-result-name"><b>{{ match.song.title }}</b><small>{{ match.song.artist }}</small></span><span aria-hidden="true">→</span></button>
                    </li>
                  </ul>
                </div>
              </template>
              <div v-else class="paper-note">还没有可以翻阅的歌曲。你仍然可以选择窗外的一个时刻。</div>
              <div class="artist-roll" v-if="mode==='playlist'?playlistReport.artists.length:listenReport.artists.length">
                <div class="section-label"><span>{{ mode==='playlist'?'收藏歌手':'年度歌手 · 按时长' }}</span><span>ARTISTS</span></div>
                <div class="artist-row" v-for="artist in (mode==='playlist'?playlistReport.artists:listenReport.artists).slice(0,3)" :key="artist.artist"><span>{{ artist.artist }}</span><span><template v-if="'count' in artist">{{ artist.count }} 首</template><DurationText v-else :seconds="artist.seconds" /></span></div>
              </div>
            </div>

            <!-- VI -->
            <div v-else-if="chapter===5" class="report-section memory-section">
              <p class="intro-date">不是排行榜，是你的选择。</p>
              <h2>如果只能留下一天<br>中的一个时刻……</h2>
              <p class="chapter-lede" data-testid="story-memory">{{ rememberedStory.selection }}</p>
              <div class="clock-highlight memory-clock" data-testid="memory-hour">{{ hourLabel(memoryHour) }}<span>{{ periodLabel(memoryHour) }} · 我的纪念时刻</span></div>
              <label class="range-label" for="memory-range">选择纪念时刻 · 松手后换景</label>
              <input id="memory-range" v-model.number="memoryHour" data-testid="memory-range" class="time-range" type="range" min="0" max="23" step="1" :aria-valuetext="hourLabel(memoryHour)" @pointerdown="beginScrub($event,true)" @change="onMemoryHourChange" @pointerup="finishScrub($event)" @pointercancel="finishScrub($event)" @keydown="rangeKey($event,true)">
              <div class="hour-controls"><button class="outline-button" type="button" data-testid="memory-prev-hour" @click="moveHour(-1,true)" aria-label="纪念时刻上一小时">←</button><span>00:00 — 23:00</span><button class="outline-button" type="button" data-testid="memory-next-hour" @click="moveHour(1,true)" aria-label="纪念时刻下一小时">→</button></div>
              <div class="memory-form">
                <label for="memory-song">这一刻的歌（可选）</label>
                <input v-if="allSongs.length>200" v-model="memoryQuery" type="search" class="song-search" placeholder="搜索曲名或歌手" aria-label="筛选纪念歌曲"><select id="memory-song" v-model="memoryTrackId" data-testid="memory-song"><option value="">{{ memoryDefaultSong?'当前代表歌曲：'+memoryDefaultSong.title:'不指定歌曲 / 当前时段代表歌曲' }}</option><option v-for="song in memoryOptions" :key="song.track_id" :value="song.track_id">{{ song.title }} · {{ song.artist }}</option></select>
                <label for="memory-note">在明信片上写一句话（留空则采用短笺）</label>
                <textarea id="memory-note" :value="memoryNote" @input="onMemoryInput" @compositionend="onMemoryInput" data-testid="memory-note" rows="2" :placeholder="rememberedStory.cardLine"></textarea>
                <span class="character-count" data-testid="memory-count">{{ noteLength }} / 40</span>
              </div>
              <button type="button" class="primary-button" data-testid="generate-postcard" @click="finishMemory">留下这一刻 <span class="arrow-icon">→</span></button>
            </div>

            <!-- VII -->
            <div v-else class="report-section postcard-section">
              <h2>把这一刻带走。</h2>
              <p class="chapter-lede" data-testid="story-postcard">{{ rememberedStory.closing }}</p>
              <div class="postcard-preview" :aria-busy="postcardBusy">
                <img v-if="postcardUrl" :src="postcardUrl" data-testid="postcard-image" alt="你的音乐明信片预览" />
                <div v-else-if="postcardBusy" class="postcard-placeholder" role="status"><small>CREATING YOUR MOMENT</small><span>正在绘制明信片…</span></div>
                <div v-else class="postcard-placeholder"><span>{{ postcardError||'点击生成你的音乐明信片' }}</span><button class="outline-button" type="button" @click="makePostcard()">重新生成</button></div>
              </div>
              <button type="button" class="primary-button" data-testid="save-postcard" :disabled="!postcardBlob||postcardBusy" @click="savePostcard">保存高清明信片 <span class="arrow-icon">↓</span></button>
              <div class="postcard-actions"><button type="button" class="text-button" @click="go(5)">重新选择时间</button><button type="button" class="text-button" data-testid="share-page" @click="sharePage">分享页面链接 ↗</button></div>
              <p v-if="shareNotice" class="fineprint" role="status">{{ shareNotice }}</p><input v-if="showShareField" ref="shareInput" class="share-field" readonly :value="shareUrl" aria-label="可复制页面链接">
              <button type="button" class="plain-link replay" @click="go(0)">重新体验这一年 ↺</button>
              <p class="fineprint">1080 × 1440 PNG · 不是网页截图 · 分享页面不包含个人数据。</p>
            </div>
          </div>
        </Transition>

        <footer class="chapter-footer">
          <div class="chapter-nav" aria-label="章节导航">
            <button type="button" class="nav-arrow" data-testid="nav-prev" :disabled="chapter===0" @click="go(chapter-1)" aria-label="上一章">←</button>
            <div class="chapter-dots">
              <button type="button" v-for="(item,idx) in chapters" :key="item.number" :class="{current:chapter===idx}" :aria-current="chapter===idx?'step':undefined" :aria-label="'第 '+(idx+1)+' 章 '+item.title" :title="item.title" @click="go(idx)"><span></span></button>
            </div>
            <button type="button" class="nav-arrow" data-testid="nav-next" :disabled="chapter===6" @click="go(chapter+1)" aria-label="下一章">→</button>
          </div>
          <div class="footer-meta"><span>{{ chapters[chapter].number }} / 07</span><span v-if="importSkipped">已跳过 {{ importSkipped }} 条无效记录</span><span v-else>在这里，时间很慢。</span></div>
        </footer>
      </section>
    </main>
    <footer class="site-footer"><span>原创互动音乐项目 · 非网易云官方作品</span><span>数据不离开你的浏览器</span></footer>

    <dialog ref="importDialog" class="import-dialog" data-testid="import-dialog" aria-labelledby="import-heading" @cancel="closeImport" @click.self="closeImport">
      <div class="import-sheet">
        <div class="dialog-head"><div><p class="eyebrow">YOUR OWN MUSIC</p><h2 id="import-heading">导入你的记录</h2></div><button class="icon-button close-button" type="button" @click="closeImport" aria-label="关闭导入窗口">×</button></div>
        <p class="chapter-lede">只在浏览器本地分析文件。不会上传歌曲列表、账号或播放记录。</p>
        <div class="import-tabs" role="tablist" aria-label="数据类型">
          <button type="button" role="tab" data-testid="mode-listening" :aria-selected="importTab==='listening'" @click="setImportTab('listening')">年度播放记录</button>
          <button type="button" role="tab" data-testid="mode-playlist" :aria-selected="importTab==='playlist'" @click="setImportTab('playlist')">我的收藏歌单</button>
        </div>
        <div v-if="importTab==='listening'" class="import-fields">
          <p>上传实际播放记录（CSV 或 JSON），包含歌曲 ID、歌名、歌手、开始时间、实际播放秒数及唯一事件 ID。需要含时区的真实时间戳。</p>
          <div class="field-row">
            <label>统计年份<input type="number" data-testid="import-year" min="1900" max="2100" v-model.number="importYear"></label>
            <label>统计时区（固定偏移）<select v-model.number="importOffset" data-testid="import-timezone"><option v-for="offset in offsetChoices" :key="offset" :value="offset">{{ timezoneLabel(offset) }}{{offset===480?' · 中国标准时间':''}}</option></select></label>
          </div>
        </div>
        <div v-else class="import-fields">
          <label for="playlist-link">网易云歌单链接（可选）</label>
          <input id="playlist-link" data-testid="playlist-link" type="url" v-model="playlistUrl" placeholder="https://music.163.com/playlist?id=…" @input="invalidatePreview" :aria-invalid="!!playlistUrl&&!parsedLink">
          <p class="link-status" v-if="parsedLink">已识别歌单 ID {{ parsedLink.id }}。当前模式不直连平台获取歌曲；请上传已导出的曲目数据。</p>
          <p class="link-status error" v-else-if="playlistUrl">无法识别这个网易云歌单链接。</p>
          <p v-else>浏览器无法保证从公开链接取得全量曲目。使用平台允许的导出数据，或粘贴 local CSV/JSON。收藏歌单不等于实际播放历史。</p>
          <label for="expected-count">歌单实际总曲目数（如已知）</label><input id="expected-count" type="number" min="1" max="100000" data-testid="expected-count" v-model="expectedCount" placeholder="未知时留空">
        </div>
        <div class="file-input-row">
          <label for="import-file" class="upload-button">选择 CSV / JSON<input id="import-file" data-testid="import-file" type="file" accept=".csv,.json,text/csv,application/json" @change="readFile"></label>
          <span v-if="importFilename">{{ importFilename }}</span><span v-else>也可以直接粘贴文本。</span>
        </div>
        <label for="import-text" class="range-label">粘贴数据</label><textarea id="import-text" data-testid="import-text" v-model="importRaw" @input="editRawImport" rows="4" placeholder="CSV 或 JSON 文本…"></textarea>
        <div class="template-links"><button type="button" class="plain-link" @click="downloadTemplate('csv')">下载 CSV 模板 ↓</button><button type="button" class="plain-link" @click="downloadTemplate('json')">下载 JSON 模板 ↓</button></div>
        <div v-if="activePreview" class="import-preview" data-testid="import-preview">
          <b>{{ previewStatus||'已解析数据' }}</b><span>无效 {{ activePreview.invalidCount }} 条 · 重复 {{ activePreview.duplicateCount }} 条</span>
          <span v-if="previewPlaylistReport">已导入 {{ previewPlaylistReport.trackCount }} 首，声明总数 {{ previewPlaylistReport.expectedCount??'未知' }}，{{ previewPlaylistReport.completeness==='complete'?(previewPlaylistReport.verification==='ids'?'与来源提供的 ID 清单一致':'与声明总数一致（仅数量校验）'):previewPlaylistReport.completeness==='partial'?'缺 '+previewPlaylistReport.missingCount+' 首':'完整性未确认 / 数量不一致' }}。<template v-if="previewPlaylistReport.unexpectedCount"> 另有 {{ previewPlaylistReport.unexpectedCount }} 个额外 ID。</template></span>
          <span v-if="metadataConflict && importTab==='playlist'">声明数量与文件资料存在冲突，不能认为导入完整；请核对或明确同意部分报告。</span><ul v-if="activePreview.issues.length"><li v-for="(issue,i) in activePreview.issues.slice(0,5)" :key="i">{{ issue.row }}：{{ issue.message }}</li></ul><span v-if="activePreview.issues.length>5">另有 {{ activePreview.issues.length-5 }} 条提示。</span>
        </div>
        <label v-if="importTab==='playlist'" class="checkbox-row"><input type="checkbox" v-model="acceptIncomplete" data-testid="accept-incomplete">若完整性未验证，我同意仅基于已导入的曲目生成报告，并标注范围。</label>
        <p v-if="importError" role="alert" data-testid="import-error" class="import-error">{{ importError }}</p>
        <div class="import-actions"><button type="button" class="outline-button" @click="previewImport" :disabled="loadingFile">核对数据</button><button type="button" class="primary-button" data-testid="confirm-import" :disabled="loadingFile" @click="confirmImport">生成我的报告 →</button></div>
        <button type="button" class="plain-link" @click="demo()">先体验模拟数据 ↗</button>
      </div>
    </dialog>
  </div>
</template>
