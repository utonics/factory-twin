import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import { Color, Vector3, type Mesh } from 'three'
import type { StationSpec } from '../../domain/types'
import { simulation } from '../../runtime'
import { HitBox } from '../HitBox'
import { instantiateModel } from '../model'
import { BELT_Y, smoothstep } from '../theme'
import { WeldEffects, type WeldPoint } from './WeldEffects'

// 모델은 blender/robot.py, blender/weldcell.py가 생성한다.
// 아래 치수는 robot.py의 관절 위치와 같아야 한다.
const ROBOT_URL = '/models/robot.glb'
const CELL_URL = '/models/weldcell.glb'
const SHOULDER_HEIGHT = 1.35
const UPPER_ARM = 1.5
const FOREARM = 1.35
const TOOL = 0.4
/** 용접 높이(벨트 상면 기준). 공작물 윗면 바로 위 */
const WELD_HEIGHT = 0.5

useGLTF.preload(ROBOT_URL, false)
useGLTF.preload(CELL_URL, false)

interface ArmProps {
  stationId: string
  /** 셀 중심 기준 로봇 베이스 위치 */
  base: [number, number]
  /** 휴지 자세의 툴 끝 위치(셀 기준) */
  rest: [number, number, number]
  /** 용접 경로 위상 차 */
  phase: number
  /** 불티 효과와 공유하는 용접점 */
  weld: WeldPoint
}

/** 2링크 역기구학으로 툴 끝을 목표점에 맞추는 6축 로봇 */
function RobotArm({ stationId, base, rest, phase, weld }: ArmProps) {
  const { scene } = useGLTF(ROBOT_URL, false)
  const model = useMemo(() => instantiateModel(scene), [scene])
  useEffect(() => () => model.dispose(), [model])
  const joints = useMemo(() => ({ yaw: model.node('Yaw'), shoulder: model.node('Upper'), elbow: model.node('Fore'), wrist: model.node('Wrist') }), [model])
  const spark = useRef<Mesh>(null)
  const tip = useMemo(() => new Vector3(...rest), [rest])
  const goal = useMemo(() => new Vector3(), [])

  useFrame(({ clock }, delta) => {
    const st = simulation.state.stations[stationId]
    const p = st.progress
    const working = st.status === 'processing'
    const reach = working ? smoothstep(0.02, 0.14, p) * (1 - smoothstep(0.86, 0.98, p)) : 0
    // 두 로봇이 부딪치지 않도록 공작물의 좌우를 나눠 맡는다
    const weldX = Math.sign(base[0]) * (0.17 + 0.09 * Math.sin((p + phase) * Math.PI * 5))
    goal.set(
      rest[0] + (weldX - rest[0]) * reach,
      rest[1] + (BELT_Y + WELD_HEIGHT - rest[1]) * reach,
      rest[2] + (Math.sign(base[1]) * 0.14 - rest[2]) * reach,
    )
    // 고장 시 정지, 그 외에는 부드럽게 추종
    if (st.status !== 'down') tip.lerp(goal, Math.min(1, delta * 8))

    // 역기구학: 툴은 항상 아래를 향하므로 손목점 = 툴 끝 + 툴 길이
    const wx = tip.x - base[0]
    const wz = tip.z - base[1]
    const wy = tip.y + TOOL - SHOULDER_HEIGHT
    const r = Math.hypot(wx, wz)
    const d = Math.min(UPPER_ARM + FOREARM - 0.01, Math.max(0.3, Math.hypot(r, wy)))
    const elbowInner = Math.acos((UPPER_ARM ** 2 + FOREARM ** 2 - d ** 2) / (2 * UPPER_ARM * FOREARM))
    const shoulderAngle = Math.atan2(wy, r) + Math.acos((UPPER_ARM ** 2 + d ** 2 - FOREARM ** 2) / (2 * UPPER_ARM * d))
    const elbowAngle = -(Math.PI - elbowInner)
    joints.yaw.rotation.y = -Math.atan2(wz, wx)
    joints.shoulder.rotation.z = shoulderAngle
    joints.elbow.rotation.z = elbowAngle
    joints.wrist.rotation.z = -Math.PI / 2 - (shoulderAngle + elbowAngle)

    weld.active = working && reach > 0.95
    weld.position.copy(tip)
    if (spark.current) {
      spark.current.visible = weld.active
      spark.current.position.set(wx, tip.y, wz)
      spark.current.scale.setScalar(0.7 + 0.5 * Math.abs(Math.sin(clock.elapsedTime * 47 + phase * 10)))
    }
  })

  return (
    <group position={[base[0], 0, base[1]]}>
      <primitive object={model.root} />
      <mesh ref={spark} visible={false} raycast={() => null}>
        <sphereGeometry args={[0.028, 12, 12]} />
        <meshBasicMaterial color={ARC_COLOR} toneMapped={false} />
      </mesh>
      <HitBox position={[0, 1.2, 0]} size={[1, 2.4, 1]} />
    </group>
  )
}

/** 1을 넘는 밝기라 후처리에서 번진다 */
const ARC_COLOR = new Color(10, 13, 18)
const REST_BACK: [number, number, number] = [-0.9, 2.6, -1.0]
const REST_FRONT: [number, number, number] = [1.0, 2.5, 1.0]

export function RobotCell({ spec }: { spec: StationSpec }) {
  const { scene } = useGLTF(CELL_URL, false)
  const model = useMemo(() => instantiateModel(scene, ['Wire']), [scene])
  useEffect(() => () => model.dispose(), [model])
  const welds = useMemo<WeldPoint[]>(() => [0, 1].map(() => ({ position: new Vector3(), active: false })), [])

  return (
    <group>
      <primitive object={model.root} />
      <RobotArm stationId={spec.id} base={[-0.4, -1.75]} rest={REST_BACK} phase={0} weld={welds[0]} />
      <RobotArm stationId={spec.id} base={[0.5, 1.75]} rest={REST_FRONT} phase={0.35} weld={welds[1]} />
      <WeldEffects welds={welds} />
      <HitBox position={[0, 0.6, 0]} size={[3, 1.2, 1.4]} />
    </group>
  )
}
