import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import type { Group, MeshStandardMaterial, Object3D } from 'three'
import type { DockSpec } from '../domain/types'
import { simulation } from '../runtime'
import { TRUCK_LENGTH } from '../sim/geometry'
import { dockLoading, LIFT_X } from './dockVisual'
import { HitBox } from './HitBox'
import { instantiateModel } from './model'
import { Selectable } from './Selectable'
import { COLORS } from './theme'

// 모델은 blender/dock.py, blender/truck.py가 생성한다. 움직이는 부품은 노드 이름으로 찾는다.
const DOCK_URL = '/models/dock.glb'
const TRUCK_URL = '/models/truck.glb'
const WHEEL_RADIUS = 0.48
/** 리프트 X자 링크의 길이와 아래쪽 축 높이, 상판에서 위쪽 축까지 거리 */
const ARM = 2
const ARM_BASE_Y = 0.12
const ARM_TOP_GAP = 0.08
/** 말아 올린 셔터가 남는 비율 */
const SHUTTER_OPEN = 0.04

useGLTF.preload(DOCK_URL, false)
useGLTF.preload(TRUCK_URL, false)

function createDock(source: Object3D, index: number) {
  const model = instantiateModel(source, ['LightMat'])
  model.node('Num1').visible = index === 0
  model.node('Num2').visible = index === 1
  return {
    root: model.root,
    dispose: model.dispose,
    door: model.node('Door'),
    lift: model.node('LiftTop'),
    armA: model.node('ArmA'),
    armB: model.node('ArmB'),
    signal: model.ownMaterial<MeshStandardMaterial>('Signal'),
  }
}

function createTruck(source: Object3D) {
  const model = instantiateModel(source, ['LightMat'])
  return {
    root: model.root,
    dispose: model.dispose,
    axles: [1, 2, 3, 4, 5].map((n) => model.node(`Axle${n}`)),
    rearDoor: model.node('RearDoor'),
    lamp: model.ownMaterial<MeshStandardMaterial>('Lamp'),
  }
}

/** 도크 1개와 그 도크를 오가는 트럭. 선택 id는 도크 id */
function Dock({ dock, index }: { dock: DockSpec; index: number }) {
  const dockSource = useGLTF(DOCK_URL, false).scene
  const truckSource = useGLTF(TRUCK_URL, false).scene
  const gate = useMemo(() => createDock(dockSource, index), [dockSource, index])
  const truck = useMemo(() => createTruck(truckSource), [truckSource])
  useEffect(() => () => gate.dispose(), [gate])
  useEffect(() => () => truck.dispose(), [truck])

  const truckGroup = useRef<Group>(null)
  const truckHit = useRef<Group>(null)
  const shown = useRef<boolean | null>(null)
  const { dockX } = simulation.layout.shipping

  useFrame((_, delta) => {
    const { trucks, staged } = simulation.state.shipping
    const t = trucks[index]
    const visible = t.status !== 'away'
    const docked = t.status === 'docked'
    if (truckGroup.current) {
      const { position } = truckGroup.current
      // 앞으로(+x) 갈 때 바퀴는 z축 음의 방향으로 돈다
      const turn = (t.x - position.x) / WHEEL_RADIUS
      for (const axle of truck.axles) axle.rotation.z -= turn
      position.x = t.x
      if (shown.current !== visible) {
        shown.current = visible
        truckGroup.current.visible = visible
        // 숨긴 객체도 레이캐스트에 걸리므로, 트럭이 없을 때는 클릭 판정에서 제외
        truckHit.current?.traverse((obj) => {
          obj.raycast = visible ? Object.getPrototypeOf(obj).raycast : () => {}
        })
      }
    }
    truck.lamp.emissiveIntensity = visible && !docked ? 5 : 0.3

    // 접안하면 도크 문과 트럭 뒷문이 말려 올라간다
    const k = Math.min(1, delta * 3)
    const shutter = docked ? SHUTTER_OPEN : 1
    gate.door.scale.y += (shutter - gate.door.scale.y) * k
    truck.rearDoor.scale.y += (shutter - truck.rearDoor.scale.y) * k

    const { height } = dockLoading(t, staged)
    const rise = height - ARM_TOP_GAP - ARM_BASE_Y
    const angle = Math.asin(rise / ARM)
    gate.lift.position.y = height
    for (const [arm, dir] of [
      [gate.armA, 1],
      [gate.armB, -1],
    ] as const) {
      arm.position.set(LIFT_X - ARM / 2 + (ARM / 2) * Math.cos(angle), ARM_BASE_Y + rise / 2, 0)
      arm.rotation.z = dir * angle
    }

    const color = docked ? COLORS.ok : COLORS.ng
    gate.signal.color.set(color)
    gate.signal.emissive.set(color)
    gate.signal.emissiveIntensity = 2.2
  })

  return (
    <Selectable id={dock.id}>
      <group position={[dockX, 0, dock.z]}>
        <primitive object={gate.root} />
        <HitBox position={[0, 2.5, 0]} size={[0.6, 5, 5.1]} />
        <HitBox position={[LIFT_X, 0.6, 0]} size={[2.4, 1.2, 2.3]} />
      </group>
      <group ref={truckGroup} position={[0, 0, dock.z]}>
        <primitive object={truck.root} />
        <group ref={truckHit}>
          <HitBox position={[0, 2, 0]} size={[TRUCK_LENGTH, 4, 2.6]} />
        </group>
      </group>
    </Selectable>
  )
}

export function ShippingDock() {
  const { stagingOrigin, docks } = simulation.layout.shipping
  return (
    <group>
      {/* 적치장 바닥 */}
      <mesh position={[stagingOrigin.x + 3, 0.015, stagingOrigin.z + 0.75]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[8, 3.6]} />
        <meshStandardMaterial color={COLORS.primary} transparent opacity={0.1} />
      </mesh>
      {docks.map((dock, i) => (
        <Dock key={dock.id} dock={dock} index={i} />
      ))}
    </group>
  )
}
