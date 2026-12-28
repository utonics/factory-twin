import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import { CylinderGeometry, Object3D, type BufferGeometry, type InstancedMesh } from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import type { ItemStage, LineSpec } from '../domain/types'
import { simulation } from '../runtime'
import { CARTON_HEIGHT, useCarton } from './carton'
import { REJECT_BIN_OFFSET, REJECT_SLIDE_TIME } from './stations/InspectionStation'
import { BELT_Y, COLORS } from './theme'

const CAPACITY = 160

interface Visual {
  key: string
  stages: ItemStage[]
  height: number
  /** 생략하면 박스 모델의 재질을 쓴다 */
  color?: string
  geometry: BufferGeometry
}

/** 컨베이어 위 제품. 공정 단계마다 형상이 바뀌며, 단계별로 InstancedMesh 하나씩 그린다. */
export function Products() {
  const carton = useCarton()
  const visuals = useMemo<Visual[]>(
    () => [
      { key: 'raw', stages: ['raw'], height: 0.36, color: COLORS.rawPart, geometry: new RoundedBoxGeometry(0.62, 0.36, 0.62, 3, 0.035) },
      { key: 'machined', stages: ['machined'], height: 0.46, color: COLORS.machined, geometry: new CylinderGeometry(0.3, 0.3, 0.46, 48) },
      { key: 'welded', stages: ['welded', 'inspected'], height: 0.5, color: COLORS.welded, geometry: new CylinderGeometry(0.3, 0.34, 0.5, 48) },
      { key: 'packed', stages: ['packed'], height: CARTON_HEIGHT, geometry: carton.geometry },
    ],
    [carton.geometry],
  )
  useEffect(() => () => visuals.forEach((v) => v.geometry.dispose()), [visuals])
  // 단계 → 형상 인덱스, 형상별 개수(프레임마다 재사용)
  const visualOf = useMemo(() => {
    const map = {} as Record<ItemStage, number>
    visuals.forEach((v, i) => v.stages.forEach((stage) => (map[stage] = i)))
    return map
  }, [visuals])
  const counts = useMemo(() => visuals.map(() => 0), [visuals])
  const meshes = useRef<(InstancedMesh | null)[]>([])
  const dummy = useMemo(() => new Object3D(), [])
  const lineById = useMemo(() => {
    const map: Record<string, LineSpec> = {}
    for (const line of simulation.layout.lines) map[line.id] = line
    return map
  }, [])
  const rejectXByLine = useMemo(() => {
    const map: Record<string, number> = {}
    for (const line of simulation.layout.lines) {
      const vis = line.stations.find((s) => s.kind === 'inspection')
      if (vis) map[line.id] = vis.x + REJECT_BIN_OFFSET.x
    }
    return map
  }, [])

  useFrame(() => {
    counts.fill(0)
    for (const item of simulation.state.items.values()) {
      const vi = visualOf[item.stage]
      const mesh = meshes.current[vi]
      if (!mesh || counts[vi] >= CAPACITY) continue
      const line = lineById[item.lineId]
      const h = visuals[vi].height
      dummy.rotation.set(0, 0, 0)
      dummy.scale.setScalar(1)
      if (item.location.type === 'reject') {
        // 옆으로 밀려나 배출함에 떨어지는 연출
        const t = item.location.elapsed
        const slide = Math.min(1, t / REJECT_SLIDE_TIME)
        const fall = Math.max(0, t - REJECT_SLIDE_TIME)
        dummy.position.set(
          item.x + (rejectXByLine[item.lineId] - item.x) * slide,
          Math.max(0.42, BELT_Y + h / 2 + 0.1 * Math.sin(slide * Math.PI) - 4.9 * fall * fall),
          line.z + REJECT_BIN_OFFSET.z * slide,
        )
        // 배출대를 벗어날 무렵부터 기운다
        const tilt = Math.max(0, (slide - 0.6) / 0.4)
        dummy.rotation.set(tilt * 0.6, 0, tilt * 0.4)
      } else {
        dummy.position.set(item.x, BELT_Y + h / 2, line.z)
      }
      dummy.updateMatrix()
      mesh.setMatrixAt(counts[vi]++, dummy.matrix)
    }
    visuals.forEach((_, i) => {
      const mesh = meshes.current[i]
      if (!mesh) return
      mesh.count = counts[i]
      mesh.instanceMatrix.needsUpdate = true
    })
  })

  return (
    <>
      {visuals.map((v, i) => (
        <instancedMesh
          key={v.key}
          ref={(m) => {
            meshes.current[i] = m
          }}
          args={[v.geometry, undefined, CAPACITY]}
          castShadow
          frustumCulled={false}
        >
          {v.color ? (
            <meshStandardMaterial color={v.color} metalness={v.key === 'machined' ? 0.6 : 0.1} roughness={0.45} />
          ) : (
            <primitive object={carton.material} attach="material" />
          )}
        </instancedMesh>
      ))}
    </>
  )
}
