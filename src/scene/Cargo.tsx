import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo } from 'react'
import { Object3D, type InstancedMesh, type Material, type Matrix4 } from 'three'
import type { CargoKind } from '../domain/types'
import { simulation } from '../runtime'
import { AGV_DECK_Y, AGV_LIFT_STROKE, displayedCargo, isAgvDimmed, liftAmount } from './agvVisual'
import { CARTON_HEIGHT, CARTON_WIDTH, useCarton } from './carton'
import { BOX_SIZE as BOX, PALLET_HEIGHT, palletSlot, useCargoModel } from './cargoModel'
import { DIM_OPACITY } from './Dimmable'
import { dockLoading, LIFT_X, TRUCK_BED_Y, truckSlotX } from './dockVisual'
import { boxPose, PALLET_X, placement } from './palletizerVisual'

const PALLET_CAPACITY = 64
const BOX_CAPACITY = PALLET_CAPACITY * 8
const AGV_COUNT = simulation.state.agvs.length

interface PalletInstance {
  x: number
  y: number
  z: number
  rotY: number
  units: number
  kind: CargoKind
  /** 상태 필터로 흐려진 AGV에 실린 화물 */
  dimmed: boolean
}

/**
 * 시뮬레이션 상태에서 화면에 놓일 팔레트(투입·배출 버퍼, AGV 적재물, 출하 적치장)를 계산.
 * 매 프레임 호출되므로 객체를 새로 만들지 않고 pool을 재사용하며, 채운 개수를 돌려준다.
 */
function collectPallets(pool: PalletInstance[]): number {
  let count = 0
  const { state, layout } = simulation
  const push = (x: number, z: number, units: number, kind: CargoKind, y = 0, rotY = 0, dimmed = false) => {
    const p = pool[count] ?? (pool[count] = { x: 0, y: 0, z: 0, rotY: 0, units: 0, kind, dimmed })
    p.x = x
    p.y = y
    p.z = z
    p.rotY = rotY
    p.units = units
    p.kind = kind
    p.dimmed = dimmed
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
    push(pose.x, pose.z, 8, kind, AGV_DECK_Y + liftAmount(agv) * AGV_LIFT_STROKE, -pose.heading, isAgvDimmed(agv))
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

/** 같은 형상·재질로 그리는 화물 묶음. 매 프레임 비우고 다시 채운다 */
class Batch {
  mesh: InstancedMesh | null = null
  private count = 0
  add(matrix: Matrix4): void {
    if (this.mesh && this.count < this.mesh.instanceMatrix.count) this.mesh.setMatrixAt(this.count++, matrix)
  }
  flush(): void {
    if (!this.mesh) return
    this.mesh.count = this.count
    this.mesh.instanceMatrix.needsUpdate = true
    this.count = 0
  }
}

const createBatches = () => ({ pallet: new Batch(), raw: new Batch(), finished: new Batch() })

function useDimmedMaterial(source: Material): Material {
  const material = useMemo(() => {
    const m = source.clone()
    m.transparent = true
    m.depthWrite = false
    m.opacity *= DIM_OPACITY
    return m
  }, [source])
  useEffect(() => () => material.dispose(), [material])
  return material
}

export function Cargo() {
  const carton = useCarton()
  const cargo = useCargoModel()
  const dimmedCarton = useDimmedMaterial(carton.material)
  const dimmedCargo = useDimmedMaterial(cargo.material)
  const normal = useMemo(createBatches, [])
  const dimmed = useMemo(createBatches, [])
  const dummy = useMemo(() => new Object3D(), [])
  const pool = useMemo<PalletInstance[]>(() => [], [])

  useFrame(() => {
    const count = Math.min(collectPallets(pool), PALLET_CAPACITY)
    for (let k = 0; k < count; k++) {
      const pallet = pool[k]
      const batches = pallet.dimmed ? dimmed : normal
      dummy.position.set(pallet.x, pallet.y, pallet.z)
      dummy.rotation.set(0, pallet.rotY, 0)
      dummy.scale.setScalar(1)
      dummy.updateMatrix()
      batches.pallet.add(dummy.matrix)
      const cos = Math.cos(pallet.rotY)
      const sin = Math.sin(pallet.rotY)
      const finished = pallet.kind === 'finished'
      if (finished) dummy.scale.set(BOX / CARTON_WIDTH, BOX / CARTON_HEIGHT, BOX / CARTON_WIDTH)
      for (let u = 0; u < pallet.units; u++) {
        const { layer, x: lx, z: lz } = palletSlot(u)
        // 포장 박스는 원점이 중심, 원자재 상자는 바닥이다
        const y = pallet.y + PALLET_HEIGHT + layer * BOX + (finished ? BOX / 2 : 0)
        dummy.position.set(pallet.x + lx * cos + lz * sin, y, pallet.z - lx * sin + lz * cos)
        dummy.updateMatrix()
        batches[pallet.kind].add(dummy.matrix)
      }
    }
    // 적재기가 들고 있는 박스
    dummy.rotation.set(0, 0, 0)
    for (const spec of simulation.layout.lines) {
      const placing = placement(simulation.state.lines[spec.id])
      if (!placing) continue
      const box = boxPose(placing)
      dummy.position.set(spec.xEnd + box.x, box.top - box.height / 2, spec.z + box.z)
      dummy.scale.set(box.width / CARTON_WIDTH, box.height / CARTON_HEIGHT, box.width / CARTON_WIDTH)
      dummy.updateMatrix()
      normal.finished.add(dummy.matrix)
    }
    for (const batches of [normal, dimmed]) {
      batches.pallet.flush()
      batches.raw.flush()
      batches.finished.flush()
    }
  })

  const boxes = AGV_COUNT * 8
  return (
    <>
      <instancedMesh ref={(m) => void (normal.pallet.mesh = m)} args={[cargo.pallet, cargo.material, PALLET_CAPACITY]} {...FLAGS} />
      <instancedMesh ref={(m) => void (normal.raw.mesh = m)} args={[cargo.tote, cargo.material, BOX_CAPACITY]} {...FLAGS} />
      <instancedMesh ref={(m) => void (normal.finished.mesh = m)} args={[carton.geometry, carton.material, BOX_CAPACITY]} {...FLAGS} />
      {/* 흐린 화물은 평소 개수가 0이지만 늘 장면에 두어, 필터를 처음 켤 때 셰이더 준비로 끊기지 않게 한다 */}
      <instancedMesh ref={(m) => void (dimmed.pallet.mesh = m)} args={[cargo.pallet, dimmedCargo, AGV_COUNT]} {...FLAGS} />
      <instancedMesh ref={(m) => void (dimmed.raw.mesh = m)} args={[cargo.tote, dimmedCargo, boxes]} {...FLAGS} />
      <instancedMesh ref={(m) => void (dimmed.finished.mesh = m)} args={[carton.geometry, dimmedCarton, boxes]} {...FLAGS} />
    </>
  )
}

const FLAGS = { castShadow: true, receiveShadow: true, frustumCulled: false }
