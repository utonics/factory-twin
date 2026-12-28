import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import type { Group, MeshStandardMaterial, Object3D } from 'three'
import type { AgvStatus } from '../domain/types'
import { simulation } from '../runtime'
import { matchesAgvFilter } from '../store/filters'
import { useFactoryStore } from '../store/useFactoryStore'
import { Dimmable } from './Dimmable'
import { AGV_DECK_Y, AGV_LIFT_STROKE, liftAmount } from './agvVisual'
import { HitBox } from './HitBox'
import { instantiateModel } from './model'
import { Selectable } from './Selectable'
import { AGV_STATUS_COLOR } from './theme'

// 모델은 blender/agv.py가 생성한다. 움직이는 부품은 노드 이름으로 찾는다.
const MODEL_URL = '/models/agv.glb'
const WHEEL_RADIUS = 0.075
const BEACON_COLOR = '#ffa012'

useGLTF.preload(MODEL_URL, false)

function createAgv(source: Object3D) {
  const model = instantiateModel(source, ['LightMat'])
  const beacon = model.ownMaterial<MeshStandardMaterial>('Beacon')
  beacon.color.set(BEACON_COLOR)
  beacon.emissive.set(BEACON_COLOR)
  return {
    root: model.root,
    dispose: model.dispose,
    deck: model.node('Deck'),
    wheels: model.node('Wheels'),
    led: model.ownMaterial<MeshStandardMaterial>('Led'),
    lamp: model.ownMaterial<MeshStandardMaterial>('Lamp'),
    beacon,
  }
}

function AgvModel({ index }: { index: number }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => createAgv(scene), [scene])
  useEffect(() => () => model.dispose(), [model])
  const body = useRef<Group>(null)
  const ledStatus = useRef<AgvStatus | null>(null)

  useFrame(({ clock }) => {
    const agv = simulation.state.agvs[index]
    const pose = simulation.agvPose(agv)
    if (body.current) {
      const { position, rotation } = body.current
      model.wheels.rotation.z -= Math.hypot(pose.x - position.x, pose.z - position.z) / WHEEL_RADIUS
      position.set(pose.x, 0, pose.z)
      rotation.y = -pose.heading
    }
    model.deck.position.y = AGV_DECK_Y + liftAmount(agv) * AGV_LIFT_STROKE

    const driving = agv.status === 'moving' || agv.status === 'queued'
    model.lamp.emissiveIntensity = driving ? 5 : 0.4
    // 주행 중에는 경광등이 깜빡인다(차량마다 박자가 다르다)
    model.beacon.emissiveIntensity = driving && Math.sin(clock.elapsedTime * 9 + index * 1.7) > 0 ? 4 : 0.15
    if (ledStatus.current !== agv.status) {
      ledStatus.current = agv.status
      model.led.color.set(AGV_STATUS_COLOR[agv.status])
      model.led.emissive.set(AGV_STATUS_COLOR[agv.status])
      model.led.emissiveIntensity = 2.4
    }
  })

  const id = simulation.state.agvs[index].id
  const isDimmed = () => {
    const { listTab, agvFilter } = useFactoryStore.getState()
    return listTab === 'agvs' && !matchesAgvFilter(simulation.state.agvs[index].status, agvFilter)
  }
  return (
    <group ref={body}>
      <Selectable id={id}>
        <Dimmable isDimmed={isDimmed}>
          <primitive object={model.root} />
          <HitBox position={[0, 0.26, 0]} size={[1.8, 0.52, 1.24]} />
        </Dimmable>
      </Selectable>
    </group>
  )
}

export function Agvs() {
  return (
    <>
      {simulation.state.agvs.map((agv, i) => (
        <AgvModel key={agv.id} index={i} />
      ))}
    </>
  )
}
