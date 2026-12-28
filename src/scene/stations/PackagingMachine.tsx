import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import { Color, type Mesh, type MeshStandardMaterial, type Object3D } from 'three'
import type { StationSpec, StationState } from '../../domain/types'
import { simulation } from '../../runtime'
import { CARTON_HEIGHT, useCarton } from '../carton'
import { HitBox } from '../HitBox'
import { instantiateModel } from '../model'
import { BELT_Y, smoothstep } from '../theme'
import { createStationScreen, drawProgress, SCREEN_DIM, SCREEN_INK } from './screen'

// 모델은 blender/packaging.py가 생성한다. 움직이는 부품은 노드 이름으로 찾는다.
const MODEL_URL = '/models/packaging.glb'
/** 골판지 매거진 위치(뒤쪽)와, 박스를 펼치는 높이(바닥면) */
const MAGAZINE_Z = -1.42
const FEED_Y = 1.5
/** 헤드가 박스를 컨베이어 상면까지 내리는 거리 */
const PRESS_STROKE = FEED_Y - BELT_Y

useGLTF.preload(MODEL_URL, false)

// 사이클 진행률 기준: 박스 펼침 → 헤드 아래로 공급 → 하강해 제품을 덮음 → 테이핑 → 헤드 복귀
const ERECT = [0.04, 0.16] as const
const FEED = [0.16, 0.34] as const
const LOWER = [0.38, 0.6] as const
const RAISE = [0.72, 0.9] as const

function stepLabel(p: number): string {
  if (p < FEED[0]) return '박스 펼침'
  if (p < LOWER[0]) return '박스 공급'
  if (p < LOWER[1]) return '제품 투입'
  if (p < RAISE[0]) return '테이핑'
  return '배출 준비'
}

function drawScreen(ctx: CanvasRenderingContext2D, st: StationState): void {
  const active = st.status === 'processing' || st.status === 'down'
  ctx.fillStyle = SCREEN_DIM
  ctx.font = '24px sans-serif'
  ctx.fillText('현재 공정', 24, 104)
  ctx.fillText('누적 포장', 24, 214)
  ctx.fillStyle = SCREEN_INK
  ctx.font = 'bold 46px sans-serif'
  ctx.fillText(active ? stepLabel(st.progress) : '제품 대기', 24, 160)
  ctx.fillText(String(st.processed), 24, 268)
  drawProgress(ctx, 24, 312, 464, active ? st.progress : 0)
}

function createPackaging(source: Object3D) {
  const model = instantiateModel(source, ['ScreenMat'])
  const press = model.node('Press')
  return {
    root: model.root,
    dispose: model.dispose,
    press,
    pressHome: press.position.y,
    light: model.material<MeshStandardMaterial>('Light'),
    screen: model.material<MeshStandardMaterial>('Screen'),
  }
}

const LIGHT_ON = new Color('#eaf3ff')
const LIGHT_DOWN = new Color('#ff5a48')

export function PackagingMachine({ spec }: { spec: StationSpec }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => createPackaging(scene), [scene])
  const screen = useMemo(() => createStationScreen(model.screen, 380, drawScreen), [model])
  const { geometry, material } = useCarton()
  // 흐림 처리가 다른 박스에 번지지 않도록 재질을 따로 둔다
  const boxMaterial = useMemo(() => material.clone(), [material])
  const box = useRef<Mesh>(null)

  useEffect(() => () => model.dispose(), [model])
  useEffect(() => () => screen.dispose(), [screen])
  useEffect(() => () => boxMaterial.dispose(), [boxMaterial])

  useFrame((_, delta) => {
    const st = simulation.state.stations[spec.id]
    const down = st.status === 'down'
    const running = st.status === 'processing'
    // 고장으로 멈춰도 하던 동작의 자세를 유지한다
    const p = running || down ? st.progress : 0
    const lowered = smoothstep(...LOWER, p)
    model.press.position.y = model.pressHome - PRESS_STROKE * lowered * (1 - smoothstep(...RAISE, p))

    if (box.current) {
      // 완료 후에는 Products가 같은 자리에 포장된 제품을 그린다
      box.current.visible = p > ERECT[0]
      const height = Math.max(0.04, smoothstep(...ERECT, p))
      box.current.scale.y = height
      box.current.position.y = FEED_Y - PRESS_STROKE * lowered + (CARTON_HEIGHT / 2) * height
      box.current.position.z = MAGAZINE_Z * (1 - smoothstep(...FEED, p))
    }

    model.light.emissive.copy(down ? LIGHT_DOWN : LIGHT_ON)
    model.light.emissiveIntensity += ((running ? 4 : 1.5) - model.light.emissiveIntensity) * Math.min(1, delta * 4)
    screen.update(delta, st)
  })

  return (
    <group>
      <primitive object={model.root} />
      <mesh ref={box} geometry={geometry} material={boxMaterial} visible={false} castShadow receiveShadow />
      <HitBox position={[0, 1.4, 0]} size={[3.1, 2.8, 2]} />
      <HitBox position={[0, 1, MAGAZINE_Z]} size={[1.3, 2, 0.9]} />
    </group>
  )
}
