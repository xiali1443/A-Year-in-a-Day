import { describe,it,expect } from 'vitest'
import {
  analyseListens, analysePlaylist, availableYears, makeDemoData, parseListeningFile,
  parsePlaylistFile, parsePlaylistLink, parseTimestamp,
  LISTEN_CSV_TEMPLATE, LISTEN_JSON_TEMPLATE, PLAYLIST_CSV_TEMPLATE, PLAYLIST_JSON_TEMPLATE,
} from './index'
import type { ListeningEvent, PlaylistTrack } from './index'

const listen=(event_id:string,started_at:string,played_seconds:number,track_id='T1',artist='示例歌手',title='同名歌'):ListeningEvent=>({
  event_id,track_id,artist,title,started_at,played_seconds,
})
const track=(track_id:string,artist='甲',duration_seconds?:number):PlaylistTrack=>({
  track_id,title:'同名歌',artist, ...(duration_seconds===undefined?{}:{duration_seconds}),
})
const sum=(values:number[])=>values.reduce((a,b)=>a+b,0)

describe('time and interval statistics',()=>{
  it('requires an explicit valid offset and strict calendar date',()=>{
    expect(parseTimestamp('2024-02-29T08:00:00+08:00')).toBe(Date.UTC(2024,1,29))
    expect(parseTimestamp('2026-01-01T00:00-09:30')).toBe(Date.UTC(2026,0,1,9,30))
    expect(parseTimestamp('2026-01-01T00:00:00.125Z')).toBe(Date.UTC(2026,0,1,0,0,0,125))
    for (const invalid of ['2025-02-29T08:00:00+08:00','2024-04-31T08:00:00+08:00','2026-01-01T24:00:00Z',
      '2026-01-01T23:59:60Z','2026-01-01T00:00:00','2026-01-01T00:00:00+14:01',
      '2026-01-01T00:00:00+05:60','2026-13-01T00:00:00Z','2026-00-01T00:00:00Z']) {
      expect(parseTimestamp(invalid),invalid).toBe(null)
    }
  })
  it('clips cross-year boundaries and splits hours, months, dates with actual in-year seconds',()=>{
    const first=listen('one','2024-12-31T23:59:00+08:00',120)
    const events=[
      first,
      listen('two','2025-12-31T23:59:30+08:00',90),
      listen('three','2025-01-31T23:59:30+08:00',90,'T2','另一歌手'),
      listen('four','2025-06-10T23:30:00+08:00',60,'T3','另一歌手'),
      first,
      listen('old','2024-01-01T00:00:00+08:00',100),
      listen('bad','2025-02-31T00:00:00+08:00',10),
    ]
    const r=analyseListens(events,2025,480)
    expect(r.totalSeconds).toBe(240)
    expect(r.totalEvents).toBe(4)
    expect(r.invalidEvents).toBe(1)
    expect(r.duplicateEvents).toBe(1)
    expect(r.excludedEvents).toBe(1)
    expect(r.days).toBe(5)
    expect(r.trackCount).toBe(3)
    expect(r.artistCount).toBe(2)
    expect(r.months[0]).toBe(90);expect(r.months[1]).toBe(60)
    expect(r.months[5]).toBe(60);expect(r.months[11]).toBe(30)
    expect(r.hours[0]).toBe(120);expect(r.hours[23]).toBe(120)
    expect(r.peakHours).toEqual([0,23])
    expect(sum(r.hours)).toBe(r.totalSeconds);expect(sum(r.months)).toBe(r.totalSeconds)
    expect(r.tracks.find(t=>t.track_id==='T1')).toMatchObject({seconds:90,plays:2,firstDate:'2025-01-01',lastDate:'2025-12-31'})
    expect(r.hourTracks[0].find(t=>t.track_id==='T1')).toMatchObject({seconds:60,plays:1})
    expect(r.hourTracks[23].find(t=>t.track_id==='T2')).toMatchObject({seconds:30,plays:1})
  })
  it('supports fractional seconds and non-hour UTC offsets with exact millisecond ties',()=>{
    const events=[listen('a','2025-01-01T18:29:59.500Z',1)]
    const r=analyseListens(events,2025,330)
    expect(r.hours[23]).toBe(.5)
    expect(r.hours[0]).toBe(.5)
    expect(r.days).toBe(2)
    expect(r.peakHours).toEqual([0,23])
    expect(r.totalSeconds).toBe(1)
  })
  it('re-evaluates calendar year under the selected fixed UTC offset',()=>{
    const events=[listen('a','2025-01-01T02:00:00Z',60)]
    expect(analyseListens(events,2024,-480).totalSeconds).toBe(60)
    expect(analyseListens(events,2025,-480).totalSeconds).toBe(0)
    expect(analyseListens(events,2025,480).hours[10]).toBe(60)
    expect(availableYears(events,-480)).toEqual([2024])
  })
  it('zero-data and outside-year support has no invented peak or tracks',()=>{
    for (const events of [[],[listen('other','2024-01-01T00:00:00Z',180)]]) {
      const r=analyseListens(events,2025)
      expect(r.peakHours).toEqual([])
      expect(r.totalSeconds).toBe(0);expect(r.days).toBe(0)
      expect(r.tracks).toEqual([]);expect(r.artists).toEqual([])
      expect(r.hours).toEqual(Array(24).fill(0));expect(r.months).toEqual(Array(12).fill(0))
      expect(r.hourTracks).toEqual(Array.from({length:24},()=>[]))
    }
  })
  it('counts playback observations, not repeated hour, for long overlapping records',()=>{
    const r=analyseListens([listen('long','2025-06-02T12:30:00+08:00',86400)],2025)
    expect(r.totalSeconds).toBe(86400)
    expect(r.totalEvents).toBe(1)
    expect(r.days).toBe(2)
    expect(r.hours[12]).toBe(3600)
    expect(r.hourTracks[12][0].plays).toBe(1)
    expect(r.peakHours).toEqual(Array.from({length:24},(_,i)=>i))
  })
  it('available years includes adjacent local years touched by playback',()=>{
    expect(availableYears([listen('new','2025-12-31T23:59:59+08:00',2)])).toEqual([2026,2025])
  })
  it('invalid year or UTC offset cannot silently shift the report',()=>{
    expect(()=>analyseListens([],2025,841)).toThrow()
    expect(()=>analyseListens([],2025,480.5)).toThrow()
    expect(()=>analyseListens([],NaN,480)).toThrow()
  })
})

describe('listening file parsing',()=>{
  it('parses BOM, CRLF, escaped quotes, quoted commas and embedded newline CSV',()=>{
    const csv='\uFEFFevent_id,track_id,title,artist,started_at,played_seconds\r\ne1,t1,"雨, ""后来""","南方\n乐队",2026-02-02T12:03:00+08:00,17.125\r\n'
    const r=parseListeningFile(csv)
    expect(r.records[0]).toMatchObject({event_id:'e1',track_id:'t1',title:'雨, "后来"',artist:'南方\n乐队',played_seconds:17.125})
    expect(r.issues).toEqual([])
    expect(analyseListens(r.records).totalSeconds).toBe(17.125)
  })
  it('rejects duplicate IDs after first valid entry and records invalid rows',()=>{
    const records=[
      listen('e1','2026-03-04T12:00:00Z',50),
      listen('e1','2026-03-04T14:00:00Z',99),
      listen('e2','2026-03-04T12:00:00Z',-5),
      listen('e3','2026-12-32T12:00:00Z',10),
      listen('e4','2026-03-04T12:00:00Z',10,'T2'),
      listen('zero','2026-03-04T12:00:00Z',0),
    ]
    const result=parseListeningFile(JSON.stringify({events:records}),'json')
    expect(result.records.map(x=>x.event_id)).toEqual(['e1','e4'])
    expect(result.invalidCount).toBe(3)
    expect(result.duplicateCount).toBe(1)
    expect(result.issues.map(i=>i.severity)).toEqual(['warning','error','error','error'])
    const report=analyseListens(result.records)
    expect(report.trackCount).toBe(2)
    expect(report.totalSeconds).toBe(60)
  })
  it('malformed CSV and JSON report whole-file errors without raw data',()=>{
    const invalids=[
      ['event_id,track_id\ne1,t1','csv'],
      ['event_id,event_id,track_id,title,artist,started_at,played_seconds\ne1,e2,t1,a,b,c,d','csv'],
      ['event_id,track_id,title,artist,started_at,played_seconds\ne1,t1,"oops,b,2026-01-01T07:00:00Z,9','csv'],
      ['{ "private-note": bad private text }','json'],
      ['{}','json'],
    ] as const
    for (const [text,format] of invalids) {
      const r=parseListeningFile(text,format)
      expect(r.records).toEqual([]);expect(r.issues[0].severity).toBe('error');expect(r.issues[0].row).toBe(0)
      expect(r.issues[0].message).not.toContain('bad private text')
    }
  })
  it('reports bad CSV column count per row and retains valid rows',()=>{
    const r=parseListeningFile('event_id,track_id,title,artist,started_at,played_seconds\ne1,t1,a,b,2026-01-01T07:00:00Z,5\ne2,t2,a,b')
    expect(r.records).toHaveLength(1);expect(r.invalidCount).toBe(1)
    expect(r.issues[0].row).toBe(3)
  })
  it('both downloadable templates parse correctly',()=>{
    for (const template of [LISTEN_CSV_TEMPLATE,LISTEN_JSON_TEMPLATE]) {
      const r=parseListeningFile(template)
      expect(r.issues).toEqual([]);expect(r.records).toHaveLength(2)
      expect(analyseListens(r.records).totalSeconds).toBe(325)
    }
  })
})

describe('local playlist report (not listening history)',()=>{
  it('validates only canonical official host and removes tracking without network requests',()=>{
    expect(parsePlaylistLink('https://music.163.com/playlist?id=123456789&uct2=fictional-test-tracker')).toEqual({id:'123456789',url:'https://music.163.com/playlist?id=123456789'})
    expect(parsePlaylistLink('https://music.163.com/#/playlist?id=123')).toEqual({id:'123',url:'https://music.163.com/playlist?id=123'})
    expect(parsePlaylistLink('http://music.163.com/m/playlist?id=00123')).toEqual({id:'123',url:'https://music.163.com/playlist?id=123'})
    for(const bad of ['https://evil.example/playlist?id=123','https://music.163.com.bad.example/playlist?id=123',
      'https://music.163.com@evil.example/playlist?id=123','https://user:pass@music.163.com/playlist?id=123',
      'https://music.163.com/playlist?id=123&id=456','https://music.163.com/playlist?id=abc',
      'https://music.163.com/song?id=123','https://music.163.com/playlist?id=0','javascript:alert(1)']) {
      expect(parsePlaylistLink(bad),bad).toBe(null)
    }
  })
  it('normalizes user-provided nested exported metadata and preserves source IDs and co-credits',()=>{
    const r=parsePlaylistFile(JSON.stringify({playlist:{trackCount:3,trackIds:[{id:123},{id:456},{id:789}],tracks:[
      {id:123,name:'首曲',ar:[{name:'甲'},{name:'乙'}],al:{name:'专辑A',id:900},dt: 121_500},
      {id:'456',name:'次曲',ar:[{name:'乙'}],al:{name:'专辑A',id:900},duration_seconds:60,release_year:2022,genre:'流行'},
    ]}}))
    expect(r.issues).toEqual([]);expect(r.expectedCount).toBe(3);expect(r.expectedTrackIds).toEqual(['123','456','789'])
    expect(r.records[0]).toMatchObject({track_id:'123',artist:'甲 / 乙',artist_names:['甲','乙'],duration_seconds:121.5,album:'专辑A',album_id:'900'})
    const profile=analysePlaylist(r.records,r.expectedCount,r.expectedTrackIds)
    expect(profile.trackCount).toBe(2);expect(profile.albumCount).toBe(1);expect(profile.artistCount).toBe(2)
    expect(profile.knownDurationCount).toBe(2);expect(profile.catalogSeconds).toBe(181.5)
    expect(profile.artists[0]).toEqual({artist:'乙',count:2})
    expect(profile.genres).toEqual([{genre:'流行',count:1}])
    expect(profile.completeness).toBe('partial');expect(profile.missingCount).toBe(1);expect(profile.unexpectedCount).toBe(0)
    expect(profile).not.toHaveProperty('hours');expect(profile).not.toHaveProperty('totalSeconds')
  })
  it('partial/count/unknown/over are distinct, exact ID matching rejects same-count substitution',()=>{
    const tracks=[track('1'),track('2'),track('2')]
    expect(analysePlaylist(tracks).completeness).toBe('unknown')
    expect(analysePlaylist(tracks,3)).toMatchObject({completeness:'partial',missingCount:1,verification:'count'})
    expect(analysePlaylist(tracks,2)).toMatchObject({completeness:'complete',missingCount:0,verification:'count'})
    expect(analysePlaylist(tracks,1)).toMatchObject({completeness:'over',unexpectedCount:1})
    expect(analysePlaylist(tracks,2,['1','3'])).toMatchObject({completeness:'partial',missingCount:1,unexpectedCount:1,verification:'ids'})
    expect(analysePlaylist(tracks,2,['2','1'])).toMatchObject({completeness:'complete',verification:'ids'})
    expect(analysePlaylist(tracks,3,['1','2']).completeness).toBe('unknown')
    expect(analysePlaylist(tracks,2,['1','1']).completeness).toBe('unknown')
  })
  it('contradictory embedded declared counts cannot be called complete',()=>{
    const r=parsePlaylistFile(JSON.stringify({expected_count:1,playlist:{trackCount:2,tracks:[track('a')]}}))
    expect(r.expectedCount).toBe(null)
    expect(r.metadataConflict).toBe(true)
    expect(analysePlaylist(r.records,1,null,r.metadataConflict).completeness).toBe('unknown')
    expect(r.issues.some(i=>i.severity==='warning')).toBe(true)
    expect(analysePlaylist(r.records,r.expectedCount,r.expectedTrackIds).completeness).toBe('unknown')
  })
  it('invalid declaration cannot be repaired accidentally by a matching manual count',()=>{
    const r=parsePlaylistFile(JSON.stringify({expected_count:1,expected_track_ids:['a','a'],tracks:[track('a')]}))
    expect(r.metadataConflict).toBe(true)
    expect(r.expectedCount).toBe(null)
    expect(analysePlaylist(r.records,1,null,r.metadataConflict).completeness).toBe('unknown')
  })
  it('metadata import retains first canonical ID and separately flags missing required and invalid optional fields',()=>{
    const rows=[
      {...track('A','甲',5),release_year:2024},
      track('A','乙',1000),
      {title:'无 ID',artist:'甲'},
      {...track('B','乙'),duration_seconds:-2,release_year:'未知'},
    ]
    const r=parsePlaylistFile(JSON.stringify(rows))
    expect(r.invalidCount).toBe(1);expect(r.duplicateCount).toBe(1)
    expect(r.records.map(x=>x.track_id)).toEqual(['A','B'])
    expect(r.issues.filter(i=>i.severity==='warning')).toHaveLength(3)
    const s=analysePlaylist(r.records,2)
    expect(s.catalogSeconds).toBe(5);expect(s.knownDurationCount).toBe(1);expect(s.releaseYears).toEqual([{year:2024,count:1}])
  })
  it('preserves unknown catalogue duration, not zero listening time',()=>{
    expect(analysePlaylist([track('A')]).catalogSeconds).toBe(null)
    expect(analysePlaylist([]).knownDurationCount).toBe(0)
  })
  it('both playlist templates are usable',()=>{
    for (const t of [PLAYLIST_CSV_TEMPLATE,PLAYLIST_JSON_TEMPLATE]) {
      const r=parsePlaylistFile(t)
      expect(r.issues).toEqual([]);expect(r.records).toHaveLength(2)
      expect(analysePlaylist(r.records,r.expectedCount).catalogSeconds).toBe(325)
    }
  })
})

describe('fictional demo diary',()=>{
  it('is deterministic, substantial, spans all months, and produces measured summaries',()=>{
    const events=makeDemoData(2026), other=makeDemoData(2026)
    expect(events).toEqual(other)
    expect(events).toHaveLength(3200)
    expect(new Set(events.map(e=>e.event_id)).size).toBe(3200)
    expect(new Set(events.map(e=>e.track_id)).size).toBe(144)
    expect(events.every(e=>e.track_id.startsWith('fictional-') && e.event_id.startsWith('fictional-'))).toBe(true)
    const r=analyseListens(events)
    expect(r.totalEvents).toBe(3200)
    expect(r.trackCount).toBe(144)
    expect(r.artistCount).toBe(24)
    expect(r.months.every(s=>s>0)).toBe(true)
    expect(r.hours.every(s=>s>0)).toBe(true)
    expect(sum(r.months)).toBe(r.totalSeconds)
    expect(sum(r.hours)).toBe(r.totalSeconds)
    expect(r.peakHours.length).toBeGreaterThan(0)
    expect(r.days).toBeGreaterThan(250)
    expect(makeDemoData(2025)[0]).not.toEqual(events[0])
  })
})
