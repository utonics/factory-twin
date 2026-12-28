import type { AgvStatus, StationStatus } from '../domain/types'
import { useFactoryStore } from '../store/useFactoryStore'

export const COLORS = {
  background: '#b4b9bd',
  ground: '#a3a6a8',
  floor: '#d6d6d4',
  wall: '#d3d7d8',
  primary: '#1d4f91',
  accent: '#e8a200',
  steel: '#9ba1a6',
  steelDark: '#4d545b',
  charcoal: '#23272c',
  belt: '#26292d',
  white: '#dfe2e3',
  glass: '#bcd3ff',
  cardboard: '#b98a5a',
  pallet: '#a47c4e',
  rawPart: '#7d858c',
  machined: '#d2d6d9',
  welded: '#7f93a8',
  /** 건물 철골 */
  structure: '#4a6274',
  /** AGV 주행로 도색 */
  lane: '#5d6f7c',
  marking: '#e0a90c',
  ok: '#22b573',
  ng: '#ef4444',
}

export const STATION_STATUS_COLOR: Record<StationStatus, string> = {
  processing: '#22b573',
  idle: '#f5b301',
  blocked: '#f08c1a',
  down: '#ef4444',
}

export const AGV_STATUS_COLOR: Record<AgvStatus, string> = {
  moving: '#2f5bea',
  queued: '#f5b301',
  loading: '#22b573',
  unloading: '#22b573',
  waiting: '#f08c1a',
  charging: '#8b5cf6',
}

/** 컨베이어 벨트 상면 높이 */
export const BELT_Y = 0.85

/** 화면 연출용 시간 증분: 일시정지·배속을 반영 */
export function sceneDelta(delta: number): number {
  const { paused, speed } = useFactoryStore.getState()
  return paused ? 0 : Math.min(delta, 0.1) * speed
}

export function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.min(1, Math.max(0, (x - edge0) / (edge1 - edge0)))
  return t * t * (3 - 2 * t)
}
