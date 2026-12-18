import { describe, it, expect } from 'vitest'
import { analyseListens, parseListeningFile, parsePlaylistFile, analysePlaylist, parsePlaylistLink, makeDemoData, LISTEN_CSV_TEMPLATE, LISTEN_JSON_TEMPLATE, PLAYLIST_CSV_TEMPLATE, PLAYLIST_JSON_TEMPLATE } from '../../src/data/index.ts'
import boundaryJson from './fixtures/listens-boundary.json?raw'
import boundaryCsv from './fixtures/listens-boundary.csv?raw'
import zero from './fixtures/listens-zero.json?raw'
import malformed from './fixtures/listens-malformed.json?raw'
import playlistJson from './fixtures/playlist-partial.json?raw'
import playlistCsv from './fixtures/playlist-partial.csv?raw'
import oracle from './fixtures/expected.json'

describe('independent QA: observations vs catalogue semantics',()=>{
  for (const [format,source] of [['json',boundaryJson],['csv',boundaryCsv]]) {
    it(format + ' year/day/month/hour boundaries, equality tie, dedup and same-title distinct tracks',()=>{
      const parsed=parseListeningFile(source,format)
      expect(parsed.records).toHaveLength(5)
      expect(parsed.invalidCount).toBe(oracle.invalidCount)
      expect(parsed.duplicateCount).toBe(oracle.duplicateCount)
      expect(parsed.records[0].title).toBe('同名, "晨雾"')
      expect(parsed.issues.filter(x=>x.severity==='error')).toHaveLength(3)
      const report=analyseListens(parsed.records,oracle.year,oracle.offsetMinutes)
      const keys=['totalSeconds','totalEvents','days','trackCount','artistCount','months','hours','peakHours','excludedEvents']
      for (const k of keys) expect(report[k],k).toEqual(oracle[k])
      expect(report.tracks.map(x=>x.track_id).sort()).toEqual(['track-A','track-B','track-C'])
      expect(report.tracks.find(x=>x.track_id==='track-A')).toMatchObject({plays:2,seconds:150,firstDate:'2025-01-01',lastDate:'2025-02-01'})
      expect(report.hourTracks[0].find(x=>x.track_id==='track-A')).toMatchObject({plays:2,seconds:120})
      expect(report.hours.reduce((a,b)=>a+b,0)).toBe(report.totalSeconds)
      expect(report.months.reduce((a,b)=>a+b,0)).toBe(report.totalSeconds)
    })
  }
  it('empty in-year report has no fabricated maximum or song/artist',()=>{
    const report=analyseListens(parseListeningFile(zero).records,2025,480)
    expect(report).toMatchObject({totalSeconds:0,totalEvents:0,days:0,trackCount:0,artistCount:0,peakHours:[],tracks:[],artists:[],excludedEvents:1})
    expect(report.hours).toEqual(Array(24).fill(0))
  })
  it('malformed input is a safe file-level error, no data silently accepted',()=>{
    const parsed=parseListeningFile(malformed,'json')
    expect(parsed.records).toHaveLength(0)
    expect(parsed.issues.some(x=>x.row===0&&x.severity==='error')).toBe(true)
  })
  it('same UTC timestamp falls in different local day/year with user offset',()=>{
    const ev={event_id:'offset',track_id:'offset',title:'偏移量',artist:'测试',started_at:'2024-12-31T23:30:00Z',played_seconds:1800}
    const plus=analyseListens([ev],2025,60),utc=analyseListens([ev],2025,0)
    expect(plus.totalSeconds).toBe(1800)
    expect(plus.hours[0]).toBe(1800)
    expect(utc.totalSeconds).toBe(0)
  })
  for (const [format,source] of [['json',playlistJson],['csv',playlistCsv]]) {
    it(format+' playlist preserves metadata-only semantics and partial count',()=>{
      const parsed=parsePlaylistFile(source,format)
      expect(parsed.records).toHaveLength(3)
      expect(parsed.invalidCount).toBe(1)
      expect(parsed.duplicateCount).toBe(1)
      const report=analysePlaylist(parsed.records,parsed.expectedCount??5,parsed.expectedTrackIds)
      for (const [k,v] of Object.entries(oracle.playlist)) expect(report[k],k).toEqual(v)
      expect(report.tracks[0].title).toBe('同名, "晨雾"')
      for(const k of ['totalSeconds','peakHours','hours','months','days','totalEvents'])expect(k in report).toBe(false)
    })
  }
  it('unknown, over and matching exact supplied IDs remain distinct verification states',()=>{
    const tracks=parsePlaylistFile(playlistJson).records
    expect(analysePlaylist(tracks)).toMatchObject({completeness:'unknown',verification:'unknown',expectedCount:null})
    expect(analysePlaylist(tracks,2)).toMatchObject({completeness:'over',unexpectedCount:1,verification:'count'})
    expect(analysePlaylist(tracks,3)).toMatchObject({completeness:'complete',verification:'count'})
    expect(analysePlaylist(tracks,3,['A','B','X'])).toMatchObject({completeness:'partial',missingCount:1,unexpectedCount:1,verification:'ids'})
    expect(analysePlaylist(tracks,3,['A','B','C'])).toMatchObject({completeness:'complete',verification:'ids'})
  })
  it('contradictory file declarations cannot be made complete by overriding count',()=>{
    const obj=JSON.parse(playlistJson)
    obj.expectedCount=5
    obj.expected_track_ids=['A','B','C']
    const parsed=parsePlaylistFile(JSON.stringify(obj),'json')
    expect(parsed.metadataConflict).toBe(true)
    expect(analysePlaylist(parsed.records,3,parsed.expectedTrackIds,parsed.metadataConflict)).toMatchObject({completeness:'unknown',verification:'unknown'})
  })
  it('official-only URL canonicalization and nonnumeric/malicious URLs rejected',()=>{
    const official=parsePlaylistLink('https://music.163.com/playlist?id=123456789&utm_source=qa')
    expect(official?.id).toBe('123456789')
    expect(official?.url).toContain('id=123456789')
    expect(official?.url).not.toContain('utm')
    expect(parsePlaylistLink('https://music.163.com/#/playlist?id=123456789&uct2=qa')?.id).toBe('123456789')
    for(const u of ['https://music.163.com.evil.example/playlist?id=123','https://evil.example/music.163.com/playlist?id=123','javascript:alert(1)','https://music.163.com/playlist?id=abc','https://music.163.com/#/song?id=123']){
      expect(parsePlaylistLink(u),u).toBeNull()
    }
  })
  it('demo generator is deterministic, sufficiently varied and computes honest aggregates',()=>{
    const a=makeDemoData(2026),b=makeDemoData(2026)
    expect(a.length).toBeGreaterThanOrEqual(2500)
    expect(a).toEqual(b)
    expect(new Set(a.map(x=>x.track_id)).size).toBeGreaterThanOrEqual(100)
    const r=analyseListens(a,2026,480)
    expect(r.trackCount).toBeGreaterThanOrEqual(100)
    expect(r.months.every(s=>s>0)).toBe(true)
    expect(r.hours.reduce((s,x)=>s+x,0)).toBeCloseTo(r.totalSeconds,4)
    expect(r.months.reduce((s,x)=>s+x,0)).toBeCloseTo(r.totalSeconds,4)
  })
  it('all four downloadable templates parse correctly',()=>{
    expect(parseListeningFile(LISTEN_CSV_TEMPLATE,'csv').records).toHaveLength(2)
    expect(parseListeningFile(LISTEN_JSON_TEMPLATE,'json').records).toHaveLength(2)
    expect(parsePlaylistFile(PLAYLIST_CSV_TEMPLATE,'csv').records).toHaveLength(2)
    expect(parsePlaylistFile(PLAYLIST_JSON_TEMPLATE,'json').records).toHaveLength(2)
    expect(parsePlaylistFile(PLAYLIST_JSON_TEMPLATE,'json').expectedCount).toBe(2)
  })
})
