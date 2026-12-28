import { Vector3 } from 'three'
import { factoryLayout } from '../data/factoryLayout'

export type AreaId = 'all' | 'warehouse' | 'L1' | 'L2' | 'shipping' | 'charging' | 'cnc' | 'robot' | 'inspection' | 'packaging' | 'input' | 'output' | 'dock'

interface Area {
  id: AreaId
  label: string
  target: [number, number, number]
  /** 시점 중심에서 카메라까지 거리 */
  distance: number
  /** 시점 중심 → 카메라 방향. 생략하면 기본 시점 방향 */
  direction?: [number, number, number]
}

const { charging } = factoryLayout.agv
const chargingX = charging.bays.reduce((sum, b) => sum + b.x, 0) / charging.bays.length
const wh = factoryLayout.warehouse
const line = (id: string) => factoryLayout.lines.find((l) => l.id === id)!
const robot = line('L2').stations.find((s) => s.kind === 'robot')!
const inspection = line('L2').stations.find((s) => s.kind === 'inspection')!
const packaging = line('L2').stations.find((s) => s.kind === 'packaging')!
const cnc = line('L2').stations.find((s) => s.kind === 'cnc')!

/** 상단 바 구역 선택 목록. 카메라는 기본 시점과 같은 방향에서 구역 중심을 바라본다. */
export const AREAS: Area[] = [
  { id: 'all', label: '전체 공장', target: [10, 0, 8], distance: 117 },
  { id: 'warehouse', label: '자재창고', target: [(wh.minX + wh.maxX) / 2, 0, (wh.minZ + wh.maxZ) / 2], distance: 62 },
  { id: 'L1', label: line('L1').name, target: [1, 0, line('L1').z], distance: 44 },
  { id: 'L2', label: line('L2').name, target: [1, 0, line('L2').z], distance: 44 },
  // 오른쪽 패널에 가리지 않도록 시점 중심을 구역보다 약간 동쪽·남쪽에 둔다
  { id: 'shipping', label: '출하장', target: [42, 0, 17], distance: 56 },
  { id: 'charging', label: 'AGV 충전소', target: [chargingX, 0, charging.bayZ - 0.5], distance: 30 },
  // 설비를 눈높이에 가깝게 보는 근접 시점
  { id: 'cnc', label: 'CNC 가공기 근접', target: [cnc.x + 1, 0, line('L2').z - 2.4], distance: 12, direction: [0.36, 0.46, 1] },
  { id: 'robot', label: '용접 로봇 근접', target: [robot.x + 1, 0, line('L2').z - 2], distance: 13, direction: [-0.5, 0.5, 1] },
  { id: 'inspection', label: '비전 검사기 근접', target: [inspection.x + 0.7, 0, line('L2').z - 2], distance: 11, direction: [0.42, 0.42, 1] },
  { id: 'packaging', label: '포장기 근접', target: [packaging.x + 0.7, 0, line('L2').z - 3], distance: 12.5, direction: [-0.42, 0.46, 1] },
  { id: 'input', label: '자재 투입구 근접', target: [line('L2').xStart - 2.5, 0, line('L2').z - 2.5], distance: 13, direction: [-0.4, 0.42, 1] },
  { id: 'output', label: '팔레트 적재기 근접', target: [line('L2').xEnd + 1.5, 0, line('L2').z - 3], distance: 13, direction: [0.35, 0.44, 1] },
  { id: 'dock', label: '출하 도크 근접', target: [factoryLayout.shipping.dockX + 1, 0, 13], distance: 19, direction: [-0.75, 0.42, 0.8] },
]

/** 기본 시점의 카메라 방향(시점 중심 → 카메라) */
const VIEW_DIRECTION = new Vector3(14, 80, 84).normalize()

export function areaCamera(area: Area): { position: Vector3; target: Vector3 } {
  const target = new Vector3(...area.target)
  const direction = area.direction ? new Vector3(...area.direction).normalize() : VIEW_DIRECTION
  return { target, position: target.clone().addScaledVector(direction, area.distance) }
}
