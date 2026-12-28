import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import type { Mesh, MeshStandardMaterial, Object3D } from 'three'
import type { StationSpec, StationState } from '../../domain/types'
import { simulation } from '../../runtime'
import { dimFactor } from '../Dimmable'
import { HitBox } from '../HitBox'
import { instantiateModel } from '../model'
import { BELT_Y, COLORS } from '../theme'
import { createStationScreen, drawProgress, SCREEN_DIM, SCREEN_INK } from './screen'

// 모델은 blender/inspection.py가 생성한다. 움직이는 부품은 노드 이름으로 찾는다.
const MODEL_URL = '/models/inspection.glb'
/** 불량품 배출함 위치(설비 기준). Products 레이어와 공유 */
export const REJECT_BIN_OFFSET = { x: 0.2, z: 1.95 }
/** 불량품이 배출함까지 밀려나는 시간(초). Products 레이어와 공유 */
export const REJECT_SLIDE_TIME = 0.6
/** 푸셔 로드가 실린더에서 빠지지 않는 최대 이동 거리 */
const PUSH_STROKE = 0.7
const PUSH_RETURN_TIME = 0.5
const RESULT_FLASH = 1.4

useGLTF.preload(MODEL_URL, false)

/** 푸셔는 제품과 같은 속도로 밀다가 최대 거리에서 멈추고 되돌아온다 */
function pushAmount(st: StationState, since: number): number {
  if (st.lastResult !== 'ng') return 0
  if (since < REJECT_SLIDE_TIME) return Math.min(PUSH_STROKE, (since / REJECT_SLIDE_TIME) * REJECT_BIN_OFFSET.z)
  return PUSH_STROKE * Math.max(0, 1 - (since - REJECT_SLIDE_TIME) / PUSH_RETURN_TIME)
}

/** 검사 화면: 제품 윤곽과 스캔 위치, 직전 판정, 누적 수량 */
function drawScreen(ctx: CanvasRenderingContext2D, st: StationState): void {
  const scanning = st.status === 'processing'
  ctx.strokeStyle = SCREEN_DIM
  ctx.lineWidth = 2
  ctx.strokeRect(20, 76, 250, 200)
  if (st.itemId !== null) {
    ctx.fillStyle = '#5d7488'
    ctx.beginPath()
    ctx.arc(145, 176, 72, 0, Math.PI * 2)
    ctx.fill()
    ctx.strokeStyle = '#6fd3ff'
    ctx.strokeRect(65, 96, 160, 160)
  }
  if (scanning) {
    ctx.fillStyle = '#5fd4ff'
    ctx.fillRect(22 + 244 * (0.5 + 0.5 * Math.sin(st.progress * Math.PI * 4)), 78, 4, 196)
  }
  ctx.fillStyle = SCREEN_DIM
  ctx.font = '22px sans-serif'
  ctx.fillText('직전 판정', 294, 98)
  ctx.fillText('검사', 294, 226)
  ctx.fillText('불량', 294, 264)
  ctx.font = 'bold 64px sans-serif'
  ctx.fillStyle = st.lastResult === 'ng' ? COLORS.ng : COLORS.ok
  ctx.fillText(st.lastResult === null ? '-' : st.lastResult.toUpperCase(), 294, 166)
  ctx.fillStyle = SCREEN_INK
  ctx.font = 'bold 26px monospace'
  ctx.fillText(String(st.processed), 380, 227)
  ctx.fillText(String(st.ngCount), 380, 265)
  drawProgress(ctx, 20, 296, 472, scanning ? st.progress : 0)
}

function createInspection(source: Object3D) {
  const model = instantiateModel(source, ['ScreenMat'])
  const pusher = model.node('Pusher')
  // 링 조명과 판정등은 GLB에서 재질이 같으므로 나눈다(판정 색이 링 조명에 번지지 않게)
  const lampMesh = model.node('Lamp') as Mesh
  const lamp = (lampMesh.material as MeshStandardMaterial).clone()
  lampMesh.material = lamp
  return {
    root: model.root,
    dispose: () => {
      model.dispose()
      lamp.dispose()
    },
    pusher,
    pusherHome: pusher.position.z,
    ring: model.material<MeshStandardMaterial>('Ring'),
    lamp,
    screen: model.material<MeshStandardMaterial>('Screen'),
  }
}

export function InspectionStation({ spec }: { spec: StationSpec }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => createInspection(scene), [scene])
  const screen = useMemo(() => createStationScreen(model.screen, 343, drawScreen), [model])
  const scanner = useRef<Mesh>(null)
  const beam = useRef<MeshStandardMaterial>(null)

  useEffect(() => () => model.dispose(), [model])
  useEffect(() => () => screen.dispose(), [screen])

  useFrame((_, delta) => {
    const st = simulation.state.stations[spec.id]
    const scanning = st.status === 'processing'
    if (scanner.current) {
      scanner.current.visible = scanning
      scanner.current.position.x = Math.sin(st.progress * Math.PI * 4) * 0.42
    }
    if (beam.current) beam.current.opacity = 0.28 * dimFactor(beam.current)

    const since = simulation.state.time - st.lastResultAt
    model.pusher.position.z = model.pusherHome + pushAmount(st, since)

    const ring = scanning ? 6 : 1.2
    model.ring.emissiveIntensity += (ring - model.ring.emissiveIntensity) * Math.min(1, delta * 8)

    const flash = since < RESULT_FLASH && st.lastResult !== null
    const color = !flash ? '#cfd6dc' : st.lastResult === 'ng' ? COLORS.ng : COLORS.ok
    model.lamp.color.set(color)
    model.lamp.emissive.set(color)
    model.lamp.emissiveIntensity = flash ? 2.2 : 0.15

    screen.update(delta, st)
  })

  return (
    <group>
      <primitive object={model.root} />
      <mesh ref={scanner} position={[0, BELT_Y + 0.33, 0]} visible={false}>
        <boxGeometry args={[0.012, 0.64, 0.8]} />
        <meshStandardMaterial ref={beam} color="#5fd4ff" emissive="#5fd4ff" emissiveIntensity={1.5} transparent opacity={0} depthWrite={false} toneMapped={false} />
      </mesh>
      <HitBox position={[0, 1.3, 0]} size={[2, 2.6, 1.9]} />
      <HitBox position={[REJECT_BIN_OFFSET.x, 0.4, REJECT_BIN_OFFSET.z]} size={[1.2, 0.8, 1.1]} />
    </group>
  )
}
