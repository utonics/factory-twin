import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo } from 'react'
import type { MeshStandardMaterial } from 'three'
import { simulation } from '../runtime'
import { FloorPaint } from './FloorPaint'
import { instantiateModel } from './model'
import { AGV_STATUS_COLOR, COLORS } from './theme'

// 모델은 blender/charger.py가 생성한다. 원점은 충전 베이 중심이다.
const MODEL_URL = '/models/charger.glb'

useGLTF.preload(MODEL_URL, false)

/** 충전기: 베이에서 AGV가 충전 중이면 상태등이 천천히 숨 쉬듯 켜진다 */
function Charger({ bay }: { bay: number }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => {
    const m = instantiateModel(scene, ['LightMat', 'ScreenMat'])
    return { ...m, led: m.ownMaterial<MeshStandardMaterial>('Led'), screen: m.ownMaterial<MeshStandardMaterial>('Screen') }
  }, [scene])
  useEffect(() => () => model.dispose(), [model])

  useFrame(({ clock }) => {
    const charging = simulation.state.agvs.some((a) => a.bay === bay && a.status === 'charging')
    const color = charging ? AGV_STATUS_COLOR.charging : COLORS.ok
    for (const material of [model.led, model.screen]) {
      material.color.set(color)
      material.emissive.set(color)
    }
    model.led.emissiveIntensity = charging ? 2.2 + 1.4 * Math.sin(clock.elapsedTime * 3) : 0.9
    model.screen.emissiveIntensity = 0.45
  })

  const { charging } = simulation.layout.agv
  return <primitive object={model.root} position={[charging.bays[bay].x, 0, charging.bayZ]} />
}

/** 순환로 밖 충전 베이: 분기 차선 표시, 베이 구획, 충전기 */
export function ChargingBays() {
  const { charging } = simulation.layout.agv
  const lanes = useMemo(
    () =>
      charging.bays.map((bay) => [
        { x: bay.x + charging.halfSpan, z: charging.laneZ },
        { x: bay.x + 0.9, z: charging.bayZ },
        { x: bay.x - 0.9, z: charging.bayZ },
        { x: bay.x - charging.halfSpan, z: charging.laneZ },
      ]),
    [charging],
  )
  const outlines = useMemo(
    () =>
      charging.bays.map(({ x }) => [
        { x: x - 1.1, z: charging.bayZ - 0.8 },
        { x: x + 1.1, z: charging.bayZ - 0.8 },
        { x: x + 1.1, z: charging.bayZ + 0.8 },
        { x: x - 1.1, z: charging.bayZ + 0.8 },
      ]),
    [charging],
  )

  return (
    <group>
      {lanes.map((points, i) => (
        <FloorPaint key={charging.bays[i].id} points={points} color={COLORS.ok} closed={false} opacity={0.75} />
      ))}
      {outlines.map((points, i) => (
        <FloorPaint key={charging.bays[i].id} points={points} color={COLORS.ok} opacity={0.75} />
      ))}
      {charging.bays.map((bay, i) => (
        <Charger key={bay.id} bay={i} />
      ))}
    </group>
  )
}
