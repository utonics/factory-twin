import { useEffect, useMemo } from 'react'
import { DoubleSide } from 'three'
import { stripeGeometry } from './paint'

interface FloorPaintProps {
  points: { x: number; z: number }[]
  color: string
  width?: number
  closed?: boolean
  opacity?: number
  /** 겹치는 도색의 위아래 순서 */
  y?: number
}

/** 바닥에 칠한 띠(실제 폭을 가진 도색). points는 렌더마다 새로 만들지 않아야 한다. */
export function FloorPaint({ points, color, width = 0.1, closed = true, opacity = 0.9, y = 0.014 }: FloorPaintProps) {
  const geometry = useMemo(() => stripeGeometry(points, width, closed), [points, width, closed])
  useEffect(() => () => geometry.dispose(), [geometry])
  return (
    <mesh geometry={geometry} position={[0, y, 0]} receiveShadow>
      <meshStandardMaterial color={color} roughness={0.55} transparent opacity={opacity} side={DoubleSide} depthWrite={false} />
    </mesh>
  )
}
