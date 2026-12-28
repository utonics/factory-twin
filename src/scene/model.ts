import { Mesh, type Material, type Object3D } from 'three'

const noRaycast = () => {}

export interface ModelInstance {
  root: Object3D
  /** 이름으로 노드를 찾는다. 없으면 모델과 코드가 어긋난 것이므로 바로 알린다 */
  node: (name: string) => Object3D
  /** 해당 노드의 재질(이 설비만 쓰는 복제본) */
  material: <T extends Material>(name: string) => T
  /** 같은 재질을 쓰는 다른 노드와 따로 색을 바꿀 수 있도록 노드 전용 재질로 나눈다 */
  ownMaterial: <T extends Material>(name: string) => T
  dispose: () => void
}

/**
 * GLB를 설비별로 복제한다. 흐림·상태 색이 다른 설비에 번지지 않도록 재질도 따로 만든다.
 * 삼각형이 많아 클릭 판정에서는 빼므로, 쓰는 쪽에서 HitBox를 함께 둔다.
 */
export function instantiateModel(source: Object3D, noShadow: string[] = []): ModelInstance {
  const root = source.clone(true)
  const materials = new Map<Material, Material>()
  root.traverse((obj) => {
    if (!(obj instanceof Mesh)) return
    const original = obj.material as Material
    let material = materials.get(original)
    if (!material) {
      material = original.clone()
      // 유리·커튼 뒤의 물체가 가려지지 않게 한다
      if (material.transparent) material.depthWrite = false
      materials.set(original, material)
    }
    obj.material = material
    obj.raycast = noRaycast
    obj.castShadow = !material.transparent && !noShadow.includes(material.name)
    obj.receiveShadow = obj.castShadow
  })
  const node = (name: string) => {
    const found = root.getObjectByName(name)
    if (!found) throw new Error(`3D 모델에 '${name}' 노드가 없습니다`)
    return found
  }
  const own: Material[] = []
  return {
    root,
    node,
    material: <T extends Material>(name: string) => (node(name) as Mesh).material as T,
    ownMaterial: <T extends Material>(name: string) => {
      const mesh = node(name) as Mesh
      const material = (mesh.material as Material).clone()
      mesh.material = material
      own.push(material)
      return material as T
    },
    dispose: () => {
      materials.forEach((m) => m.dispose())
      own.forEach((m) => m.dispose())
    },
  }
}
