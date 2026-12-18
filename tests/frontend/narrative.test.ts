import { describe,expect,it } from 'vitest'
import { analyseListens,analysePlaylist,makeDemoData,type ListeningEvent } from '../../src/data'
import { clampHour,durationParts,findRecordMatches,formatDuration,graphemes,normaliseHour } from '../../src/frontend/experience'
import { dayIntro,memoryStory,openingStory,peakHoursLabel,peakStory,selectedHourStory,songStory,topCollectionStory,yearStory } from '../../src/frontend/narrative'

const event=(event_id:string,track_id:string,started_at:string,played_seconds:number,title='同名歌',artist='合成测试歌手'):ListeningEvent=>({event_id,track_id,title,artist,started_at,played_seconds})
const records=[
  event('a1','song-A','2025-12-31T23:59:30+08:00',90),
  event('a2','song-A','2026-12-31T02:00:00+08:00',180),
  event('a3','song-A','2026-12-31T02:30:00+08:00',60),
  event('b1','song-B','2026-01-01T02:00:00+08:00',60,'同名歌','另一个测试歌手'),
  event('a3','song-A','2026-12-31T02:30:00+08:00',60),
  event('outside','song-A','2024-12-31T00:00:00+08:00',60),
  event('invalid','song-A','invalid',500),
]
const report=analyseListens(records,2026,480)
const empty=analyseListens([],2026,480)
const collection=analysePlaylist([
  {track_id:'p1',title:'收藏一',artist:'甲'},
  {track_id:'p2',title:'收藏二',artist:'乙'},
  {track_id:'p3',title:'收藏三',artist:'乙'},
],5)
describe('local narrative derived from verified report fields',()=>{
  it('names only the months that contain real valid playback, and picks month by duration',()=>{
    expect(report.months.filter(x=>x>0)).toEqual([120,240])
    expect(report.totalEvents).toBe(4)
    expect(report.duplicateEvents).toBe(1)
    expect(yearStory('listening',report,collection)).toContain('2 个月有音乐经过')
    expect(yearStory('listening',report,collection)).toContain('12 月')
    expect(yearStory('listening',report,collection)).not.toContain('冬天')
  })
  it('uses the true peak hour and current hourly distinct-track count',()=>{
    expect(report.peakHours).toEqual([2])
    expect(report.hourTracks[2].length).toBe(2)
    expect(peakStory('listening',report)).toContain('02:00')
    expect(selectedHourStory('listening',report,2)).toContain('2 首不同的歌')
    expect(selectedHourStory('listening',report,11)).toContain('没有播放记录')
  })
  it('song copy deduplicates events, distinguishes IDs with same title and uses clipped dates',()=>{
    const a=report.tracks.find(t=>t.track_id==='song-A')!,b=report.tracks.find(t=>t.track_id==='song-B')!
    expect(a.plays).toBe(3)
    expect(a.firstDate).toBe('2026-01-01')
    expect(a.lastDate).toBe('2026-12-31')
    expect(songStory('listening',a)).toContain('3 次有效播放')
    expect(songStory('listening',a)).toContain('从 1 月到 12 月')
    expect(songStory('listening',b)).toContain('1 次有效播放')
    expect(songStory('listening',b)).not.toContain('3 次')
  })
  it('states ties rather than choosing a false single peak or month',()=>{
    const equal=analyseListens([event('a','x','2026-01-01T00:00:00+08:00',60),event('b','x','2026-12-01T23:00:00+08:00',60)],2026,480)
    expect(equal.peakHours).toEqual([0,23])
    expect(peakStory('listening',equal)).toContain('并列最多的时段：00:00、23:00')
    expect(yearStory('listening',equal,collection)).toContain('播放时长一样长')
    expect(peakHoursLabel(Array.from({length:24},(_,i)=>i))).toBe('00:00 等 24 个钟点')
    expect(memoryStory('listening',equal,23).closing).toContain('是其中一格')
    expect(memoryStory('listening',equal,12).closing).toContain('并列最多')
    expect(memoryStory('listening',equal,12).closing).toContain('12:00')
  })
  it('does not extrapolate zero-data or a single-day, one-observation event',()=>{
    expect(yearStory('listening',empty,collection)).toContain('没有有效播放时长')
    expect(peakStory('listening',empty)).toContain('没有高峰时段')
    expect(memoryStory('listening',empty,7).closing).toContain('07:00')
    expect(songStory('listening')).toContain('没有歌名')
    const single=analyseListens([event('a','x','2026-01-01T23:59:50+08:00',20)],2026,480)
    expect(single.days).toBe(2)
    expect(single.tracks[0].plays).toBe(1)
    expect(songStory('listening',single.tracks[0])).toContain('1 次有效播放')
    expect(songStory('listening',single.tracks[0])).not.toContain('同一天')
  })
  it('selected memory is independent of recorded peak and the card short note is bounded',()=>{
    const same=memoryStory('listening',report,2),different=memoryStory('listening',report,7)
    expect(same.closing).toContain('02:00')
    expect(same.closing).not.toContain('却停在')
    expect(different.closing).toContain('02:00')
    expect(different.closing).toContain('07:00')
    expect(different.cardLine).toContain('02:00')
    expect(different.cardLine).toContain('07:00')
    for(const state of [same,different,memoryStory('demo',report,7),memoryStory('playlist',report,7),memoryStory('listening',empty,7)])expect(graphemes(state.cardLine).length).toBeLessThanOrEqual(40)
  })
  it('collection copy remains honest when supplied listening data or a partial collection',()=>{
    expect(collection.completeness).toBe('partial')
    expect(yearStory('playlist',report,collection)).toContain('3 首收藏')
    expect(yearStory('playlist',report,collection)).not.toContain('12 月')
    expect(songStory('playlist',report.tracks[0])).not.toContain('3 次')
    expect(peakStory('playlist',report)).not.toContain('02:00')
    expect(selectedHourStory('playlist',report,2)).not.toContain('2 首不同')
    expect(memoryStory('playlist',report,7).closing).toContain('07:00')
    expect(memoryStory('playlist',report,7).closing).not.toContain('02:00')
    expect(topCollectionStory(collection)).toContain('2 首歌')
    expect(dayIntro('playlist')).toContain('不是')
    const tie=analysePlaylist([{track_id:'p1',title:'一',artist:'甲'},{track_id:'p2',title:'二',artist:'乙'}])
    expect(topCollectionStory(tie)).toContain('2 位歌手')
  })
  it('explicitly labels a demo across annual, peak, repeat and postcard claims',()=>{
    const demo=analyseListens(makeDemoData(2026),2026,480)
    expect(openingStory('demo',2026).description).toContain('虚构')
    expect(yearStory('demo',demo,collection)).toContain('模拟')
    expect(peakStory('demo',demo)).toContain('模拟')
    expect(songStory('demo',demo.tracks[0])).toContain('模拟')
    expect(memoryStory('demo',demo,3).closing).toContain('模拟')
  })
})
describe('bounded slider, local song jumps and readable duration groups',()=>{
  it('keeps absolute range endpoints distinct from cyclic buttons',()=>{
    for(const value of [23,23.5,23.99,24,999])expect(clampHour(value)).toBe(23)
    expect(clampHour(-1)).toBe(0)
    expect(clampHour(0)).toBe(0)
    expect(normaliseHour(24)).toBe(0)
    expect(normaliseHour(-1)).toBe(23)
  })
  it('searches both titles and artists without changing order or conflating IDs',()=>{
    const r=findRecordMatches(report.tracks,' 同名歌 ')
    expect(r.total).toBe(2)
    expect(r.matches.map(x=>x.song.track_id)).toEqual(report.tracks.map(t=>t.track_id))
    expect(findRecordMatches(report.tracks,'另一个').matches[0].song.track_id).toBe('song-B')
    expect(findRecordMatches(report.tracks,'不存在').total).toBe(0)
    expect(findRecordMatches(report.tracks,'').total).toBe(0)
    const many=Array.from({length:22},(_,i)=>({track_id:String(i),title:'Moon',artist:'Echo'}))
    const matches=findRecordMatches(many,'moon')
    expect(matches.total).toBe(22)
    expect(matches.matches.length).toBe(8)
    expect(matches.matches[7].index).toBe(7)
  })
  it('groups time unit and its value without changing ordinary text formatting',()=>{
    expect(durationParts(3665)).toEqual(['1 小时','01 分','05 秒'])
    expect(durationParts(80)).toEqual(['1 分','20 秒'])
    expect(durationParts(.5)).toEqual(['0.5 秒'])
    expect(durationParts(3665).join(' ')).toBe(formatDuration(3665))
  })
})
