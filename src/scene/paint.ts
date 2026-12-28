import { BufferAttribute, BufferGeometry } from 'three'

/** 바닥 도색 띠: 꺾이는 곳은 폭이 유지되도록 이어 붙인다. y=0 평면에 놓인다. */
export function stripeGeometry(points: { x: number; z: number }[], width: number, closed = true): BufferGeometry {
  const n = points.length
  const positions: number[] = []
  const uvs: number[] = []
  const at = (i: number) => (closed ? points[(i + n) % n] : points[Math.min(n - 1, Math.max(0, i))])
  const direction = (a: { x: number; z: number }, b: { x: number; z: number }) => {
    const len = Math.hypot(b.x - a.x, b.z - a.z)
    return len > 0 ? { x: (b.x - a.x) / len, z: (b.z - a.z) / len } : null
  }
  const count = closed ? n + 1 : n
  for (let i = 0; i < count; i++) {
    const p = at(i)
    const incoming = direction(at(i - 1), p)
    const outgoing = direction(p, at(i + 1))
    const d1 = incoming ?? outgoing!
    const d2 = outgoing ?? d1
    // 두 변의 법선 평균 방향으로, 변까지의 거리가 폭의 절반이 되는 지점
    let nx = -(d1.z + d2.z)
    let nz = d1.x + d2.x
    const len = Math.hypot(nx, nz) || 1
    nx /= len
    nz /= len
    const half = width / 2 / Math.max(0.35, nx * -d1.z + nz * d1.x)
    for (const side of [1, -1]) {
      const x = p.x + nx * half * side
      const z = p.z + nz * half * side
      positions.push(x, 0, z)
      uvs.push(x, z)
    }
  }
  const index: number[] = []
  for (let i = 0; i < count - 1; i++) {
    const a = i * 2
    index.push(a, a + 2, a + 1, a + 1, a + 2, a + 3)
  }
  const geometry = new BufferGeometry()
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(positions), 3))
  geometry.setAttribute('uv', new BufferAttribute(new Float32Array(uvs), 2))
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(positions.map((_, i) => (i % 3 === 1 ? 1 : 0))), 3))
  geometry.setIndex(index)
  return geometry
}
