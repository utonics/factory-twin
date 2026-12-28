import type { LineSpec, StationKind, StationSpec } from '../domain/types'
import { simulation } from '../runtime'
import { matchesStationFilter } from '../store/filters'
import { useFactoryStore } from '../store/useFactoryStore'
import { Conveyor } from './Conveyor'
import { Dimmable } from './Dimmable'
import { COLORS } from './theme'
import { Selectable } from './Selectable'
import { CncMachine } from './stations/CncMachine'
import { InspectionStation } from './stations/InspectionStation'
import { PackagingMachine } from './stations/PackagingMachine'
import { RobotCell } from './stations/RobotCell'
import { StackLight } from './stations/StackLight'

/** 표시등 위치. 지붕이 있는 설비는 지붕 위에 짧은 기둥(mast)으로 세운다 */
const STATION_LIGHT: Record<StationKind, { position: [number, number, number]; mast?: number }> = {
  cnc: { position: [1.3, 0.95, -0.3], mast: 0.26 },
  robot: { position: [1.3, 0, -1.15] },
  inspection: { position: [0.72, 0.8, -0.3], mast: 0.26 },
  packaging: { position: [1.25, 1.19, 0.06], mast: 0.26 },
}

function StationModel({ spec }: { spec: StationSpec }) {
  switch (spec.kind) {
    case 'cnc':
      return <CncMachine spec={spec} />
    case 'robot':
      return <RobotCell spec={spec} />
    case 'inspection':
      return <InspectionStation spec={spec} />
    case 'packaging':
      return <PackagingMachine spec={spec} />
  }
}

/** 설비 목록 탭에서 상태 필터를 걸었을 때만 나머지 설비를 흐리게 */
function isStationDimmed(stationId: string): boolean {
  const { listTab, stationFilter } = useFactoryStore.getState()
  return listTab === 'stations' && !matchesStationFilter(simulation.state.stations[stationId].status, stationFilter)
}

export function ProductionLine({ line }: { line: LineSpec }) {
  return (
    <group position={[0, 0, line.z]}>
      <Conveyor line={line} />
      {line.stations.map((spec) => (
        <Selectable key={spec.id} id={spec.id} position={[spec.x, 0, 0]}>
          <Dimmable isDimmed={() => isStationDimmed(spec.id)}>
            <StationModel spec={spec} />
            <StackLight stationId={spec.id} {...STATION_LIGHT[spec.kind]} />
          </Dimmable>
        </Selectable>
      ))}
      {/* 투입·배출 영역(클릭 시 라인 정보) */}
      <Selectable id={line.id} position={[line.xStart - 2.2, 0, 0]}>
        <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[2.0, 4.0]} />
          <meshStandardMaterial color={COLORS.primary} transparent opacity={0.12} />
        </mesh>
      </Selectable>
      <Selectable id={line.id} position={[line.xEnd + 2.4, 0, 0]}>
        <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[3.4, 3.6]} />
          <meshStandardMaterial color={COLORS.primary} transparent opacity={0.12} />
        </mesh>
      </Selectable>
      {/* 배출단 팔레타이저 프레임 */}
      <group position={[line.xEnd + 1.5, 0, 0]}>
        {[-0.8, 0.8].map((z) => (
          <mesh key={z} position={[0, 1.4, z]} castShadow>
            <boxGeometry args={[0.12, 2.8, 0.12]} />
            <meshStandardMaterial color={COLORS.primary} roughness={0.45} />
          </mesh>
        ))}
        <mesh position={[0, 2.8, 0]} castShadow>
          <boxGeometry args={[0.2, 0.18, 1.8]} />
          <meshStandardMaterial color={COLORS.primary} roughness={0.45} />
        </mesh>
      </group>
    </group>
  )
}
