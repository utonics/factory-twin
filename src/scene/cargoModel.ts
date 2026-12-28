import { useGLTF } from '@react-three/drei'
import type { BufferGeometry, Material, Mesh } from 'three'

// 모델은 blender/cargo.py가 생성한다. 모든 형상의 원점은 바닥 중심이다.
const MODEL_URL = '/models/cargo.glb'
export const PALLET_HEIGHT = 0.14
export const TOTE_SIZE = 0.46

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
