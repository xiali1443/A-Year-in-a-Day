import type { DataIssue, ListeningEvent, PlaylistTrack, ParseResult, PlaylistParseResult, Format } from './types'
import { parseTimestamp } from './time'

const MAX_ROWS = 100_000
const MAX_INPUT_CHARS = 12_000_000
/** Limit a single playback observation to one day; long actual sessions can be split into events. */
const MAX_PLAY_SECONDS = 86_400

type Obj = Record<string, unknown>
function object(value: unknown): value is Obj { return typeof value === 'object' && value !== null && !Array.isArray(value) }
function own(o: Obj, key: string): unknown { return Object.hasOwn(o, key) ? o[key] : undefined }
function first(o: Obj, ...keys: string[]): unknown {
  for (const key of keys) {
    const value = own(o, key)
    if (value !== undefined && value !== null && value !== '') return value
  }
  return undefined
}

function plain(value: unknown, max = 500): string | undefined {
  if (typeof value !== 'string') return undefined
  const result = value.trim()
  return result && [...result].length <= max ? result : undefined
}

function id(value: unknown): string | undefined {
  if (typeof value === 'number') {
    if (!Number.isSafeInteger(value) || value <= 0) return undefined
    return String(value)
  }
  const text = plain(value, 150)
  if (!text || /[\x00-\x1f\x7f]/.test(text)) return undefined
  return text
}

function finiteNumber(value: unknown): number | null {
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  if (typeof value !== 'string') return null
  const v = value.trim()
  if (!v || !/^[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?$/i.test(v)) return null
  const n = Number(v)
  return Number.isFinite(n) ? n : null
}

export function playbackMs(value: unknown): number | null {
  const n = finiteNumber(value)
  if (n === null || n <= 0 || n > MAX_PLAY_SECONDS) return null
  // Inputs represent seconds; normalize to the nearest millisecond before arithmetic.
  // Accumulate integer milliseconds to avoid floating-point tie/rounding drift.
  const ms = Math.round(n * 1000)
  return ms > 0 ? ms : null
}

function credits(value: unknown): string[] | undefined {
  if (!Array.isArray(value)) return undefined
  const names = value.map(v => plain(object(v) ? own(v, 'name') : v)).filter((x): x is string => Boolean(x))
  if (names.length !== value.length) return undefined
  return names.length ? [...new Set(names)] : undefined
}

interface Normalization<T> {
  value?: T
  errors: string[]
  warnings: string[]
}

export function normalizeListen(raw: unknown): Normalization<ListeningEvent> {
  if (!object(raw)) return { errors: ['记录必须为对象'], warnings: [] }
  const event_id = id(own(raw, 'event_id')), track_id = id(own(raw, 'track_id'))
  const title = plain(own(raw, 'title'))
  const artistField = own(raw, 'artist')
  const artist_names = credits(own(raw, 'artist_names')) ?? credits(artistField)
  const artist = plain(artistField) ?? artist_names?.join(' / ')
  const started = own(raw, 'started_at')
  const timestamp = parseTimestamp(started)
  const ms = playbackMs(own(raw, 'played_seconds'))
  const errors = [
    !event_id && '缺少有效 event_id（字符串或安全正整数）',
    !track_id && '缺少有效 track_id（字符串或安全正整数）',
    !title && '缺少有效 title（非空歌曲名）',
    !artist && '缺少有效 artist（非空歌手名）',
    timestamp === null && 'started_at 必须为含 Z 或 UTC 偏移量的有效 ISO 日期时间',
    ms === null && 'played_seconds 必须大于 0 且不超过 86400，至少 1ms',
  ].filter((s): s is string => Boolean(s))
  if (errors.length) return { errors, warnings: [] }
  return {
    value: {
      event_id: event_id!, track_id: track_id!, title: title!, artist: artist!,
      started_at: (started as string).trim(), played_seconds: ms! / 1000,
      ...(artist_names ? { artist_names } : {}),
    },
    errors: [], warnings: [],
  }
}

/** Normalize common user-exported JSON aliases, never request missing metadata remotely. */
export function normalizePlaylist(raw: unknown): Normalization<PlaylistTrack> {
  if (!object(raw)) return { errors: ['曲目必须为对象'], warnings: [] }
  const track_id = id(first(raw, 'track_id', 'id', 'song_id', 'songId'))
  const title = plain(first(raw, 'title', 'name', 'song_name'))
  const artistField = first(raw, 'artist', 'artists', 'ar')
  const artist_names = credits(first(raw, 'artist_names', 'artists', 'ar')) ?? credits(artistField)
  const artist = plain(artistField) ?? artist_names?.join(' / ')
  const errors = [
    !track_id && '缺少有效 track_id / id（不能按同名歌猜测 ID）',
    !title && '缺少有效 title / name',
    !artist && '缺少有效 artist / artists / ar',
  ].filter((s): s is string => Boolean(s))
  if (errors.length) return { errors, warnings: [] }

  const warnings: string[] = []
  const albumField = first(raw, 'album', 'al')
  const album = plain(object(albumField) ? own(albumField, 'name') : albumField)
  const album_id = id(first(raw, 'album_id') ?? (object(albumField) ? own(albumField,'id') : undefined))
  const genre = plain(own(raw, 'genre'), 200)
  const durationSeconds = first(raw, 'duration_seconds')
  const durationMs = first(raw, 'duration_ms', 'dt')
  let duration: number | undefined
  if (durationSeconds !== undefined || durationMs !== undefined) {
    const n = finiteNumber(durationSeconds ?? durationMs)
    const seconds = n === null ? null : n / (durationSeconds === undefined ? 1000 : 1)
    if (seconds === null || seconds <= 0 || seconds > MAX_PLAY_SECONDS || Math.round(seconds * 1000) <= 0) {
      warnings.push('无效的曲库时长已忽略')
    } else duration = Math.round(seconds * 1000) / 1000
  }
  const release = first(raw, 'release_year')
  let release_year: number | undefined
  if (release !== undefined) {
    const n = finiteNumber(release)
    if (n === null || !Number.isInteger(n) || n < 1 || n > 9999) warnings.push('无效的发行年份已忽略')
    else release_year = n
  }
  return {
    value: {
      track_id: track_id!, title: title!, artist: artist!,
      ...(artist_names ? { artist_names } : {}),
      ...(album ? { album } : {}),
      ...(album_id ? { album_id } : {}),
      ...(duration !== undefined ? { duration_seconds: duration } : {}),
      ...(release_year !== undefined ? { release_year } : {}),
      ...(genre ? { genre } : {}),
    }, errors: [], warnings,
  }
}

/** RFC-4180-style comma-separated parser with escaped quotes, CRLF and multiline cells. */
function csvRows(text: string): string[][] {
  const rows: string[][] = []
  let row: string[] = [], field = '', quoted = false, closed = false, atFieldStart = true
  function pushField() { row.push(field); field = ''; closed = false; atFieldStart = true }
  function pushRow() {
    pushField()
    if (row.some(c => c.trim() !== '')) rows.push(row)
    if (rows.length > MAX_ROWS + 1) throw new Error('CSV 记录超过 100000 条上限')
    row = []
  }
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"') {
        if (text[i + 1] === '"') { field += '"'; i++ }
        else { quoted = false; closed = true }
      } else field += c
      continue
    }
    if (c === ',') { pushField(); continue }
    if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++
      pushRow(); continue
    }
    if (closed) {
      // Whitespace after closing quote is not significant in common exported CSV files.
      if (c === ' ' || c === '\t') continue
      throw new Error('CSV 引号结束后存在非法字符')
    }
    if (c === '"' && atFieldStart) { quoted = true; atFieldStart = false; continue }
    if (c === '"') throw new Error('CSV 未转义的引号')
    field += c; atFieldStart = false
  }
  if (quoted) throw new Error('CSV 有未闭合的引号')
  if (row.length || field || closed || !atFieldStart) pushRow()
  return rows
}

interface InputRows {
  rows: { row: number; raw: unknown; malformed?: string }[]
  metadata: Obj[]
}
function extract(text: string, format?: Format, playlist = false): InputRows {
  const trimmed = text.replace(/^\uFEFF/, '').trim()
  if (!trimmed) throw new Error('文件为空')
  if (trimmed.length > MAX_INPUT_CHARS) throw new Error('文件过大；请拆分为不超过 1200 万字符的文件')
  const kind = format ?? (/^[\[{]/.test(trimmed) ? 'json' : 'csv')
  if (kind === 'json') {
    const parsed: unknown = JSON.parse(trimmed)
    let arr: unknown = parsed
    const metadata: Obj[] = []
    if (object(parsed)) {
      metadata.push(parsed)
      if (playlist && object(own(parsed,'playlist'))) {
        const source = own(parsed,'playlist') as Obj
        metadata.push(source)
        arr = first(source, 'tracks', 'songs')
      } else arr = playlist ? first(parsed, 'tracks', 'songs', 'records') : first(parsed, 'events', 'records')
    }
    if (!Array.isArray(arr)) throw new Error(playlist ? 'JSON 需为曲目数组或带 tracks 的对象' : 'JSON 需为播放记录数组或带 events 的对象')
    if (arr.length > MAX_ROWS) throw new Error('JSON 记录超过 100000 条上限')
    return { rows: arr.map((raw,i) => ({ raw, row:i + 1 })), metadata }
  }
  const rows = csvRows(trimmed)
  if (!rows.length) throw new Error('CSV 缺少表头')
  const headers = rows.shift()!.map(c => c.trim())
  if (headers.some(h => !h) || new Set(headers).size !== headers.length) throw new Error('CSV 表头为空或有重复列')
  const required = playlist ? [
    ['track_id','id','song_id','songId'], ['title','name','song_name'], ['artist','artists','ar'],
  ] : [['event_id'], ['track_id'], ['title'], ['artist'], ['started_at'], ['played_seconds']]
  const missing = required.filter(alternatives => !alternatives.some(h => headers.includes(h)))
  if (missing.length) throw new Error('CSV 缺少必要列：' + missing.map(a => a.join('/')).join('、'))
  return {
    rows: rows.map((cells, i) => {
      if (cells.length !== headers.length) return { raw: undefined, row:i+2, malformed:'列数与表头不一致' }
      const raw: Obj = Object.create(null)
      headers.forEach((h,j)=> { raw[h] = cells[j] })
      return { raw, row:i+2 }
    }),
    metadata: [],
  }
}
function parseRows<T>(rows: InputRows['rows'], normalize:(raw:unknown)=>Normalization<T>, identity:(record:T)=>string):ParseResult<T> {
  const records: T[] = [], issues: DataIssue[] = []
  let invalidCount = 0, duplicateCount = 0
  const seen = new Set<string>()
  for (const entry of rows) {
    if (entry.malformed) {
      invalidCount++
      issues.push({row:entry.row,message:entry.malformed,severity:'error'})
      continue
    }
    const normalized = normalize(entry.raw)
    if (!normalized.value) {
      invalidCount++
      issues.push({row:entry.row,message:normalized.errors.join('；') || '无效记录',severity:'error'})
      continue
    }
    const key = identity(normalized.value)
    if (seen.has(key)) {
      duplicateCount++
      issues.push({row:entry.row,message:'重复 ID：保留第一次有效记录，忽略此记录',severity:'warning'})
      continue
    }
    seen.add(key)
    for (const message of normalized.warnings) issues.push({row:entry.row,message,severity:'warning'})
    records.push(normalized.value)
  }
  return {records,issues,invalidCount,duplicateCount}
}
function fatal<T>(error: unknown): ParseResult<T> {
  // JSON parse errors may embed raw user-provided text; report a generic parse error
  // instead of echoing personal event content or invalid JSON snippets.
  const message = error instanceof SyntaxError ? 'JSON 格式不合法' : error instanceof Error ? error.message : '导入失败'
  return {records:[],issues:[{row:0,message,severity:'error'}],invalidCount:0,duplicateCount:0}
}

export function parseListeningFile(text:string, format?: Format): ParseResult<ListeningEvent> {
  try {
    const input = extract(text,format)
    return parseRows(input.rows,normalizeListen,x=>x.event_id)
  } catch (error) { return fatal(error) }
}
export function normalizeExpectedCount(value: unknown): number | null {
  const n = finiteNumber(value)
  return n !== null && Number.isSafeInteger(n) && n >= 0 && n <= MAX_ROWS ? n : null
}
function matchesSet(a:readonly string[], b:readonly string[]):boolean {
  if (a.length !== b.length) return false
  const expected = new Set(a)
  return b.every(x => expected.has(x))
}
function expected(metadata: Obj[], issues: DataIssue[]): Pick<PlaylistParseResult,'expectedCount'|'expectedTrackIds'|'metadataConflict'> {
  const counts = new Set<number>()
  let ids: string[] | null = null
  let conflictedIds = false, badCount = false
  for (const item of metadata) {
    for (const key of ['expected_count','expectedCount','trackCount','total_count']) {
      const v = own(item,key)
      if (v === undefined || v === null || v === '') continue
      const n = normalizeExpectedCount(v)
      if (n === null) {
        badCount = true
        issues.push({row:0,message:'无效的声明曲目总数已忽略',severity:'warning'})
      } else counts.add(n)
    }
    const raw = first(item,'expected_track_ids','expectedTrackIds','trackIds')
    if (raw !== undefined) {
      if (!Array.isArray(raw) || raw.length > MAX_ROWS) {
        conflictedIds = true
        issues.push({row:0,message:'声明的曲目 ID 清单无效',severity:'warning'})
        continue
      }
      const list = raw.map(x => id(object(x) ? first(x,'id','track_id') : x))
      if (list.some(x => x === undefined) || new Set(list).size !== list.length) {
        conflictedIds = true
        issues.push({row:0,message:'声明曲目 ID 有缺失或重复，无法进行集合校验',severity:'warning'})
      } else if (ids && !matchesSet(ids, list as string[])) {
        conflictedIds = true
        issues.push({row:0,message:'文件包含相互冲突的曲目 ID 清单',severity:'warning'})
      } else ids = list as string[]
    }
  }
  if (conflictedIds) ids = null
  if (counts.size > 1 || (ids !== null && counts.size === 1 && !counts.has(ids.length))) {
    issues.push({row:0,message:'文件中的声明总数与曲目 ID 清单不一致，无法确认完整性；请核对来源',severity:'warning'})
    return {expectedCount:null,expectedTrackIds:null,metadataConflict:true}
  }
  if (badCount || conflictedIds) return {expectedCount:null,expectedTrackIds:null,metadataConflict:true}
  return {expectedCount:ids !== null ? ids.length : counts.values().next().value ?? null,expectedTrackIds:ids,metadataConflict:false}
}
export function parsePlaylistFile(text:string, format?:Format): PlaylistParseResult {
  try {
    const input = extract(text,format,true)
    const result = parseRows(input.rows,normalizePlaylist,x=>x.track_id)
    return {...result,...expected(input.metadata,result.issues)}
  } catch (error) { return {...fatal<PlaylistTrack>(error),expectedCount:null,expectedTrackIds:null,metadataConflict:false} }
}

/**
 * Pure URI validation. Does not fetch, open, redirect, or call any external service.
 * A valid URL only supplies an ID; it never proves how many songs were collected.
 */
export function parsePlaylistLink(input:string): {id:string;url:string}|null {
  if (typeof input !== 'string') return null
  const text = input.trim()
  if (!text || text.length > 4096) return null
  try {
    const uri = new URL(text)
    if (!['https:','http:'].includes(uri.protocol) || uri.hostname !== 'music.163.com' || uri.port || uri.username || uri.password) return null
    let query: URLSearchParams
    if (['/playlist','/m/playlist'].includes(uri.pathname)) query = uri.searchParams
    else if (uri.pathname === '/' && /^#\/(?:m\/)?playlist\?/.test(uri.hash)) query = new URLSearchParams(uri.hash.split('?').slice(1).join('?'))
    else return null
    const values = query.getAll('id')
    if (values.length !== 1 || !/^[0-9]{1,20}$/.test(values[0])) return null
    const canonical = values[0].replace(/^0+/, '')
    if (!canonical) return null
    return {id:canonical,url:'https://music.163.com/playlist?id='+canonical}
  } catch { return null }
}
