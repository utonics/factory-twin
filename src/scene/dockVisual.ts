import type { TruckState } from '../domain/types'
import { TRUCK_LOAD_INTERVAL } from '../sim/engine'
import { TRUCK_LENGTH } from '../sim/geometry'
import { smoothstep } from './theme'

// 시뮬레이터는 상차 간격마다 팔레트 하나를 적치장에서 트럭으로 옮긴다.
// 화면에서는 그 간격 동안 리프트가 팔레트를 올려 트럭에 밀어 넣는 동작을 보여 준다(연출용).

/** 도크 벽에서 리프트 중심까지 거리 */
export const LIFT_X = -1.4
/** 리프트 상판이 가장 낮을 때와 트럭 적재함 바닥 높이 */
const LIFT_LOW = 0.26
export const TRUCK_BED_Y = 1.15
const SLOT_PITCH = 1.5

/** 트럭 안 k번째 팔레트의 x(앞쪽부터 채운다) */
export function truckSlotX(truckX: number, k: number): number {
  return truckX + TRUCK_LENGTH / 2 - 4.2 - k * SLOT_PITCH
}

/** 리프트 상판 높이와, 올라탄 팔레트가 트럭 안 자리까지 간 정도(0~1, 없으면 null) */
export function dockLoading(truck: TruckState, staged: number): { height: number; pallet: number | null } {
  let up = 0
  let pallet: number | null = null
  if (truck.status === 'docked') {
    const p = 1 - truck.timer / TRUCK_LOAD_INTERVAL
    // 앞 팔레트를 실은 뒤라면 내려오는 것부터 시작한다
    const lowering = truck.load > 0 ? 1 - smoothstep(0, 0.2, p) : 0
    up = Math.max(lowering, smoothstep(0.26, 0.6, p))
    if (staged > 0 && p > 0.2) pallet = smoothstep(0.62, 1, p)
  } else if (truck.status === 'departing') {
    up = 1 - smoothstep(0, 1.2, truck.timer)
  }
  return { height: LIFT_LOW + (TRUCK_BED_Y - LIFT_LOW) * up, pallet }
}
