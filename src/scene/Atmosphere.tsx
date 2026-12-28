import { Environment } from '@react-three/drei'
import { Bloom, EffectComposer, N8AO, SMAA, ToneMapping, Vignette } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'

/** 실내 공장 HDRI(반사·간접광)와 천창에서 들어오는 주광 */
export function Lights() {
  return (
    <>
      <Environment files="/env/factory_1k.hdr" environmentIntensity={0.95} environmentRotation={[0, 0.6, 0]} />
      <directionalLight
        position={[30, 55, 25]}
        color="#fff1dd"
        intensity={3.9}
        castShadow
        shadow-mapSize={[4096, 4096]}
        shadow-camera-left={-60}
        shadow-camera-right={60}
        shadow-camera-top={45}
        shadow-camera-bottom={-45}
        shadow-camera-near={1}
        shadow-camera-far={140}
        shadow-bias={-0.0004}
        shadow-normalBias={0.07}
        shadow-radius={1.4}
      />
    </>
  )
}

/** 후처리: 접촉 음영(AO), 발광 번짐, 톤매핑 */
export function PostEffects() {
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
