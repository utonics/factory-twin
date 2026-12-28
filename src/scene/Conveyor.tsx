import { useGLTF } from '@react-three/drei'
import { useMemo } from 'react'
import type { Mesh } from 'three'
import type { LineSpec } from '../domain/types'
import { StaticInstances, type InstanceTransform } from './StaticInstances'

// 모델은 blender/conveyor.py가 생성한다(노드별로 인스턴싱)
const MODEL_URL = '/models/conveyor.glb'
const MODULE = 2
/** 설비 자체 받침이 컨베이어를 지지하는 범위(설비 중심 기준) */
const STATION_BED = 1.45
/** 구동 모터 간격(모듈 수) */
const DRIVE_EVERY = 5

useGLTF.preload(MODEL_URL, false)

function Part({ name, instances }: { name: string; instances: InstanceTransform[] }) {
  const { nodes } = useGLTF(MODEL_URL, false)
  const source = nodes[name] as Mesh
  return (
    <StaticInstances instances={instances} castShadow receiveShadow>
      <primitive object={source.geometry} attach="geometry" />
      <primitive object={source.material} attach="material" />
    </StaticInstances>
  )
}

/** 누적식 롤러 컨베이어. 2m 모듈을 이어 붙인다(라인 길이는 모듈의 배수). */
export function Conveyor({ line }: { line: LineSpec }) {
  const parts = useMemo(() => {
    const nearStation = (x: number, margin: number, kinds?: string[]) =>
      line.stations.some((s) => Math.abs(s.x - x) < margin && (!kinds || kinds.includes(s.kind)))
    const at = (x: number): InstanceTransform => ({ position: [x, 0, 0] })
    const centers: number[] = []
    for (let x = line.xStart + MODULE / 2; x < line.xEnd; x += MODULE) centers.push(x)
    const joints = [line.xStart + 0.12, ...centers.slice(1).map((x) => x - MODULE / 2), line.xEnd - 0.12]
    return {
      module: centers.map(at),
      // 가공·용접·포장 공간과 검사기의 불량 배출 자리는 가이드를 비운다
      guide: centers.filter((x) => !nearStation(x, 1.5 + MODULE / 2 - 0.01)).map(at),
      leg: joints.filter((x) => !nearStation(x, STATION_BED)).map(at),
      drive: centers.filter((x, i) => i % DRIVE_EVERY === 1 && !nearStation(x, STATION_BED + 0.6)).map(at),
      end: [line.xStart - 0.05, line.xEnd].map(at),
    }
  }, [line])

  return (
    <>
      <Part name="Module" instances={parts.module} />
      <Part name="Guide" instances={parts.guide} />
      <Part name="Leg" instances={parts.leg} />
      <Part name="Drive" instances={parts.drive} />
      <Part name="End" instances={parts.end} />
    </>
  )
}
