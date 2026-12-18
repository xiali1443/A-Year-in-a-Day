/** A playback observation; the interval is [started_at, started_at + played_seconds). */
export interface ListeningEvent {
  event_id: string
  track_id: string
  title: string
  artist: string
  started_at: string
  played_seconds: number
  /** Optional explicit individual credits; never infer from punctuation in artist names. */
  artist_names?: string[]
}

export interface PlaylistTrack {
  track_id: string
  title: string
  artist: string
  artist_names?: string[]
  album?: string
  album_id?: string
  duration_seconds?: number
  release_year?: number
  genre?: string
}

export type Format = 'json' | 'csv'
export interface DataIssue {
  /** Logical record number (header is row 1 for CSV); 0 denotes a whole-file issue. */
  row: number
  message: string
  severity: 'error' | 'warning'
}
export interface ParseResult<T> {
  records: T[]
  issues: DataIssue[]
  invalidCount: number
  duplicateCount: number
}

export interface PlaylistParseResult extends ParseResult<PlaylistTrack> {
  /** Explicit declaration or usable expected IDs, not a server-confirmed count. */
  expectedCount: number | null
  expectedTrackIds: string[] | null
  /** Supplied count/ID declarations were invalid or internally inconsistent. */
  metadataConflict: boolean
}

export interface TrackStat {
  track_id: string
  title: string
  artist: string
  seconds: number
  plays: number
  /** Local date within the selected report year. */
  firstDate: string
  lastDate: string
}

export interface ArtistStat {
  artist: string
  seconds: number
  plays: number
}

export interface ListeningReport {
  year: number
  offsetMinutes: number
  totalSeconds: number
  totalEvents: number
  days: number
  trackCount: number
  artistCount: number
  /** Seconds in Jan..Dec of report year (length 12). */
  months: number[]
  /** Seconds by local clock hour 0..23 (length 24). */
  hours: number[]
  /** All tied hours with greatest positive total; empty for zero data. */
  peakHours: number[]
  tracks: TrackStat[]
  artists: ArtistStat[]
  /** Per-hour per-track statistics, ranked by observed seconds. */
  hourTracks: TrackStat[][]
  /** Valid unique events wholly outside the target year. */
  excludedEvents: number
  invalidEvents: number
  duplicateEvents: number
}

export type PlaylistCompleteness = 'complete' | 'partial' | 'unknown' | 'over'
export interface PlaylistReport {
  /** Source order (not a playback ranking). */
  tracks: PlaylistTrack[]
  trackCount: number
  artistCount: number
  albumCount: number
  knownDurationCount: number
  /** Sum of known catalogue durations only, not played time. */
  catalogSeconds: number | null
  artists: { artist: string; count: number }[]
  genres: { genre: string; count: number }[]
  releaseYears: { year: number; count: number }[]
  completeness: PlaylistCompleteness
  expectedCount: number | null
  missingCount: number | null
  unexpectedCount: number | null
  /** 'count' compares only to user/file declared count; 'ids' compares exact supplied IDs. */
  verification: 'unknown' | 'count' | 'ids'
}
