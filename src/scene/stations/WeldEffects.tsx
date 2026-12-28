import { useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import { AdditiveBlending, BufferAttribute, BufferGeometry, Color, type PointLight, type Points, type Vector3 } from 'three'
import { useQualityStore } from '../../store/useQualityStore'
import { sceneDelta } from '../theme'

const COUNT = 70
const FLOOR = 0.72

/** 용접 불꽃 한 점의 현재 상태. 로봇이 매 프레임 갱신한다. */
export interface WeldPoint {
  position: Vector3
  active: boolean
}

/** 용접부에서 튀는 불티와 아크 빛 */
export function WeldEffects({ welds }: { welds: WeldPoint[] }) {
  // 점광원은 장면의 모든 픽셀 계산에 더해지므로 기본 품질에서는 불티만 그린다
  const arcLight = useQualityStore((s) => s.quality === 'high')
  const points = useRef<Points>(null)
  const light = useRef<PointLight>(null)
  const particles = useMemo(() => Array.from({ length: COUNT }, () => ({ life: 0, vx: 0, vy: 0, vz: 0 })), [])
  const geometry = useMemo(() => {
    const g = new BufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array(COUNT * 3).fill(-10), 3))
    return g
  }, [])
  // 1을 넘는 밝기라 후처리에서 번진다
  const color = useMemo(() => new Color(6, 3, 0.9), [])
  useEffect(() => () => geometry.dispose(), [geometry])

  useFrame(({ clock }, delta) => {
    const dt = Math.min(0.05, sceneDelta(delta))
    const active = welds.filter((w) => w.active)
    const position = geometry.getAttribute('position') as BufferAttribute
    let alive = false
    particles.forEach((p, i) => {
      if (p.life <= 0) {
        if (dt === 0 || active.length === 0 || Math.random() > 0.12) {
          position.setY(i, -10)
          return
        }
        const w = active[i % active.length].position
        const angle = Math.random() * Math.PI * 2
        const speed = 0.4 + Math.random() * 1.5
        p.life = 0.25 + Math.random() * 0.5
        p.vx = Math.cos(angle) * speed
        p.vz = Math.sin(angle) * speed
        p.vy = 0.6 + Math.random() * 1.8
        position.setXYZ(i, w.x, w.y, w.z)
      }
      alive = true
      p.life -= dt
      p.vy -= 9.8 * dt
      const y = position.getY(i) + p.vy * dt
      if (y < FLOOR) p.vy = Math.abs(p.vy) * 0.3
      position.setXYZ(i, position.getX(i) + p.vx * dt, Math.max(FLOOR, y), position.getZ(i) + p.vz * dt)
    })
    position.needsUpdate = true
    if (points.current) points.current.visible = alive
    if (light.current) {
      // 조명 개수가 바뀌면 셰이더가 다시 컴파일되므로 끄지 않고 세기만 0으로 둔다
      const t = clock.elapsedTime
      const flicker = 0.65 + 0.35 * Math.sin(t * 61) * Math.sin(t * 37)
      light.current.intensity = active.length * 5 * flicker
      if (active.length > 0) light.current.position.copy(active[0].position).setY(active[0].position.y + 0.15)
    }
  })

  return (
    <>
      <points ref={points} geometry={geometry} frustumCulled={false} raycast={() => null}>
        <pointsMaterial color={color} size={0.04} sizeAttenuation transparent blending={AdditiveBlending} depthWrite={false} toneMapped={false} />
      </points>
      {arcLight && <pointLight ref={light} color="#a9c8ff" intensity={0} distance={7} decay={2} />}
    </>
  )
}
