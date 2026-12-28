import { describe, expect, it } from 'vitest'
import { createSlowDetector } from '../src/scene/slowDetector'

/** fps로 seconds초 동안 돌렸을 때 느리다고 판정되는지 */
function run(detect: (delta: number) => boolean, fps: number, seconds: number): boolean {
  for (let i = 0; i < fps * seconds; i++) if (detect(1 / fps)) return true
  return false
}

describe('화면 품질 자동 판정', () => {
  it('충분히 빠르면 고품질을 유지한다', () => {
    expect(run(createSlowDetector(), 60, 60)).toBe(false)
  })

  it('계속 느리면 10초 안에 느린 PC로 판정한다', () => {
    expect(run(createSlowDetector(), 25, 10)).toBe(true)
  })

  it('시작 직후나 잠깐 느린 것은 무시한다', () => {
    const detect = createSlowDetector()
    expect(run(detect, 10, 3)).toBe(false)
    expect(run(detect, 60, 6)).toBe(false)
    expect(run(detect, 20, 1.5)).toBe(false)
    expect(run(detect, 60, 10)).toBe(false)
  })

  it('다른 탭에 다녀온 긴 간격은 속도로 치지 않는다', () => {
    const detect = createSlowDetector()
    run(detect, 60, 4)
    for (let i = 0; i < 10; i++) {
      expect(detect(5)).toBe(false)
      expect(run(detect, 60, 3)).toBe(false)
    }
  })
})
