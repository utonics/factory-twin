import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo } from 'react'
import { Color, type MeshStandardMaterial, type Object3D } from 'three'
import type { StationSpec, StationState } from '../../domain/types'
import { simulation } from '../../runtime'
import { HitBox } from '../HitBox'
import { instantiateModel } from '../model'
import { sceneDelta } from '../theme'
import { createStationScreen, drawProgress, SCREEN_DIM, SCREEN_INK } from './screen'

// 모델은 blender/cnc.py가 생성한다. 움직이는 부품은 노드 이름으로 찾는다.
const MODEL_URL = '/models/cnc.glb'
/** 도어 한 짝이 옆으로 열리는 거리 */
const DOOR_TRAVEL = 0.66
/** 스핀들 하강량(공구 끝이 공작물에 닿는 깊이) */
const CUT_STROKE = 0.17

useGLTF.preload(MODEL_URL, false)

/** 문 열림 정도: 사이클 시작·끝 구간에서 열리고 가공 중에는 닫힌다 */
function doorOpenAmount(status: string, progress: number): number {
  if (status !== 'processing' && status !== 'down') return 1
  if (progress < 0.1) return 1 - progress / 0.1
  if (progress > 0.9) return (progress - 0.9) / 0.1
  return 0
}

/** 조작반 화면: 실제 설비 상태를 그린다(좌표와 G코드는 연출용) */
function drawScreen(ctx: CanvasRenderingContext2D, st: StationState): void {
  const running = st.status === 'processing'
  const cut = running ? st.progress : 0
  ctx.font = '30px monospace'
  const rows = [
    ['X', Math.sin(cut * 40) * 150],
    ['Y', Math.cos(cut * 40) * 120],
    ['Z', running ? -170 : 0],
  ] as const
  rows.forEach(([axis, value], i) => {
    ctx.fillStyle = '#6fd3ff'
    ctx.fillText(axis, 24, 112 + i * 48)
    ctx.fillStyle = SCREEN_INK
    ctx.fillText(value.toFixed(3).padStart(9), 60, 112 + i * 48)
  })
  ctx.fillStyle = SCREEN_DIM
  ctx.font = '22px monospace'
  ctx.fillText('G01 X Y F1200', 292, 108)
  ctx.fillText(running ? 'M03 S8000' : 'M05', 292, 146)
  ctx.fillText('T07', 292, 184)
  drawProgress(ctx, 24, 262, 464, cut)
  ctx.fillStyle = SCREEN_INK
  ctx.font = 'bold 34px sans-serif'
  ctx.fillText(`${Math.round(cut * 100)}%`, 24, 346)
}

function createCnc(source: Object3D) {
  const model = instantiateModel(source, ['ScreenMat'])
  return {
    root: model.root,
    dispose: model.dispose,
    doorL: model.node('DoorL'),
    doorR: model.node('DoorR'),
    spindle: model.node('Spindle'),
    tool: model.node('Tool'),
    light: model.material<MeshStandardMaterial>('Light'),
    screen: model.material<MeshStandardMaterial>('Screen'),
  }
}

const LIGHT_ON = new Color('#eaf3ff')
const LIGHT_DOWN = new Color('#ff5a48')

export function CncMachine({ spec }: { spec: StationSpec }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => createCnc(scene), [scene])
  const screen = useMemo(() => createStationScreen(model.screen, 394, drawScreen), [model])
  const spindleHome = useMemo(() => model.spindle.position.clone(), [model])

  useEffect(() => () => model.dispose(), [model])
  useEffect(() => () => screen.dispose(), [screen])

  useFrame((_, delta) => {
    const st = simulation.state.stations[spec.id]
    const running = st.status === 'processing'
    const open = doorOpenAmount(st.status, st.progress) * DOOR_TRAVEL
    model.doorL.position.x = -open
    model.doorR.position.x = open

    // 가공 구간에서 스핀들이 내려와 좌우로 움직이며 깎는다
    const cutting = running && st.progress > 0.12 && st.progress < 0.88
    const k = Math.min(1, delta * 6)
    const targetY = spindleHome.y - (cutting ? CUT_STROKE : 0)
    const targetX = spindleHome.x + (cutting ? Math.sin(st.progress * 40) * 0.15 : 0)
    model.spindle.position.y += (targetY - model.spindle.position.y) * k
    model.spindle.position.x += (targetX - model.spindle.position.x) * k
    if (running) model.tool.rotation.y += sceneDelta(delta) * 40

    const down = st.status === 'down'
    model.light.emissive.copy(down ? LIGHT_DOWN : LIGHT_ON)
    const intensity = down ? 1.5 : running ? 5 : 2
    model.light.emissiveIntensity += (intensity - model.light.emissiveIntensity) * Math.min(1, delta * 4)

    screen.update(delta, st)
  })

  return (
    <group>
      <primitive object={model.root} />
      <HitBox position={[0, 1.4, 0]} size={[3.1, 2.8, 3]} />
    </group>
  )
}
