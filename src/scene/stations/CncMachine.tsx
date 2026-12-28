import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo } from 'react'
import { CanvasTexture, Color, Mesh, SRGBColorSpace, type Material, type MeshStandardMaterial, type Object3D } from 'three'
import type { StationSpec, StationStatus } from '../../domain/types'
import { simulation } from '../../runtime'
import { STATION_STATUS_LABEL } from '../../ui/labels'
import { sceneDelta, STATION_STATUS_COLOR } from '../theme'

// 모델은 blender/cnc.py가 생성한다. 움직이는 부품은 노드 이름으로 찾는다.
const MODEL_URL = '/models/cnc.glb'
/** 도어 한 짝이 옆으로 열리는 거리 */
const DOOR_TRAVEL = 0.66
/** 스핀들 하강량(공구 끝이 공작물에 닿는 깊이) */
const CUT_STROKE = 0.17
const SCREEN_INTERVAL = 0.25

useGLTF.preload(MODEL_URL, false)

/** 문 열림 정도: 사이클 시작·끝 구간에서 열리고 가공 중에는 닫힌다 */
function doorOpenAmount(status: string, progress: number): number {
  if (status !== 'processing' && status !== 'down') return 1
  if (progress < 0.1) return 1 - progress / 0.1
  if (progress > 0.9) return (progress - 0.9) / 0.1
  return 0
}

/** 조작반 화면: 실제 설비 상태를 그린다 */
function createScreen(name: string) {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 394
  const ctx = canvas.getContext('2d')!
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  texture.flipY = false // glTF UV 기준
  texture.anisotropy = 8
  const draw = (status: StationStatus, progress: number) => {
    const running = status === 'processing'
    ctx.fillStyle = '#0a1722'
    ctx.fillRect(0, 0, 512, 394)
    ctx.fillStyle = '#17344c'
    ctx.fillRect(0, 0, 512, 58)
    ctx.fillStyle = '#e6f1f8'
    ctx.font = 'bold 28px sans-serif'
    ctx.fillText(name, 18, 39)
    ctx.fillStyle = STATION_STATUS_COLOR[status]
    ctx.fillRect(362, 11, 136, 36)
    ctx.fillStyle = '#fff'
    ctx.textAlign = 'center'
    ctx.font = 'bold 24px sans-serif'
    ctx.fillText(STATION_STATUS_LABEL[status], 430, 38, 126)
    ctx.textAlign = 'left'
    ctx.font = '30px monospace'
    const cut = running ? progress : 0
    const rows = [
      ['X', Math.sin(cut * 40) * 150],
      ['Y', Math.cos(cut * 40) * 120],
      ['Z', running ? -170 : 0],
    ] as const
    rows.forEach(([axis, value], i) => {
      ctx.fillStyle = '#6fd3ff'
      ctx.fillText(axis, 24, 112 + i * 48)
      ctx.fillStyle = '#e6f1f8'
      ctx.fillText(value.toFixed(3).padStart(9), 60, 112 + i * 48)
    })
    ctx.fillStyle = '#8fb0c4'
    ctx.font = '22px monospace'
    ctx.fillText('G01 X Y F1200', 292, 108)
    ctx.fillText(running ? 'M03 S8000' : 'M05', 292, 146)
    ctx.fillText('T07', 292, 184)
    ctx.fillStyle = '#17344c'
    ctx.fillRect(24, 262, 464, 26)
    ctx.fillStyle = '#2fb6ff'
    ctx.fillRect(24, 262, 464 * cut, 26)
    ctx.fillStyle = '#e6f1f8'
    ctx.font = 'bold 34px sans-serif'
    ctx.fillText(`${Math.round(cut * 100)}%`, 24, 346)
    texture.needsUpdate = true
  }
  return { texture, draw }
}

const noRaycast = () => {}

/** GLB를 설비별로 복제한다. 흐림·상태 색이 다른 설비에 번지지 않도록 재질도 따로 만든다. */
function instantiate(source: Object3D) {
  const root = source.clone(true)
  const materials = new Map<Material, Material>()
  root.traverse((obj) => {
    if (!(obj instanceof Mesh)) return
    const original = obj.material as Material
    let material = materials.get(original)
    if (!material) {
      material = original.clone()
      materials.set(original, material)
    }
    obj.material = material
    // 삼각형이 많아 클릭 판정은 단순한 상자로 대신한다
    obj.raycast = noRaycast
    const solid = !material.transparent && material.name !== 'ScreenMat'
    obj.castShadow = solid
    obj.receiveShadow = solid
    if (material.name === 'Glass') {
      material.depthWrite = false
      ;(material as MeshStandardMaterial).envMapIntensity = 1.6
    }
  })
  const node = (name: string) => {
    const found = root.getObjectByName(name)
    if (!found) throw new Error(`CNC 모델에 '${name}' 노드가 없습니다`)
    return found
  }
  return {
    root,
    materials: [...materials.values()],
    doorL: node('DoorL'),
    doorR: node('DoorR'),
    spindle: node('Spindle'),
    tool: node('Tool'),
    light: (node('Light') as Mesh).material as MeshStandardMaterial,
    screen: (node('Screen') as Mesh).material as MeshStandardMaterial,
  }
}

const LIGHT_ON = new Color('#eaf3ff')
const LIGHT_DOWN = new Color('#ff5a48')

export function CncMachine({ spec }: { spec: StationSpec }) {
  const { scene } = useGLTF(MODEL_URL, false)
  const model = useMemo(() => instantiate(scene), [scene])
  const screen = useMemo(() => createScreen(spec.id), [spec.id])
  const spindleHome = useMemo(() => model.spindle.position.clone(), [model])
  const screenAge = useMemo(() => ({ value: Infinity }), [])

  useEffect(() => {
    model.screen.color.set('#000000')
    model.screen.emissive.set('#ffffff')
    model.screen.emissiveMap = screen.texture
    model.screen.emissiveIntensity = 0.9
    model.screen.needsUpdate = true
  }, [model, screen])
  useEffect(() => () => model.materials.forEach((m) => m.dispose()), [model])
  useEffect(() => () => screen.texture.dispose(), [screen])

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

    screenAge.value += delta
    if (screenAge.value >= SCREEN_INTERVAL) {
      screenAge.value = 0
      screen.draw(st.status, st.progress)
    }
  })

  return (
    <group>
      <primitive object={model.root} />
      {/* 클릭 판정용(보이지 않음) */}
      <mesh position={[0, 1.4, 0]} visible={false}>
        <boxGeometry args={[3.1, 2.8, 3]} />
      </mesh>
    </group>
  )
}
