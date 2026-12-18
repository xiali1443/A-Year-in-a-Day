export type { ListeningEvent, PlaylistTrack, Format, DataIssue, ParseResult, PlaylistParseResult, ListeningReport, TrackStat, ArtistStat, PlaylistCompleteness, PlaylistReport } from './types'
export { parseListeningFile, parsePlaylistFile, parsePlaylistLink } from './parse'
export { parseTimestamp, offsetLabel } from './time'
export { analyseListens, analyseListens as analyzeListening, analysePlaylist, analysePlaylist as analyzePlaylist, availableYears } from './analyse'
export { makeDemoData, makeDemoData as createDemoEvents } from './demo'

export const LISTEN_CSV_TEMPLATE = 'event_id,track_id,title,artist,started_at,played_seconds\r\nevent-001,track-001,窗前练习曲,示例歌手,2026-05-07T21:58:30+08:00,180\r\nevent-002,track-002,月色短片,示例歌手二,2026-05-08T07:05:00+08:00,145\r\n'
export const LISTEN_JSON_TEMPLATE = JSON.stringify({events:[
  {event_id:'event-001',track_id:'track-001',title:'窗前练习曲',artist:'示例歌手',started_at:'2026-05-07T21:58:30+08:00',played_seconds:180},
  {event_id:'event-002',track_id:'track-002',title:'月色短片',artist:'示例歌手二',started_at:'2026-05-08T07:05:00+08:00',played_seconds:145},
]},null,2)+'\n'
export const PLAYLIST_CSV_TEMPLATE = 'track_id,title,artist,album,duration_seconds,release_year,genre\r\ntrack-001,窗前练习曲,示例歌手,示例专辑,180,2024,轻音乐\r\ntrack-002,月色短片,示例歌手二,,145,2025,\r\n'
export const PLAYLIST_JSON_TEMPLATE = JSON.stringify({expected_count:2,tracks:[
  {track_id:'track-001',title:'窗前练习曲',artist:'示例歌手',album:'示例专辑',duration_seconds:180,release_year:2024,genre:'轻音乐'},
  {track_id:'track-002',title:'月色短片',artist:'示例歌手二',duration_seconds:145,release_year:2025},
]},null,2)+'\n'
