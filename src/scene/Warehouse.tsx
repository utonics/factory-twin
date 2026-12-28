import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useLayoutEffect, useMemo, useRef } from 'react'
import { Object3D, type InstancedMesh, type Mesh } from 'three'
import { simulation } from '../runtime'
import { createRng } from '../sim/random'
import { PALLET_HEIGHT, useCargoModel } from './cargoModel'
import { Selectable } from './Selectable'
import { StaticInstances, type InstanceTransform } from './StaticInstances'
import { COLORS } from './theme'

// 모델은 blender/rack.py가 생성한다(노드별로 인스턴싱)
const MODEL_URL = '/models/rack.glb'
const ROW_XS = [-40.5, -36, -31.5]
const BAY = 2.4
const LEVELS = [0.15, 1.75, 3.35]
/** 앞뒤 기둥 간격(모델과 같다) */
const DEPTH = 1.0

useGLTF.preload(MODEL_URL, false)

interface RackParts {
  uprights: InstanceTransform[]
  beams: InstanceTransform[]
  /** 통로 끝 기둥 보호대 */
  guards: InstanceTransform[]
  loads: [number, number, number][]
}

function buildRacks(): RackParts {
  const { minZ, maxZ } = simulation.layout.warehouse
  const rng = createRng(4242)
  const bays = Math.floor((maxZ - minZ) / BAY)
  const parts: RackParts = { uprights: [], beams: [], guards: [], loads: [] }
  const z0 = minZ + ((maxZ - minZ) - bays * BAY) / 2
  for (const x of ROW_XS) {
    for (let b = 0; b <= bays; b++) {
      const z = z0 + b * BAY
      parts.uprights.push({ position: [x, 0, z] })
    }
    for (const side of [-1, 1]) parts.guards.push({ position: [x + (side * DEPTH) / 2, 0, z0 - 0.02] })
    for (const y of LEVELS) {
      for (let b = 0; b < bays; b++) {
        const z = z0 + b * BAY + BAY / 2
        for (const side of [-1, 1]) parts.beams.push({ position: [x + side * (DEPTH / 2), y + 0.1, z] })
        parts.loads.push([x, y + 0.1, z])
      }
    }
  }
  // 재고가 줄 때 빈 칸이 흩어져 보이도록 적재 순서를 섞는다(앞에서부터 재고 수만큼 표시)
  for (let i = parts.loads.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1))
    ;[parts.loads[i], parts.loads[j]] = [parts.loads[j], parts.loads[i]]
  }
  return parts
}

function RackPart({ name, instances, castShadow = false }: { name: string; instances: InstanceTransform[]; castShadow?: boolean }) {
  const { nodes } = useGLTF(MODEL_URL, false)
  const source = nodes[name] as Mesh
  return (
    <StaticInstances instances={instances} castShadow={castShadow} receiveShadow>
      <primitive object={source.geometry} attach="geometry" />
      <primitive object={source.material} attach="material" />
    </StaticInstances>
  )
}

/** 자재창고 랙(인스턴싱). 랙에 보이는 팔레트 수가 실제 원자재 재고를 따라간다. */
export function Warehouse() {
  const cargo = useCargoModel()
  const parts = useMemo(buildRacks, [])
  const pallets = useRef<InstancedMesh>(null)
  const loads = useRef<InstancedMesh>(null)

  useFrame(() => {
    const { stock } = simulation.state.warehouse
    const visible = Math.min(parts.loads.length, Math.round((stock / simulation.layout.warehouse.capacity) * parts.loads.length))
    if (pallets.current) pallets.current.count = visible
    if (loads.current) loads.current.count = visible
  })

  useLayoutEffect(() => {
    const dummy = new Object3D()
    parts.loads.forEach(([x, y, z], i) => {
      dummy.position.set(x, y, z)
      dummy.updateMatrix()
      pallets.current!.setMatrixAt(i, dummy.matrix)
      dummy.position.set(x, y + PALLET_HEIGHT, z)
      dummy.updateMatrix()
      loads.current!.setMatrixAt(i, dummy.matrix)
    })
    for (const mesh of [pallets.current!, loads.current!]) mesh.instanceMatrix.needsUpdate = true
  }, [parts])

  const { pickup } = simulation.layout.warehouse
  return (
    <Selectable id="WH">
      <RackPart name="Upright" instances={parts.uprights} castShadow />
      <RackPart name="Beam" instances={parts.beams} castShadow />
      <RackPart name="Guard" instances={parts.guards} />
      <instancedMesh ref={pallets} args={[cargo.pallet, cargo.material, parts.loads.length]} castShadow receiveShadow />
      <instancedMesh ref={loads} args={[cargo.toteStack, cargo.material, parts.loads.length]} castShadow receiveShadow />
      {/* 출고장 바닥 표시 */}
      <mesh position={[pickup.x, 0.02, pickup.z]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.8, 1.8]} />
        <meshStandardMaterial color={COLORS.primary} transparent opacity={0.18} />
      </mesh>
    </Selectable>
  )
}
