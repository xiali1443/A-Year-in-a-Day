import type { ArtistStat, ListeningEvent, ListeningReport, PlaylistTrack, PlaylistReport, PlaylistCompleteness, TrackStat } from './types'
import { normalizeListen, normalizePlaylist, normalizeExpectedCount, playbackMs } from './parse'
import { assertReportClock, dateLabel, HOUR_MS, parseTimestamp, validOffset, validYear, yearBoundary } from './time'

interface TrackAccumulator extends Omit<TrackStat,'seconds'> {
  ms: number
}

const ascending = (a: string,b: string) => a < b ? -1 : a > b ? 1 : 0
function recordTrack(map: Map<string,TrackAccumulator>, e: ListeningEvent, ms: number, firstDate: string, lastDate: string) {
  let current = map.get(e.track_id)
  if (!current) {
    current = {track_id:e.track_id,title:e.title,artist:e.artist,plays:0,ms:0,firstDate,lastDate}
    map.set(e.track_id,current)
  }
  current.ms += ms
  current.plays++
  if (firstDate < current.firstDate) current.firstDate = firstDate
  if (lastDate > current.lastDate) current.lastDate = lastDate
}
function rankedTracks(map:Map<string,TrackAccumulator>):TrackStat[] {
  return [...map.values()].sort((a,b)=>b.ms-a.ms || b.plays-a.plays || ascending(a.track_id,b.track_id))
    .map(({ms,...stat})=>({...stat,seconds:ms/1000}))
}
function artistNames(item: {artist:string;artist_names?:string[]}): string[] {
  return item.artist_names?.length ? [...new Set(item.artist_names)] : [item.artist]
}

/**
 * Analyze observations against [local year start, local next year start) at a
 * user-selected fixed UTC offset. Each observation's played interval is clipped
 * to the report window and split exactly at local hour (hence day/month) edges.
 * Distinct event IDs are first-valid-wins; unique songs use track ID, not title.
 */
export function analyseListens(events: readonly ListeningEvent[], year = 2026, offsetMinutes = 480): ListeningReport {
  assertReportClock(year,offsetMinutes)
  const start = yearBoundary(year,offsetMinutes), end = yearBoundary(year+1,offsetMinutes)
  const shift = offsetMinutes*60_000
  const monthMs = Array<number>(12).fill(0), hourMs = Array<number>(24).fill(0)
  const days = new Set<string>(), eventIds = new Set<string>()
  const allTracks = new Map<string,TrackAccumulator>()
  const byHour = Array.from({length:24},()=>new Map<string,TrackAccumulator>())
  const artistMap = new Map<string,{ms:number;plays:number}>()
  let totalMs=0,totalEvents=0,excludedEvents=0,invalidEvents=0,duplicateEvents=0
  for (const raw of events) {
    const event = normalizeListen(raw).value
    if (!event) { invalidEvents++; continue }
    if (eventIds.has(event.event_id)) { duplicateEvents++; continue }
    eventIds.add(event.event_id)
    const began = parseTimestamp(event.started_at)!
    const duration = playbackMs(event.played_seconds)!
    const a = Math.max(start,began), b = Math.min(end,began+duration)
    if (b <= a) { excludedEvents++; continue }
    const localA = a + shift, localB = b + shift, overlap = b-a
    totalMs += overlap
    totalEvents++
    const canonical = allTracks.get(event.track_id)
    // A track's first observed title/credit is the stable display metadata for this ID.
    // Subsequent observations cannot split one track ID into multiple title aliases.
    const trackMeta = canonical ? {...event,title:canonical.title,artist:canonical.artist} : event
    recordTrack(allTracks,trackMeta,overlap,dateLabel(localA),dateLabel(localB-1))
    // Explicit co-credit arrays count each artist, without parsing punctuation or claiming
    // that total per-artist credited seconds are necessarily additive.
    for (const artist of artistNames(event)) {
      const stat=artistMap.get(artist)??{ms:0,plays:0}
      stat.ms += overlap; stat.plays++
      artistMap.set(artist,stat)
    }
    const eventHours = new Map<number,{ms:number;firstDate:string;lastDate:string}>()
    for (let cursor=localA;cursor<localB;) {
      const boundary=(Math.floor(cursor/HOUR_MS)+1)*HOUR_MS
      const next=Math.min(localB,boundary)
      const segmentMs=next-cursor
      const date=new Date(cursor), label=dateLabel(cursor)
      const hour=date.getUTCHours()
      monthMs[date.getUTCMonth()]+=segmentMs
      hourMs[hour]+=segmentMs
      days.add(label)
      const portion=eventHours.get(hour)
      if (portion) {portion.ms += segmentMs; portion.lastDate=label}
      else eventHours.set(hour,{ms:segmentMs,firstDate:label,lastDate:label})
      cursor=next
    }
    // Multiple day-spanning segments at the same clock hour still represent one event.
    for (const [hour,portion] of eventHours) recordTrack(byHour[hour],trackMeta,portion.ms,portion.firstDate,portion.lastDate)
  }
  const artists: ArtistStat[] = [...artistMap.entries()]
    .sort(([a,x],[b,y])=>y.ms-x.ms || y.plays-x.plays || ascending(a,b))
    .map(([artist,s])=>({artist,seconds:s.ms/1000,plays:s.plays}))
  const peak = Math.max(...hourMs)
  return {
    year,offsetMinutes,totalSeconds:totalMs/1000,totalEvents,days:days.size,
    trackCount:allTracks.size,artistCount:artistMap.size,
    months:monthMs.map(ms=>ms/1000),hours:hourMs.map(ms=>ms/1000),
    peakHours:peak>0?hourMs.flatMap((ms,i)=>ms===peak?[i]:[]):[],
    tracks:rankedTracks(allTracks),artists,hourTracks:byHour.map(rankedTracks),
    excludedEvents,invalidEvents,duplicateEvents,
  }
}

export function availableYears(events: readonly ListeningEvent[], offsetMinutes=480): number[] {
  if (!validOffset(offsetMinutes)) throw new RangeError('无效 UTC 偏移量')
  const shift=offsetMinutes*60_000, years=new Set<number>(), seen=new Set<string>()
  for (const raw of events) {
    const event=normalizeListen(raw).value
    if (!event || seen.has(event.event_id)) continue
    seen.add(event.event_id)
    const start=parseTimestamp(event.started_at)!+shift
    const end=start+playbackMs(event.played_seconds)!-1
    const y1=new Date(start).getUTCFullYear(),y2=new Date(end).getUTCFullYear()
    for (let y=y1;y<=y2;y++) if (validYear(y)) years.add(y)
  }
  return [...years].sort((a,b)=>b-a)
}

function count<K>(map:Map<K,number>,value:K) { map.set(value,(map.get(value)??0)+1) }

export function analysePlaylist(
  tracks: readonly PlaylistTrack[], expectedCount?: number|null, expectedTrackIds?: readonly string[]|null, metadataConflict=false,
): PlaylistReport {
  const items:PlaylistTrack[]=[], seen=new Set<string>()
  const artistsMap=new Map<string,number>(), genresMap=new Map<string,number>(), yearsMap=new Map<number,number>()
  const albums = new Set<string>()
  let knownDurationCount=0,catalogMs=0
  for (const raw of tracks) {
    const item=normalizePlaylist(raw).value
    if (!item || seen.has(item.track_id)) continue
    seen.add(item.track_id); items.push(item)
    for (const artist of artistNames(item)) count(artistsMap,artist)
    if (item.album_id) albums.add('id:'+item.album_id)
    else if (item.album) albums.add('credit:'+JSON.stringify([item.artist,item.album]))
    if (item.duration_seconds !== undefined) {
      knownDurationCount++; catalogMs += Math.round(item.duration_seconds*1000)
    }
    if (item.genre !== undefined) count(genresMap,item.genre)
    if (item.release_year !== undefined) count(yearsMap,item.release_year)
  }
  let declared=normalizeExpectedCount(expectedCount),missingCount:number|null=null,unexpectedCount:number|null=null
  let completeness:PlaylistCompleteness='unknown',verification:PlaylistReport['verification']='unknown'
  if (metadataConflict) {
    declared=null
  } else if (expectedTrackIds !== undefined && expectedTrackIds !== null) {
    const valid=expectedTrackIds.length<=100_000 && expectedTrackIds.every(x=>typeof x==='string' && !!x && x.trim()===x)
    const wanted=new Set(expectedTrackIds)
    if (valid && wanted.size===expectedTrackIds.length && (declared===null || declared===wanted.size)) {
      declared=wanted.size
      verification='ids'
      missingCount=0; unexpectedCount=0
      for (const id of wanted) if (!seen.has(id)) missingCount++
      for (const id of seen) if (!wanted.has(id)) unexpectedCount++
      completeness=missingCount>0?'partial':unexpectedCount>0?'over':'complete'
    } else {
      // Do not turn internally contradictory declarations into an automatic 'complete'.
      declared=null
    }
  } else if (declared!==null) {
    verification='count'
    missingCount=Math.max(0,declared-items.length)
    unexpectedCount=Math.max(0,items.length-declared)
    completeness=items.length===declared?'complete':items.length<declared?'partial':'over'
  }
  return {
    tracks:items,trackCount:items.length,artistCount:artistsMap.size,albumCount:albums.size,
    knownDurationCount,catalogSeconds:knownDurationCount>0?catalogMs/1000:null,
    artists:[...artistsMap].sort(([a,x],[b,y])=>y-x || ascending(a,b)).map(([artist,count])=>({artist,count})),
    genres:[...genresMap].sort(([a,x],[b,y])=>y-x || ascending(a,b)).map(([genre,count])=>({genre,count})),
    releaseYears:[...yearsMap].sort(([a],[b])=>a-b).map(([year,count])=>({year,count})),
    completeness,expectedCount:declared,missingCount,unexpectedCount,verification,
  }
}
