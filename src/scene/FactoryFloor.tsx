import { useMemo } from 'react'
import type { Vec2 } from '../domain/types'
import { simulation } from '../runtime'
import { Building } from './Building'
import { ChargingBays } from './ChargingBays'
import { FloorPaint } from './FloorPaint'
import { COLORS } from './theme'

const LANE_WIDTH = 1.7

/** 닫힌 경로를 법선 방향으로 offset만큼 옮긴 경로 */
function offsetPath(points: Vec2[], offset: number): Vec2[] {
  const n = points.length
  return points.map((p, i) => {
    const prev = points[(i - 1 + n) % n]
    const next = points[(i + 1) % n]
    const dx = next.x - prev.x
    const dz = next.z - prev.z
    const len = Math.hypot(dx, dz) || 1
    return { x: p.x - (dz / len) * offset, z: p.z + (dx / len) * offset }
  })
}

function rect(cx: number, cz: number, w: number, d: number): Vec2[] {
  return [
    { x: cx - w / 2, z: cz - d / 2 },
    { x: cx + w / 2, z: cz - d / 2 },
    { x: cx + w / 2, z: cz + d / 2 },
    { x: cx - w / 2, z: cz + d / 2 },
  ]
}

export function FactoryFloor() {
  const { layout, path } = simulation
  const laneEdges = useMemo(() => [offsetPath(path.points, LANE_WIDTH / 2), offsetPath(path.points, -LANE_WIDTH / 2)], [path])
  const zones = useMemo(
    () => [...layout.lines.map((line) => rect((line.xStart + line.xEnd) / 2, line.z, line.xEnd - line.xStart + 4, 7.2)), rect(33.5, 11.75, 9.5, 4.8)],
    [layout],
  )

  return (
    <group>
      <Building />
      {/* AGV 주행로 */}
      <FloorPaint points={path.points} color={COLORS.lane} width={LANE_WIDTH} opacity={0.55} y={0.008} />
      {laneEdges.map((pts, i) => (
        <FloorPaint key={i} points={pts} color={COLORS.marking} />
      ))}
      {/* 작업 구역 표시 */}
      {zones.map((pts, i) => (
        <FloorPaint key={i} points={pts} color={COLORS.marking} />
      ))}
      <ChargingBays />
    </group>
  )
}
