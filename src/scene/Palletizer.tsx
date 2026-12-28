import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo } from 'react'
import type { LineSpec } from '../domain/types'
import { simulation } from '../runtime'
import { instantiateModel } from './model'
import { gripperPose, placement, TRAVEL_Y } from './palletizerVisual'

// 모델은 blender/palletizer.py가 생성한다. 원점은 컨베이어 끝이다.
const MODEL_URL = '/models/palletizer.glb'

useGLTF.preload(MODEL_URL, false)

/** 라인 끝에서 완제품 박스를 집어 팔레트에 쌓는 겐트리 로봇 */
export function Palletizer({ line }: { line: LineSpec }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => {
    const m = instantiateModel(scene)
    return { root: m.root, dispose: m.dispose, bridge: m.node('Bridge'), carriage: m.node('Carriage'), mast: m.node('Mast') }
  }, [scene])
  useEffect(() => () => model.dispose(), [model])

  useFrame((_, delta) => {
    const { bridge, carriage, mast } = model
    const active = placement(simulation.state.lines[line.id])
    if (active) {
      const { x, y, z } = gripperPose(active)
      mast.position.set(x, y, z)
    } else {
      // 다음 박스를 집을 자리로 돌아간다
      const k = Math.min(1, delta * 4)
      mast.position.x -= mast.position.x * k
      mast.position.z -= mast.position.z * k
      mast.position.y += (TRAVEL_Y - mast.position.y) * k
    }
    bridge.position.x = mast.position.x
    carriage.position.x = mast.position.x
    carriage.position.z = mast.position.z
  })

  return <primitive object={model.root} position={[line.xEnd, 0, 0]} />
}
