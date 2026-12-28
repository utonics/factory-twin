import { useGLTF } from '@react-three/drei'
import type { BufferGeometry, Material, Mesh } from 'three'

// 모델은 blender/carton.py가 생성한다. 원점은 박스 중심이다.
const MODEL_URL = '/models/carton.glb'
export const CARTON_WIDTH = 0.78
export const CARTON_HEIGHT = 0.62

useGLTF.preload(MODEL_URL, false)

/** 포장 박스의 형상과 재질(컨베이어 제품·팔레트 적재물·포장기가 함께 쓴다) */
export function useCarton(): { geometry: BufferGeometry; material: Material } {
  const { nodes } = useGLTF(MODEL_URL, false)
  const { geometry, material } = nodes.Carton as Mesh
  return { geometry, material: material as Material }
}
