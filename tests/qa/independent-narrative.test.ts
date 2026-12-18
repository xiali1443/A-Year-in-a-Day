/** Independent fact oracle, v1.2.0. All fixtures synthetic, no personal history. */
import { describe, expect, it } from 'vitest'
import { analyseListens, analysePlaylist } from '../../src/data'
import type { ListeningEvent, PlaylistTrack } from '../../src/data'
import { openingStory, yearStory, peakStory, topCollectionStory, dayIntro, selectedHourStory, songStory, memoryStory, peakHoursLabel } from '../../src/frontend/narrative'
import { clampHour, normaliseHour, durationParts, findRecordMatches, graphemes } from '../../src/frontend/experience'

const tracks: PlaylistTrack[] = [
  {track_id:'a',title:'同名曲',artist:'甲',duration_seconds:60},
  {track_id:'b',title:'同名曲',artist:'乙',duration_seconds:60},
]
const ps = analysePlaylist(tracks,5)
const e=(id:string,track:string,time:string,seconds:number,artist:string) => ({
  event_id:id,track_id:track,title:'同名曲',artist,started_at:time,played_seconds:seconds
})
const events:ListeningEvent[]=[
  e('cross-start','a','2024-12-31T15:59:40Z',60,'甲'),
  e('jan','a','2025-01-20T18:15:00Z',120,'甲'),
  e('dec','a','2025-12-20T18:00:00Z',180,'甲'),
  e('cross-end','a','2025-12-31T15:59:50Z',25,'甲'),
  e('other','b','2025-07-20T03:00:00Z',200,'乙'),
  e('night','c','2025-12-20T18:05:00Z',60,'丙'),
  e('month','d','2025-02-28T15:59:30Z',60,'丁'),
  e('out','unknown','2023-01-01T00:00:00Z',120,'排除'),
  e('bad','a','2025-02-30T00:00:00Z',120,'甲'),
  e('dec','a','2025-12-20T18:00:00Z',180,'甲')
]
const report=analyseListens(events,2025,480)
const empty=analyseListens(events,2020,480)

describe('independent v1.2 factual narrative oracle',()=>{
  it('fixture hand-calculated exact annual/month/hour/id/cross-year observations',()=>{
    expect(report.totalSeconds).toBe(670)
    expect(report.totalEvents).toBe(7)
    expect(report.days).toBe(7)
    expect(report.trackCount).toBe(4)
    expect(report.artistCount).toBe(4)
    expect(report.months).toEqual([160,30,30,0,0,0,200,0,0,0,0,250])
    expect(report.hours[2]).toBe(360)
    expect(report.peakHours).toEqual([2])
    expect(report.tracks[0]).toMatchObject({track_id:'a',plays:4,seconds:350,firstDate:'2025-01-01',lastDate:'2025-12-31'})
    expect(report.tracks[1]).toMatchObject({track_id:'b',plays:1,seconds:200,firstDate:'2025-07-20',lastDate:'2025-07-20'})
    expect(report.hourTracks[2].map(t=>t.track_id)).toEqual(['a','c'])
    expect(report.invalidEvents).toBe(1)
    expect(report.excludedEvents).toBe(1)
    expect(report.duplicateEvents).toBe(1)
  })
  it('opening does not invent full user history or conceal a demo',()=>{
    const f=openingStory('demo',2025)
    expect(f.sub+f.description).toMatch(/模拟|虚构/)
    expect(openingStory('playlist',2025).description).toContain('没有播放的钟点')
    expect(openingStory('listening',2025).sub).toContain('2025')
  })
  it('year copy uses exact positive month count + unique maximum or explicit no record',()=>{
    const s=yearStory('listening',report,ps)
    expect(s).toContain('5 个月')
    expect(s).toContain('12 月')
    expect(s).toMatch(/时长最多|时长最长/)
    expect(yearStory('demo',report,ps)).toMatch(/模拟/)
    expect(yearStory('listening',empty,ps)).toContain('没有有效播放时长')
  })
  it('selected hour copy counts track IDs rather than duplicate events',()=>{
    expect(peakStory('listening',report)).toMatch(/02:00.*时长最多/)
    expect(selectedHourStory('listening',report,2)).toContain('2 首不同的歌')
    expect(selectedHourStory('listening',report,9)).toContain('没有播放记录')
  })
  it('repeat copy uses selected ID only, not title grouping, and distinguishes one vs multiple',()=>{
    expect(songStory('listening',report.tracks[0])).toContain('4 次有效播放')
    const s=songStory('listening',report.tracks[0])
    expect(s).toContain('1 月');expect(s).toContain('12 月')
    const b=songStory('listening',report.tracks[1])
    expect(b).toContain('1 次有效播放');expect(b).not.toContain('4 次')
    expect(songStory('demo',report.tracks[0])).toMatch(/模拟/)
  })
  it('record-derived closing responds to independent memory hour incl matching peak; short card stays <=40 graphemes',()=>{
    for(const h of [2,7,23]){
      const s=memoryStory('listening',report,h)
      expect(s.selection).toContain('02:00')
      expect(s.closing).toContain('02:00')
      expect(s.cardLine).toContain(h.toString().padStart(2,'0')+':00')
      expect(graphemes(s.cardLine).length).toBeLessThanOrEqual(40)
      if(h!==2)expect(s.closing).toMatch(new RegExp('却停在 '+h.toString().padStart(2,'0')+':00'))
      else expect(s.closing).not.toContain('却停在')
    }
  })
  it('zero observations never manufacture a peak or dates; selected config still works',()=>{
    expect(peakStory('listening',empty)).toContain('没有高峰时段')
    expect(songStory('listening')).not.toMatch(/\d+ 次/)
    const e=memoryStory('listening',empty,22)
    expect(e.closing).toContain('没有高峰钟点');expect(e.closing).toContain('22:00')
  })
  it('month/hour ties and full-day event tie are not collapsed into a unique favorite',()=>{
    const tied=analyseListens([e('a','a','2025-01-01T00:00:00+08:00',86400,'甲'),e('b','b','2025-02-01T00:00:00+08:00',86400,'乙')],2025,480)
    expect(tied.peakHours).toHaveLength(24)
    expect(peakStory('listening',tied)).toMatch(/并列最多.*24 个钟点/)
    expect(yearStory('listening',tied,ps)).toMatch(/一样长|并列/)
    expect(memoryStory('listening',tied,7).closing).toContain('24 个钟点并列最多')
    expect(peakHoursLabel(tied.peakHours)).toContain('24')
  })
  it('playlist not a listening history even with a nonempty listening report passed alongside',()=>{
    expect(ps.completeness).toBe('partial')
    expect(yearStory('playlist',report,ps)).toContain('2 首收藏')
    expect(yearStory('playlist',report,ps)).toContain('收藏不等于')
    expect(topCollectionStory(ps)).toMatch(/2 位歌手.*并列最多.*1 首/)
    expect(dayIntro('playlist')).not.toMatch(/过去.*播放.*最多/)
    expect(songStory('playlist',report.tracks[0])).not.toContain('4 次')
    expect(memoryStory('playlist',report,7).closing).toContain('收藏没有播放钟点')
    expect(memoryStory('playlist',report,7).closing).not.toContain('02:00')
  })
})

describe('independent v1.2 slider & search expectations',()=>{
  it('bounded sliders cannot wrap but explicit cyclic controls retain mathematical wrap',()=>{
    expect([23.9,23.49,24,100,-1,0.2,NaN].map(clampHour)).toEqual([23,23,23,23,0,0,0])
    expect(normaliseHour(24)).toBe(0)
    expect(normaliseHour(-1)).toBe(23)
  })
  it('value-unit tokens preserve exact millisecond/large duration formatting',()=>{
    expect(durationParts(864000000+3240)).toEqual(['240,000 小时','54 分','00 秒'])
    expect(durationParts(61.123)).toEqual(['1 分','1.123 秒'])
    expect(durationParts(0)).toEqual(['0 秒'])
  })
  it('search matches all source records, respects ID identity, query normalization and count cap',()=>{
    const list=Array.from({length:230},(_,i)=>({track_id:'id'+i,title:i===1||i===220?'同名':i===228?'Last Song 229':'foo',artist:i===220?'乙':'甲'}))
    expect(findRecordMatches(list,'同名').matches.map(m=>m.index)).toEqual([1,220])
    expect(findRecordMatches(list,'  LAST song 229 ').matches.map(m=>m.index)).toEqual([228])
    const f=findRecordMatches(list,'foo')
    expect(f.total).toBe(227);expect(f.matches.length).toBe(8)
    expect(findRecordMatches(list,'zz').total).toBe(0)
    expect(findRecordMatches(list,'   ').total).toBe(0)
  })
})
