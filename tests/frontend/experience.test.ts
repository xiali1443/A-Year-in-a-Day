import { describe,it,expect } from 'vitest'
import { normaliseHour,hourLabel,formatDuration,limitGraphemes,graphemes,barRatio,timezoneLabel } from '../../src/frontend/experience'
describe('frontend interaction primitives',()=>{
  it('wraps the hour, snaps fractional values',()=>{expect(normaliseHour(24)).toBe(0);expect(normaliseHour(-1)).toBe(23);expect(normaliseHour(23.8)).toBe(0);expect(hourLabel(8)).toBe('08:00')})
  it('keeps visible characters intact when limiting a letter',()=>{const text='🎵👩‍💻a\u0301'+ '春'.repeat(38);const result=limitGraphemes(text);expect(graphemes(result)).toHaveLength(40);expect(result.startsWith('🎵👩‍💻a\u0301')).toBe(true)})
  it('formats actual seconds without dropping small values',()=>{expect(formatDuration(50)).toBe('50 秒');expect(formatDuration(.5)).toBe('0.5 秒');expect(formatDuration(80)).toBe('1 分 20 秒');expect(formatDuration(3665)).toBe('1 小时 01 分 05 秒')})
  it('handles empty charts and signed clock offsets',()=>{expect(barRatio(0,[0,0])).toBe(0);expect(barRatio(5,[5,10])).toBe(.5);expect(timezoneLabel(-330)).toBe('UTC−05:30')})
})
