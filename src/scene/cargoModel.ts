import { useGLTF } from '@react-three/drei'
import type { BufferGeometry, Material, Mesh } from 'three'

// 모델은 blender/cargo.py가 생성한다. 모든 형상의 원점은 바닥 중심이다.
const MODEL_URL = '/models/cargo.glb'
export const PALLET_HEIGHT = 0.14
/** 팔레트 위 상자 한 칸의 크기(원자재 상자 모델과 같다) */
export const BOX_SIZE = 0.46
const BOX_OFFSET = 0.27

/** 팔레트에서 u번째 상자의 층과 위치(팔레트 중심 기준) */
export function palletSlot(u: number): { layer: number; x: number; z: number } {
  return { layer: Math.floor(u / 4), x: (u % 2 === 0 ? -1 : 1) * BOX_OFFSET, z: (u % 4 < 2 ? -1 : 1) * BOX_OFFSET }
}

useGLTF.preload(MODEL_URL, false)

interface CargoModel {
  pallet: BufferGeometry
  /** 부품이 담긴 원자재 상자 1개 */
  tote: BufferGeometry
  /** 상자 8개를 쌓은 간략한 형상(창고 랙처럼 수가 많은 곳) */
  toteStack: BufferGeometry
  material: Material
}

/** 팔레트와 원자재 상자. 텍스처 한 장을 함께 쓴다. */
export function useCargoModel(): CargoModel {
  const { nodes } = useGLTF(MODEL_URL, false)
  const pallet = nodes.Pallet as Mesh
  return {
    pallet: pallet.geometry,
    tote: (nodes.Tote as Mesh).geometry,
    toteStack: (nodes.ToteStack as Mesh).geometry,
    material: pallet.material as Material,
  }
}
