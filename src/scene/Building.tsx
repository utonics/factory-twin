import { useTexture } from '@react-three/drei'
import { useMemo } from 'react'
import { RepeatWrapping, SRGBColorSpace, type MeshStandardMaterialParameters, type Texture, type WebGLProgramParametersWithUniforms } from 'three'
import { simulation } from '../runtime'
import { StaticInstances, type InstanceTransform } from './StaticInstances'
import { COLORS } from './theme'

const WALL_H = 7
const PLINTH_H = 1.1
const WINDOW_Y = 5.3
const WINDOW_H = 1.3
const COLUMN_STEP = 8

function tiled(source: Texture, x: number, y: number, srgb = false): Texture {
  const t = source.clone()
  t.wrapS = t.wrapT = RepeatWrapping
  t.repeat.set(x, y)
  t.anisotropy = 16
  if (srgb) t.colorSpace = SRGBColorSpace
  return t
}

/** 같은 무늬가 반복돼 보이지 않도록 큰 배율의 얼룩을 겹친다 */
function breakTiling(shader: WebGLProgramParametersWithUniforms) {
  shader.fragmentShader = shader.fragmentShader.replace(
    '#include <map_fragment>',
    `#include <map_fragment>
    float macro = texture2D(map, vMapUv * 0.137 + 0.31).g * texture2D(map, vMapUv.yx * 0.071).g;
    diffuseColor.rgb *= mix(0.72, 1.18, smoothstep(0.35, 0.85, macro));`,
  )
}

/** 콘크리트 바닥, 외부 부지 */
function Ground() {
  const { floor } = simulation.layout
  const width = floor.maxX - floor.minX
  const depth = floor.maxZ - floor.minZ
  const cx = (floor.minX + floor.maxX) / 2
  const cz = (floor.minZ + floor.maxZ) / 2
  const src = useTexture({
    color: '/textures/floor_color.webp',
    normal: '/textures/floor_normal.webp',
    arm: '/textures/floor_arm.webp',
    yard: '/textures/yard_color.webp',
    yardNormal: '/textures/yard_normal.webp',
  })
  const maps = useMemo(() => {
    const arm = tiled(src.arm, width / 5, depth / 5)
    return {
      floor: {
        map: tiled(src.color, width / 5, depth / 5, true),
        normalMap: tiled(src.normal, width / 5, depth / 5),
        roughnessMap: arm,
      } satisfies MeshStandardMaterialParameters,
      yard: {
        map: tiled(src.yard, 60, 50, true),
        normalMap: tiled(src.yardNormal, 60, 50),
      } satisfies MeshStandardMaterialParameters,
    }
  }, [src, width, depth])

  // 콘크리트 줄눈(8m 간격)
  const joints = useMemo(() => {
    const x: InstanceTransform[] = []
    const z: InstanceTransform[] = []
    for (let v = floor.minX + COLUMN_STEP; v < floor.maxX; v += COLUMN_STEP) x.push({ position: [v, 0.004, cz] })
    for (let v = floor.minZ + COLUMN_STEP; v < floor.maxZ; v += COLUMN_STEP) z.push({ position: [cx, 0.004, v] })
    return { x, z }
  }, [floor, cx, cz])

  return (
    <>
      <mesh position={[cx, -0.04, cz]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[360, 300]} />
        <meshStandardMaterial {...maps.yard} color={COLORS.ground} roughness={0.95} onBeforeCompile={breakTiling} />
      </mesh>
      <mesh position={[cx, 0, cz]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[width, depth]} />
        <meshStandardMaterial {...maps.floor} color={COLORS.floor} roughness={0.58} normalScale={[0.35, 0.35]} onBeforeCompile={breakTiling} />
      </mesh>
      <StaticInstances instances={joints.x} rotation={FLAT}>
        <planeGeometry args={[0.035, depth]} />
        <meshStandardMaterial color="#3c4045" roughness={0.95} />
      </StaticInstances>
      <StaticInstances instances={joints.z} rotation={FLAT}>
        <planeGeometry args={[width, 0.035]} />
        <meshStandardMaterial color="#3c4045" roughness={0.95} />
      </StaticInstances>
    </>
  )
}

const FLAT: [number, number, number] = [-Math.PI / 2, 0, 0]

/** 길이 방향이 x축인 벽 한 면. 안쪽(+z)이 실내 */
function Wall({ length, position, rotationY = 0 }: { length: number; position: [number, number, number]; rotationY?: number }) {
  const src = useTexture({ color: '/textures/wall_color.webp', normal: '/textures/wall_normal.webp', concrete: '/textures/floor_color.webp' })
  const maps = useMemo(
    () => ({
      panel: { map: tiled(src.color, length / 3, 2, true), normalMap: tiled(src.normal, length / 3, 2) },
      concrete: tiled(src.concrete, length / 4, 0.4, true),
    }),
    [src, length],
  )
  const { columns, windows, mullions } = useMemo(() => {
    const columns: InstanceTransform[] = []
    const windows: InstanceTransform[] = []
    const mullions: InstanceTransform[] = []
    const count = Math.floor(length / COLUMN_STEP)
    const start = -(count * COLUMN_STEP) / 2
    for (let i = 0; i <= count; i++) columns.push({ position: [start + i * COLUMN_STEP, WALL_H / 2, 0.3] })
    for (let i = 0; i < count; i++) {
      const x = start + (i + 0.5) * COLUMN_STEP
      windows.push({ position: [x, WINDOW_Y, 0.02] })
      for (const dx of [-3, -1.5, 0, 1.5, 3]) mullions.push({ position: [x + dx, WINDOW_Y, 0.05] })
    }
    return { columns, windows, mullions }
  }, [length])
  const frame = useMemo(() => [-1, 1].flatMap((s) => windows.map((w) => ({ position: [w.position[0], WINDOW_Y + (s * WINDOW_H) / 2, 0.05] as [number, number, number] }))), [windows])

  return (
    <group position={position} rotation={[0, rotationY, 0]}>
      <mesh position={[0, WALL_H / 2, -0.15]} castShadow receiveShadow>
        <boxGeometry args={[length, WALL_H, 0.3]} />
        <meshStandardMaterial {...maps.panel} color={COLORS.wall} roughness={0.6} metalness={0.15} />
      </mesh>
      <mesh position={[0, PLINTH_H / 2, 0.06]} castShadow receiveShadow>
        <boxGeometry args={[length, PLINTH_H, 0.14]} />
        <meshStandardMaterial map={maps.concrete} color="#a3a49f" roughness={0.9} />
      </mesh>
      {/* 채광창 */}
      <StaticInstances instances={windows}>
        <boxGeometry args={[6, WINDOW_H, 0.04]} />
        <meshStandardMaterial color="#9fb4c2" emissive="#dcebf5" emissiveIntensity={0.75} roughness={0.15} />
      </StaticInstances>
      <StaticInstances instances={mullions}>
        <boxGeometry args={[0.06, WINDOW_H, 0.06]} />
        <meshStandardMaterial color={COLORS.steelDark} roughness={0.5} metalness={0.4} />
      </StaticInstances>
      <StaticInstances instances={frame}>
        <boxGeometry args={[6.1, 0.08, 0.08]} />
        <meshStandardMaterial color={COLORS.steelDark} roughness={0.5} metalness={0.4} />
      </StaticInstances>
      {/* H형강 기둥: 플랜지 2장 + 웨브 */}
      {[-0.17, 0.17].map((z) => (
        <group key={z} position={[0, 0, z]}>
          <StaticInstances instances={columns} castShadow receiveShadow>
            <boxGeometry args={[0.34, WALL_H, 0.03]} />
            <meshStandardMaterial color={COLORS.structure} roughness={0.5} metalness={0.3} />
          </StaticInstances>
        </group>
      ))}
      <StaticInstances instances={columns} castShadow>
        <boxGeometry args={[0.025, WALL_H, 0.32]} />
        <meshStandardMaterial color={COLORS.structure} roughness={0.5} metalness={0.3} />
      </StaticInstances>
      {/* 처마 보, 배관 */}
      <mesh position={[0, WALL_H, 0.05]} castShadow>
        <boxGeometry args={[length + 0.3, 0.22, 0.75]} />
        <meshStandardMaterial color={COLORS.structure} roughness={0.5} metalness={0.3} />
      </mesh>
      {PIPES.map(([y, r, color]) => (
        <mesh key={y} position={[0, y, 0.62]} rotation={[0, 0, Math.PI / 2]} castShadow>
          <cylinderGeometry args={[r, r, length - 1, 16]} />
          <meshStandardMaterial color={color} roughness={0.35} metalness={0.55} />
        </mesh>
      ))}
    </group>
  )
}

/** 벽면 배관: 높이, 반지름, 색 */
const PIPES: [number, number, string][] = [
  [4.25, 0.11, '#a9b0b5'],
  [3.95, 0.07, '#2f6f9f'],
  [3.72, 0.05, '#c79a1c'],
]

/** 건물: 북·서측 벽만 세운다(남·동측과 지붕은 시야 확보를 위해 생략) */
export function Building() {
  const { floor } = simulation.layout
  return (
    <>
      <Ground />
      <Wall length={floor.maxX - floor.minX} position={[(floor.minX + floor.maxX) / 2, 0, floor.minZ]} />
      <Wall length={floor.maxZ - floor.minZ} position={[floor.minX, 0, (floor.minZ + floor.maxZ) / 2]} rotationY={Math.PI / 2} />
    </>
  )
}
