import { useFrame } from '@react-three/fiber'
import { useMemo, useRef } from 'react'
import { Object3D, type InstancedMesh } from 'three'
import type { CargoKind } from '../domain/types'
import { simulation } from '../runtime'
import { AGV_DECK_Y, AGV_LIFT_STROKE, displayedCargo, liftAmount } from './agvVisual'
import { CARTON_HEIGHT, CARTON_WIDTH, useCarton } from './carton'
import { BOX_SIZE as BOX, PALLET_HEIGHT, palletSlot, useCargoModel } from './cargoModel'
import { dockLoading, LIFT_X, TRUCK_BED_Y, truckSlotX } from './dockVisual'
import { boxPose, PALLET_X, placement } from './palletizerVisual'

const PALLET_CAPACITY = 64
const BOX_CAPACITY = PALLET_CAPACITY * 8

interface PalletInstance {
  x: number
  y: number
  z: number
  rotY: number
  units: number
  kind: CargoKind
}

/**
 * 시뮬레이션 상태에서 화면에 놓일 팔레트(투입·배출 버퍼, AGV 적재물, 출하 적치장)를 계산.
 * 매 프레임 호출되므로 객체를 새로 만들지 않고 pool을 재사용하며, 채운 개수를 돌려준다.
 */
function collectPallets(pool: PalletInstance[]): number {
  let count = 0
  const { state, layout } = simulation
  const push = (x: number, z: number, units: number, kind: CargoKind, y = 0, rotY = 0) => {
    const p = pool[count] ?? (pool[count] = { x: 0, y: 0, z: 0, rotY: 0, units: 0, kind })
    p.x = x
    p.y = y
    p.z = z
    p.rotY = rotY
    p.units = units
    p.kind = kind
    count++
  }

  for (const spec of layout.lines) {
    const line = state.lines[spec.id]
    const inX = spec.xStart - 2.2
    // 투입 버퍼: 팔레트 단위로 나눠 3칸에 적치
    let remaining = line.inputUnits
    for (let slot = 0; remaining > 0; slot++) {
      const units = Math.min(spec.palletSize, remaining)
      push(inX, spec.z + (slot - 1) * 1.25, units, 'raw')
      remaining -= units
    }
    // 적재기가 옮기는 중인 박스는 빼고 그린다. 마지막 박스면 완성 팔레트로 넘기는 것도 미룬다
    const placing = placement(line)
    const promoted = placing !== null && line.palletFill === 0
    push(spec.xEnd + PALLET_X, spec.z, placing ? placing.slot : line.palletFill, 'finished')
    const ready = Math.max(0, line.readyPallets - (promoted ? 1 : 0))
    for (let i = 0; i < ready; i++) push(spec.xEnd + 3.3, spec.z + (i === 0 ? -0.95 : 0.95), spec.palletSize, 'finished')
  }

  const pickup = layout.warehouse.pickup
  push(pickup.x, pickup.z, 8, 'raw')

  for (const agv of state.agvs) {
    const kind = displayedCargo(agv)
    if (!kind) continue
    const pose = simulation.agvPose(agv)
    push(pose.x, pose.z, 8, kind, AGV_DECK_Y + liftAmount(agv) * AGV_LIFT_STROKE, -pose.heading)
  }

  const { stagingOrigin, dockX, docks } = layout.shipping
  // 리프트에 오른 팔레트는 적치장에서 빼고, 접안했거나 떠나는 트럭 안에는 실린 만큼 그린다
  let lifting = 0
  docks.forEach((dock, i) => {
    const truck = state.shipping.trucks[i]
    const { height, pallet } = dockLoading(truck, state.shipping.staged - lifting)
    if (pallet !== null) {
      lifting++
      const from = dockX + LIFT_X
      push(from + (truckSlotX(truck.x, truck.load) - from) * pallet, dock.z, 8, 'finished', height)
    }
    if (truck.status === 'docked' || truck.status === 'departing') for (let k = 0; k < truck.load; k++) push(truckSlotX(truck.x, k), dock.z, 8, 'finished', TRUCK_BED_Y)
  })
  for (let i = 0; i < state.shipping.staged - lifting; i++) {
    push(stagingOrigin.x + (i % 5) * 1.5, stagingOrigin.z + Math.floor(i / 5) * 1.5, 8, 'finished')
  }
  return count
}

export function Cargo() {
  const carton = useCarton()
  const cargo = useCargoModel()
  const pallets = useRef<InstancedMesh>(null)
  const rawBoxes = useRef<InstancedMesh>(null)
  const finishedBoxes = useRef<InstancedMesh>(null)
  const dummy = useMemo(() => new Object3D(), [])
  const pool = useMemo<PalletInstance[]>(() => [], [])

  useFrame(() => {
    if (!pallets.current || !rawBoxes.current || !finishedBoxes.current) return
    const count = Math.min(collectPallets(pool), PALLET_CAPACITY)
    let p = 0
    let raw = 0
    let fin = 0
    for (let k = 0; k < count; k++) {
      const pallet = pool[k]
      dummy.position.set(pallet.x, pallet.y, pallet.z)
      dummy.rotation.set(0, pallet.rotY, 0)
      dummy.updateMatrix()
      pallets.current.setMatrixAt(p++, dummy.matrix)
      const cos = Math.cos(pallet.rotY)
      const sin = Math.sin(pallet.rotY)
      for (let u = 0; u < pallet.units; u++) {
        const { layer, x: lx, z: lz } = palletSlot(u)
        const finished = pallet.kind === 'finished'
        // 포장 박스는 원점이 중심, 원자재 상자는 바닥이다
        const y = pallet.y + PALLET_HEIGHT + layer * BOX + (finished ? BOX / 2 : 0)
        dummy.position.set(pallet.x + lx * cos + lz * sin, y, pallet.z - lx * sin + lz * cos)
        if (finished) dummy.scale.set(BOX / CARTON_WIDTH, BOX / CARTON_HEIGHT, BOX / CARTON_WIDTH)
        dummy.updateMatrix()
        dummy.scale.setScalar(1)
        if (!finished && raw < BOX_CAPACITY) rawBoxes.current.setMatrixAt(raw++, dummy.matrix)
        if (finished && fin < BOX_CAPACITY) finishedBoxes.current.setMatrixAt(fin++, dummy.matrix)
      }
    }
    // 적재기가 들고 있는 박스
    dummy.rotation.set(0, 0, 0)
    for (const spec of simulation.layout.lines) {
      const placing = placement(simulation.state.lines[spec.id])
      if (!placing || fin >= BOX_CAPACITY) continue
      const box = boxPose(placing)
      dummy.position.set(spec.xEnd + box.x, box.top - box.height / 2, spec.z + box.z)
      dummy.scale.set(box.width / CARTON_WIDTH, box.height / CARTON_HEIGHT, box.width / CARTON_WIDTH)
      dummy.updateMatrix()
      finishedBoxes.current.setMatrixAt(fin++, dummy.matrix)
    }
    dummy.scale.setScalar(1)
    pallets.current.count = p
    rawBoxes.current.count = raw
    finishedBoxes.current.count = fin
    pallets.current.instanceMatrix.needsUpdate = true
    rawBoxes.current.instanceMatrix.needsUpdate = true
    finishedBoxes.current.instanceMatrix.needsUpdate = true
  })

  return (
    <>
      <instancedMesh ref={pallets} args={[cargo.pallet, cargo.material, PALLET_CAPACITY]} castShadow receiveShadow frustumCulled={false} />
      <instancedMesh ref={rawBoxes} args={[cargo.tote, cargo.material, BOX_CAPACITY]} castShadow receiveShadow frustumCulled={false} />
      <instancedMesh ref={finishedBoxes} args={[carton.geometry, carton.material, BOX_CAPACITY]} castShadow receiveShadow frustumCulled={false} />
    </>
  )
}
