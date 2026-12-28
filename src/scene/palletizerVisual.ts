import type { LineState } from '../domain/types'
import { simulation } from '../runtime'
import { BOX_SIZE, PALLET_HEIGHT, palletSlot } from './cargoModel'
import { CARTON_HEIGHT, CARTON_WIDTH } from './carton'
import { BELT_Y, smoothstep } from './theme'

// 시뮬레이터는 완제품이 라인 끝에 닿는 순간 팔레트 수량을 올린다.
// 화면에서는 그 박스를 적재기가 집어 옮기는 동작을 이어서 보여 준다(연출용).

/** 컨베이어 끝에서 팔레트 중심까지 거리 */
export const PALLET_X = 1.6
/** 한 박스를 옮기는 시간(초) */
const DURATION = 2.4
/** 대기·이동할 때 흡착 패드 높이 */
export const TRAVEL_Y = 1.95
const PALLET_BOXES = 8

export interface Placement {
  /** 팔레트에서 놓일 자리 번호 */
  slot: number
  /** 동작 진행률 0~1 */
  t: number
}

const records = new Map<string, { completed: number; startedAt: number }>()

/** 지금 옮기고 있는 박스. 없으면 null. 같은 프레임에 여러 번 불러도 결과가 같다. */
export function placement(line: LineState): Placement | null {
  const now = simulation.state.time
  let rec = records.get(line.id)
  if (!rec) records.set(line.id, (rec = { completed: line.completed, startedAt: -Infinity }))
  if (rec.completed !== line.completed) {
    rec.completed = line.completed
    rec.startedAt = now
  }
  const t = (now - rec.startedAt) / DURATION
  return t >= 0 && t < 1 ? { slot: (line.completed - 1) % PALLET_BOXES, t } : null
}

const lerp = (a: number, b: number, k: number) => a + (b - a) * k

/** 옮기는 박스의 위치(컨베이어 끝 기준)와 크기. top은 박스 윗면 높이 */
export function boxPose({ slot, t }: Placement): { x: number; z: number; top: number; width: number; height: number } {
  const target = palletSlot(slot)
  const move = smoothstep(0.32, 0.62, t)
  const from = BELT_Y + CARTON_HEIGHT
  const to = PALLET_HEIGHT + (target.layer + 1) * BOX_SIZE
  const raised = lerp(from, TRAVEL_Y, smoothstep(0.14, 0.34, t))
  return {
    x: (PALLET_X + target.x) * move,
    z: target.z * move,
    top: lerp(raised, to, smoothstep(0.6, 0.86, t)),
    // 팔레트 위 박스는 컨베이어 위보다 작게 그리므로 옮기는 동안 크기를 맞춘다
    width: lerp(CARTON_WIDTH, BOX_SIZE, move),
    height: lerp(CARTON_HEIGHT, BOX_SIZE, move),
  }
}

/** 흡착 패드 위치(컨베이어 끝 기준): 내려와 집고, 옮겨 놓은 뒤 다시 올라간다 */
export function gripperPose(p: Placement): { x: number; y: number; z: number } {
  const box = boxPose(p)
  const reach = smoothstep(0, 0.12, p.t) * (1 - smoothstep(0.88, 1, p.t))
  return { x: box.x, z: box.z, y: lerp(TRAVEL_Y, box.top, reach) }
}
