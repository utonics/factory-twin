/** 보이지 않는 클릭 판정 상자 */
export function HitBox({ position, size }: { position: [number, number, number]; size: [number, number, number] }) {
  return (
    <mesh position={position} visible={false}>
      <boxGeometry args={size} />
    </mesh>
  )
}
