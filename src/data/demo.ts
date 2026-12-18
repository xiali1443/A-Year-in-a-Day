import type { ListeningEvent } from './types'
import { assertReportClock, offsetLabel } from './time'

/**
 * Seeded fictional listening diary. Every event is a concrete timestamp/duration:
 * statistics are never injected. Original invented artist/track names and IDs.
 */
const ARTISTS = [
  '檐下邮差','晚潮拾音组','青篱车站','岛尾气象台','旧信盒','窗纸星图',
  '浅滩录音室','薄暮织布机','纸月电台','南风候车室','慢船放映厅','玻璃河岸',
  '沿海钟摆','潮汐标本馆','远窗灯塔','雨后唱片机','银杏收信人','暮色测量员',
  '无名渡口乐队','晨雾留声室','回声旅栈','木梯观察站','白砂航线','四季录音簿',
]
const THEMES = [
  '晨间','浮云','浅蓝','旧日','江面','微雨','树影','窗格','落日','空巷','灯火','夜航',
  '归途','慢船','月色','微光','南风','薄雾','远山','晚潮','星轨','水岸','渡口','纸月',
]
const TITLES = ['的未寄信','练习曲','短片','收藏夹','小夜航','备忘录']
const TRACKS = Array.from({length:144},(_,i)=>({
  track_id:'fictional-track-'+String(i+1).padStart(3,'0'),
  title:THEMES[i%THEMES.length]+TITLES[Math.floor(i/THEMES.length)],
  artist:ARTISTS[(i*7+Math.floor(i/24)*5)%ARTISTS.length],
  length: 154+(i*29%145),
}))

function seeded(year:number) {
  let seed=(year*0x45d9f3b+0x9e3779b9)>>>0
  return ()=>{
    seed=(seed+0x6D2B79F5)>>>0
    let t=Math.imul(seed^(seed>>>15),1|seed)
    t^=t+Math.imul(t^(t>>>7),61|t)
    return ((t^(t>>>14))>>>0)/4294967296
  }
}
function weighted(random:()=>number,weights:readonly number[]) {
  let at=random()*weights.reduce((sum,n)=>sum+n,0)
  for (let i=0;i<weights.length;i++) {
    at-=weights[i]
    if (at<0) return i
  }
  return weights.length-1
}
function daysInMonth(year:number,month:number) {
  const date=new Date(0);date.setUTCFullYear(year,month+1,0)
  return date.getUTCDate()
}
function localDayOfWeek(year:number,month:number,day:number) {
  const date=new Date(0);date.setUTCFullYear(year,month,day)
  return date.getUTCDay()
}
const MONTH_WEIGHTS=[0.96,0.84,1.02,1.1,0.9,0.88,1.18,1.08,0.92,1.14,1.10,1.23]
const WEEKDAY_HOUR_WEIGHTS=[2.9,1.5,.7,.4,.3,.3,.8,3.5,4.0,2.0,1.4,2.1,4.2,2.4,1.3,1.3,2.2,3.1,4.0,4.2,5.2,6.1,9.4,7.5]
const WEEKEND_HOUR_WEIGHTS=[3.5,2.4,1.4,.6,.4,.3,.4,1.2,2.1,3.4,4.0,4.4,4.5,4.0,3.1,3.5,3.3,4.4,4.8,5.7,6.1,7.0,7.8,6.2]
const pad=(n:number)=>String(n).padStart(2,'0')

export function makeDemoData(year=2026,offsetMinutes=480): ListeningEvent[] {
  assertReportClock(year,offsetMinutes)
  const rng=seeded(year),zone=offsetLabel(offsetMinutes),events:ListeningEvent[]=[]
  for (let i=0;i<3_200;i++) {
    const month=weighted(rng,MONTH_WEIGHTS)
    const day=1+Math.floor(rng()*daysInMonth(year,month))
    const dow=localDayOfWeek(year,month,day)
    const hour=weighted(rng,dow===0||dow===6?WEEKEND_HOUR_WEIGHTS:WEEKDAY_HOUR_WEIGHTS)
    const minute=Math.floor(rng()*60),second=Math.floor(rng()*60)
    // Expose all songs at least once, then make repeats and time-dependent preferences
    // reproducible instead of producing charts from fabricated summary numbers.
    let index:number
    if (i<TRACKS.length) index=i
    else if (rng()<.42) index=Math.floor(rng()**1.65*TRACKS.length)
    else {
      const band=hour<6?3:hour<12?0:hour<18?1:2
      index=band*36+Math.floor(rng()*36)
    }
    const track=TRACKS[index]
    const listened=rng()<.13 ? 4+Math.floor(rng()*42) : Math.round(track.length*(.66+rng()*.34))
    events.push({
      event_id:'fictional-'+year+'-'+String(i+1).padStart(4,'0'),
      track_id:track.track_id,title:track.title,artist:track.artist,
      started_at:String(year).padStart(4,'0')+'-'+pad(month+1)+'-'+pad(day)+'T'+pad(hour)+':'+pad(minute)+':'+pad(second)+zone,
      played_seconds:listened,
    })
  }
  return events
}
