export function normaliseHour(value: number): number {
  return ((Math.round(value) % 24) + 24) % 24
}
/** A bounded position on the 24-hour slider; cyclic arrows use normaliseHour instead. */
export function clampHour(value: number): number {
  return Number.isFinite(value) ? Math.max(0,Math.min(23,Math.round(value))) : 0
}
export function hourLabel(value: number): string {
  return String(normaliseHour(value)).padStart(2,'0') + ':00'
}
export function periodLabel(value: number): string {
  const h=normaliseHour(value)
  return h<5?'深夜':h<10?'清晨':h<16?'日间':h<20?'黄昏':'夜晚'
}
export function graphemes(text: string): string[] {
  if (typeof Intl.Segmenter === 'function') return [...new Intl.Segmenter('zh-CN',{granularity:'grapheme'}).segment(text)].map(x=>x.segment)
  return Array.from(text)
}
export function limitGraphemes(value:string, count=40) { return graphemes(value).slice(0,count).join('') }
export function durationParts(value: number): string[] {
  const milliseconds = Number.isFinite(value) ? Math.max(0,Math.round(value*1000)) : 0
  const h = Math.floor(milliseconds/3600000)
  const m = Math.floor(milliseconds%3600000/60000)
  const seconds = (milliseconds%60000)/1000
  const sec=seconds.toFixed(3).replace(/\.?0+$/,'')||'0'
  if (h) return [`${h.toLocaleString('zh-CN')} 小时`,`${String(m).padStart(2,'0')} 分`,`${sec.padStart(2,'0')} 秒`]
  if (m) return [`${m} 分`,`${sec.padStart(2,'0')} 秒`]
  return [`${sec} 秒`]
}
export function formatDuration(value:number) {
  return durationParts(value).join(' ')
}
export function timeUnit(value:number) {
  if (value>=3600) return {number:(value/3600).toFixed(1).replace(/\.0$/,''), unit:'小时'}
  if (value>=60) return {number:(value/60).toFixed(1).replace(/\.0$/,''),unit:'分钟'}
  return {number:Math.max(0,Math.round(value*1000)/1000).toString(),unit:'秒'}
}
export function timezoneLabel(offset:number) {
  if (offset===0) return 'UTC+00:00'
  const h=String(Math.floor(Math.abs(offset)/60)).padStart(2,'0')
  const m=String(Math.abs(offset)%60).padStart(2,'0')
  return `UTC${offset>0?'+':'−'}${h}:${m}`
}
export function barRatio(value:number, all:number[]) {
  const max=Math.max(0,...all)
  return max ? Math.max(0,value)/max : 0
}
export interface SearchableSong { track_id:string;title:string;artist:string }
export interface SongMatch<T extends SearchableSong> { song:T;index:number }
/** No change to ranking or source order. Distinct IDs remain distinct even when titles match. */
export function findRecordMatches<T extends SearchableSong>(songs:readonly T[],query:string,limit=8):{matches:SongMatch<T>[];total:number}{
  const q=query.trim().toLocaleLowerCase()
  const matches:SongMatch<T>[]=[]
  let total=0
  if(q) songs.forEach((song,index)=>{
    if((song.title+' '+song.artist).toLocaleLowerCase().includes(q)){
      total++
      if(matches.length<limit)matches.push({song,index})
    }
  })
  return {matches,total}
}
export function saveBlob(blob:Blob,name:string) {
  const url=URL.createObjectURL(blob)
  const a=document.createElement('a'); a.href=url;a.download=name
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}
