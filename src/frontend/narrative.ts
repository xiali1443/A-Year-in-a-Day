/**
 * Small deterministic local copy library. Each numerical or temporal statement
 * is derived from the same reports as the charts. Collection mode never uses
 * listening totals/dates; demo copy names its fictional source. Metaphors describe
 * the illustrated window or the report, not the listener's whereabouts or mood.
 */
import type { ListeningReport, PlaylistReport, TrackStat } from '../data'
import { hourLabel, periodLabel, limitGraphemes } from './experience'

export type NarrativeMode='demo'|'listening'|'playlist'
const source=(mode:NarrativeMode)=>mode==='demo'?'模拟日记里':'这份播放记录里'
const shortHour=(hour:number)=>hourLabel(hour)
const clockLight:Record<string,string>={
  深夜:'窗外只剩夜色与灯火',
  清晨:'晨光落在窗边',
  日间:'窗外的河面有了亮光',
  黄昏:'窗前的光开始泛暖',
  夜晚:'窗外的灯逐一点亮',
}

export function peakHoursLabel(hours:readonly number[]):string {
  if(hours.length<=4)return hours.map(shortHour).join('、')
  return `${shortHour(hours[0])} 等 ${hours.length} 个钟点`
}

export function openingStory(mode:NarrativeMode,reportYear:number):{sub:string;description:string} {
  if(mode==='playlist') return {
    sub:'把一份收藏，放在同一扇窗前。',
    description:'这里没有播放的钟点。让钟慢慢走，把你想留下的声音亲手安放。'
  }
  if(mode==='demo') return {
    sub:'把模拟日记的一年，折进窗外的一天。',
    description:'先用一份虚构的音乐日记走过四时光影。你随时可以换成自己的记录。'
  }
  return {
    sub:`把 ${reportYear} 年记录里的声音，放回同一扇窗前。`,
    description:'窗外是一天，纸上是一年的声音。让日期从这扇窗经过，最后留住一个钟点。'
  }
}

export function yearStory(mode:NarrativeMode,listens:ListeningReport,playlist:PlaylistReport):string {
  if(mode==='playlist'){
    return playlist.trackCount
      ? `这份资料中的 ${playlist.trackCount} 首收藏，像书页间的书签。收藏不等于听过的时间。`
      : '这份资料没有可用的收藏曲目。窗外的一天，依然可以慢慢展开。'
  }
  const present=listens.months.filter(seconds=>seconds>0).length
  if(!present) return `${source(mode)}，所选年份没有有效播放时长。窗台上的光还空着。`
  const max=Math.max(...listens.months), months=listens.months.flatMap((seconds,i)=>seconds===max?[i+1]:[])
  if(present===1)return `${source(mode)}，音乐的时间都落在 ${months[0]} 月。十二道光，只亮起了这一道。`
  if(months.length===present)return `${source(mode)}，${present} 个月有音乐经过。这些月份的播放时长一样长，像窗台上等高的光。`
  if(months.length>1)return `${source(mode)}，${present} 个月有音乐经过，其中 ${months.length} 个月的播放时长并列最多，光一样长。`
  return `${source(mode)}，${present} 个月有音乐经过。播放时长最长的一页在 ${months[0]} 月。`
}

export function peakStory(mode:NarrativeMode,report:ListeningReport):string {
  if(mode==='playlist')return '收藏没有播放时段。把钟点留给下一次亲手选择。'
  const peaks=report.peakHours
  if(!peaks.length)return `${source(mode)}，没有有效播放时长，也没有高峰时段。时间仍会向前走。`
  if(peaks.length>1)return `${source(mode)}，并列最多的时段：${peakHoursLabel(peaks)}。窗先停在 ${shortHour(peaks[0])}。`
  const hour=peaks[0]
  return `${clockLight[periodLabel(hour)]}。${source(mode)}，${shortHour(hour)} 这一格的累计播放时长最多。`
}

export function topCollectionStory(report:PlaylistReport):string {
  const first=report.artists[0]
  if(!first)return '这份歌单没有可用的歌手资料。每个空白都原样保留。'
  const ties=report.artists.filter(a=>a.count===first.count).length
  if(first.count===1&&ties===1)return '这份收藏里，这个名字只署在一首歌上。它也有自己的位置。'
  return ties>1
    ? `这份收藏里，${ties} 位歌手的收藏曲目数并列最多，各有 ${first.count} 首。先翻开其中一页。`
    : `这份收藏里，有 ${first.count} 首歌署着这个名字。翻过一张唱片内页，又见到同一个名字。`
}

export function dayIntro(mode:NarrativeMode):string {
  if(mode==='playlist')return '钟点由你选择。把喜欢的歌安放在这里，而不是把收藏写成播放历史。'
  return '把一整年叠成一天。拨动钟面时，记录跟着走；松开手，窗外才换一道光。'
}

export function selectedHourStory(mode:NarrativeMode,report:ListeningReport,hour:number):string {
  if(mode==='playlist')return '此处的钟点来自主动安放，不是播放历史。'
  const seconds=report.hours[hour]??0
  if(!seconds)return `${source(mode)}，此时段没有播放记录。窗外的时间依然可以继续探索。`
  const tracks=report.hourTracks[hour]?.length??0
  return `${clockLight[periodLabel(hour)]}。${source(mode)}，有 ${tracks} 首不同的歌曾落在这一格钟点。`
}

function monthOf(date:string):number|null {
  const m=/^\d{4}-(\d{2})-\d{2}$/.exec(date)
  const month=m?Number(m[1]):0
  return month>=1&&month<=12?month:null
}
export function songStory(mode:NarrativeMode,track?:TrackStat):string {
  if(mode==='playlist')return '收藏里的歌名一页页排列。至于何时听过、听过几次，答案仍留在空白处。'
  if(!track)return '这一页暂时没有歌名。下一页，仍可留住窗外的光。'
  const count=`${source(mode)}，这首歌有 ${track.plays} 次有效播放。`
  if(track.plays===1)return count+'一页，只记这一次。'
  const first=monthOf(track.firstDate),last=monthOf(track.lastDate)
  if(track.firstDate===track.lastDate)return count+'本年可计入的日期只有一天，歌名又落回同一页。'
  if(first!==null&&last!==null){
    if(first===last)return `本年可计入的最早与最晚日期，都在 ${first} 月。${count}`
    return `本年可计入的日期，从 ${first} 月到 ${last} 月，隔了几页日历。${count}`
  }
  return count+'日期原样写在唱片内页。'
}

/**
 * Memory time is a selected design value, never evidence of playback or of the
 * listener's personality. Use “明信片停在” rather than presupposing a deliberate
 * choice, since the user can directly open the final chapter at its default time.
 */
export function memoryStory(mode:NarrativeMode,report:ListeningReport,hour:number):{selection:string;closing:string;cardLine:string}{
  const selected=shortHour(hour),peaks=report.peakHours
  if(mode==='playlist'){
    return {
      selection:'收藏没有实际播放钟点。你可以为这张明信片选择一个来自窗景的时刻。',
      closing:`收藏没有播放钟点。明信片停在 ${selected}，让窗外这道光留在纸上。`,
      cardLine:limitGraphemes(`收藏没有播放钟点；窗停在 ${selected}。`)
    }
  }
  if(!peaks.length){
    return {
      selection:`${source(mode)}，所选年份没有有效播放时长。此刻仍可由你自己挑选。`,
      closing:`${source(mode)}，没有高峰钟点。纸上的窗停在 ${selected}，没有填上的，也原样留着。`,
      cardLine:limitGraphemes(`${mode==='demo'?'模拟日记没有':'没有'}高峰钟点。纸上留着 ${selected} 的光。`)
    }
  }
  if(peaks.length===1){
    const peak=shortHour(peaks[0]),prefix=mode==='demo'?'模拟高峰':'记录里的高峰'
    return {
      selection:`${source(mode)}，播放时长最多的钟点是 ${peak}。这张纸要停在哪里，并没有标准答案。`,
      closing:hour===peaks[0]
        ? `${source(mode)}，音乐在 ${peak} 停得最久。这张明信片也停在这里。让最厚的一页，折出一道痕。`
        : `${source(mode)}，播放时长最长的钟点是 ${peak}。这张明信片，却停在 ${selected}。数据记住声音，选择留住光。`,
      cardLine:limitGraphemes(hour===peaks[0]?`${peak}，${prefix}，也是纸上停住的光。`:`${prefix}在 ${peak}，纸上的光停在 ${selected}。`)
    }
  }
  const label=peakHoursLabel(peaks),inside=peaks.includes(hour),prefix=mode==='demo'?'模拟时段':'记录时段'
  return{
    selection:`${source(mode)}，并列最多的时段为 ${label}。窗景可以停在其中，也可以停在别处。`,
    closing:inside
      ? `${source(mode)}，有 ${peaks.length} 个钟点并列最多。${selected} 是其中一格，也是纸上停住的光。`
      : `${source(mode)}，有 ${peaks.length} 个钟点并列最多。明信片却停在 ${selected}。这一格，不由统计决定。`,
    cardLine:limitGraphemes(inside?`${selected}，是并列高峰之一，也是纸上的窗光。`:`${prefix}并列最多；窗停在 ${selected}。`)
  }
}
