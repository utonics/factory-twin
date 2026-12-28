import { Canvas, useFrame } from '@react-three/fiber'
import { Suspense, useEffect, useRef, useState } from 'react'
import { NeutralToneMapping } from 'three'
import { plant, simulation } from '../runtime'
import { useFactoryStore } from '../store/useFactoryStore'
import { useQualityStore, type Quality } from '../store/useQualityStore'
import { Agvs } from './Agvs'
import { AlarmBeacons } from './AlarmBeacons'
import { AutoQuality, Lights, PostEffects } from './Atmosphere'
import { CameraRig, HOME_POSITION } from './CameraRig'
import { Cargo } from './Cargo'
import { FactoryFloor } from './FactoryFloor'
import { LabelProjector } from './LabelProjector'
import { ProductionLine } from './ProductionLine'
import { Products } from './Products'
import { SelectionMarker } from './SelectionMarker'
import { ShaderWarmup } from './ShaderWarmup'
import { ShippingDock } from './ShippingDock'
import { COLORS } from './theme'
import { Warehouse } from './Warehouse'

const SNAPSHOT_INTERVAL = 0.25
/** 후처리를 쓰는 고품질에서는 후처리 쪽이 톤매핑을 대신한다 */
const GL = { toneMapping: NeutralToneMapping, powerPreference: 'high-performance' } as const

/** 매 프레임 가상 공장(시뮬레이션+센서 데이터 발행)을 진행시키고, UI용 스냅샷은 4Hz로만 갱신한다 */
function SimulationDriver() {
  const elapsed = useRef(0)
  useFrame((_, delta) => {
    const { paused, speed, refreshSnapshot } = useFactoryStore.getState()
    // 일시정지 중에는 데이터가 바뀌지 않으므로 UI 갱신도 건너뛴다(선택·확인 등은 스토어가 즉시 갱신)
    if (paused) return
    plant.step(Math.min(delta, 0.1) * speed)
    elapsed.current += delta
    if (elapsed.current >= SNAPSHOT_INTERVAL) {
      elapsed.current = 0
      refreshSnapshot()
    }
  })
  return null
}

/** 기본 품질에서 그리는 최대 픽셀 수(FHD). 4K 모니터에서는 낮은 해상도로 그려 늘린다 */
const BASIC_MAX_PIXELS = 1920 * 1080

function pixelRatio(quality: Quality): number {
  if (quality === 'high') return Math.min(2, Math.max(1, window.devicePixelRatio))
  return Math.min(1, window.devicePixelRatio, Math.sqrt(BASIC_MAX_PIXELS / (window.innerWidth * window.innerHeight)))
}

/** 품질과 창 크기에 맞는 픽셀 배율 */
function usePixelRatio(): number {
  const quality = useQualityStore((s) => s.quality)
  const [, resized] = useState({})
  useEffect(() => {
    const onResize = () => resized({})
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])
  return pixelRatio(quality)
}

export function FactoryCanvas() {
  const dpr = usePixelRatio()
  const pointerDown = useRef({ x: 0, y: 0 })
  const select = useFactoryStore((s) => s.select)

  return (
    <Canvas
      shadows="percentage"
      dpr={dpr}
      gl={GL}
      camera={{ position: HOME_POSITION.toArray(), fov: 32, near: 0.5, far: 400 }}
      onPointerDown={(e) => (pointerDown.current = { x: e.clientX, y: e.clientY })}
      onPointerMissed={(e) => {
        // 드래그로 카메라를 움직인 경우에는 선택을 유지
        if (Math.hypot(e.clientX - pointerDown.current.x, e.clientY - pointerDown.current.y) < 5) select(null)
      }}
    >
      <color attach="background" args={[COLORS.background]} />
      <fog attach="fog" args={[COLORS.background, 130, 300]} />
      <SimulationDriver />
      <CameraRig />
      {/* 모델·텍스처가 모두 준비된 뒤 장면을 한 번에 띄운다 */}
      <Suspense fallback={null}>
        <Lights />
        <FactoryFloor />
        <Warehouse />
        {simulation.layout.lines.map((line) => (
          <ProductionLine key={line.id} line={line} />
        ))}
        <Products />
        <Cargo />
        <Agvs />
        <ShippingDock />
        <AlarmBeacons />
        <SelectionMarker />
        <LabelProjector />
        <ShaderWarmup />
        <PostEffects />
        <AutoQuality />
      </Suspense>
    </Canvas>
  )
}
