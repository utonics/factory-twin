import { Environment } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { Bloom, EffectComposer, N8AO, SMAA, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'
import { useEffect, useMemo, useRef } from 'react'
import { useQualityStore } from '../store/useQualityStore'
import { createSlowDetector } from './slowDetector'

/** 기본 품질에서 그림자를 다시 그리는 간격(프레임). 그림자는 장면 전체를 한 번 더 그리는 비싼 작업이다 */
const SHADOW_INTERVAL = 3

/** 실내 공장 HDRI(반사·간접광)와 천창에서 들어오는 주광 */
export function Lights() {
  const high = useQualityStore((s) => s.quality === 'high')
  const mapSize = high ? 4096 : 2048
  return (
    <>
      <Environment files="/env/factory_1k.hdr" environmentIntensity={0.95} environmentRotation={[0, 0.6, 0]} />
      {/* 그림자 해상도는 만든 뒤에 바꿀 수 없어 품질이 바뀌면 조명을 새로 만든다 */}
      <directionalLight
        key={mapSize}
        position={[30, 55, 25]}
        color="#fff1dd"
        intensity={3.9}
        castShadow
        shadow-mapSize={[mapSize, mapSize]}
        shadow-camera-left={-60}
        shadow-camera-right={60}
        shadow-camera-top={45}
        shadow-camera-bottom={-45}
        shadow-camera-near={1}
        shadow-camera-far={140}
        shadow-bias={-0.0004}
        shadow-normalBias={high ? 0.07 : 0.1}
        shadow-radius={1.4}
      />
      {!high && <ShadowThrottle />}
    </>
  )
}

function ShadowThrottle() {
  const gl = useThree((s) => s.gl)
  const frame = useRef(0)
  useEffect(() => {
    gl.shadowMap.autoUpdate = false
    gl.shadowMap.needsUpdate = true
    return () => {
      gl.shadowMap.autoUpdate = true
    }
  }, [gl])
  useFrame(() => {
    if (frame.current++ % SHADOW_INTERVAL === 0) gl.shadowMap.needsUpdate = true
  })
  return null
}

/** 후처리: 접촉 음영(AO), 발광 번짐, 톤매핑. 기본 품질에서는 쓰지 않고 렌더러가 바로 톤매핑한다 */
export function PostEffects() {
  const high = useQualityStore((s) => s.quality === 'high')
  if (!high) return null
  return (
    <EffectComposer multisampling={4}>
      <N8AO halfRes aoRadius={1.1} distanceFalloff={0.6} intensity={2.4} color="#10151b" />
      <Bloom mipmapBlur luminanceThreshold={1.1} luminanceSmoothing={0.2} intensity={0.45} />
      <ToneMapping mode={ToneMappingMode.NEUTRAL} />
      <Vignette offset={0.25} darkness={0.42} />
      <SMAA />
    </EffectComposer>
  )
}

/** 자동 설정일 때만 속도를 재서, 계속 느리면 기본 품질로 낮춘다 */
export function AutoQuality() {
  const measuring = useQualityStore((s) => s.setting === 'auto' && s.quality === 'high')
  return measuring ? <SpeedProbe /> : null
}

function SpeedProbe() {
  const isSlow = useMemo(createSlowDetector, [])
  useFrame((_, delta) => {
    if (isSlow(delta)) useQualityStore.getState().reportSlow()
  })
  return null
}
