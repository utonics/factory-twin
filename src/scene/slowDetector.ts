/** 시작 직후에는 셰이더 준비 등으로 느리므로 재지 않는다(초) */
const SETTLE = 3
const WINDOW = 2
/** 이 속도에 못 미치는 구간이 연속으로 나오면 느린 PC로 본다 */
const MIN_FPS = 40
const SLOW_WINDOWS = 2
/** 다른 탭에 다녀온 경우처럼 한 번에 크게 벌어진 간격은 속도로 치지 않는다(초) */
const GAP = 1

/** 프레임 간격(초)을 넣으면, 계속 느린 상태로 판정되는 순간 true를 돌려준다 */
export function createSlowDetector(): (delta: number) => boolean {
  let settle = SETTLE
  let time = 0
  let frames = 0
  let slow = 0
  return (delta) => {
    if (delta > GAP) {
      time = frames = slow = 0
      return false
    }
    if (settle > 0) {
      settle -= delta
      return false
    }
    time += delta
    frames++
    if (time < WINDOW) return false
    slow = frames / time < MIN_FPS ? slow + 1 : 0
    time = frames = 0
    return slow >= SLOW_WINDOWS
  }
}
