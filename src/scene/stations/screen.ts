import { CanvasTexture, SRGBColorSpace, type MeshStandardMaterial } from 'three'
import type { StationState } from '../../domain/types'
import { STATION_STATUS_LABEL } from '../../ui/labels'
import { STATION_STATUS_COLOR } from '../theme'

/** 화면을 다시 그리는 간격(초) */
const INTERVAL = 0.25
const WIDTH = 512
export const SCREEN_INK = '#e6f1f8'
export const SCREEN_DIM = '#8fb0c4'
export const SCREEN_PANEL = '#17344c'

export interface StationScreen {
  /** 매 프레임 호출하면 간격에 맞춰 화면을 갱신한다 */
  update: (delta: number, st: StationState) => void
  dispose: () => void
}

/** 설비 조작 화면: 위쪽에 설비 이름과 상태를, 아래(y 58부터)는 drawBody가 그린다 */
export function createStationScreen(
  material: MeshStandardMaterial,
  height: number,
  drawBody: (ctx: CanvasRenderingContext2D, st: StationState) => void,
): StationScreen {
  const canvas = document.createElement('canvas')
  canvas.width = WIDTH
  canvas.height = height
  const ctx = canvas.getContext('2d')!
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  texture.flipY = false // glTF UV 기준
  texture.anisotropy = 8

  // 생성 시점이 아니라 갱신할 때 붙인다(StrictMode에서 두 번 만들어져도 갱신되는 쪽이 보이도록)
  const attach = () => {
    material.color.set('#000000')
    material.emissive.set('#ffffff')
    material.emissiveMap = texture
    material.emissiveIntensity = 0.9
    material.needsUpdate = true
  }
  let age = Infinity
  const update = (delta: number, st: StationState) => {
    age += delta
    if (age < INTERVAL) return
    age = 0
    if (material.emissiveMap !== texture) attach()
    ctx.fillStyle = '#0a1722'
    ctx.fillRect(0, 0, WIDTH, height)
    ctx.fillStyle = SCREEN_PANEL
    ctx.fillRect(0, 0, WIDTH, 58)
    ctx.fillStyle = SCREEN_INK
    ctx.font = 'bold 28px sans-serif'
    ctx.fillText(st.id, 18, 39)
    ctx.fillStyle = STATION_STATUS_COLOR[st.status]
    ctx.fillRect(362, 11, 136, 36)
    ctx.fillStyle = '#fff'
    ctx.textAlign = 'center'
    ctx.font = 'bold 24px sans-serif'
    ctx.fillText(STATION_STATUS_LABEL[st.status], 430, 38, 126)
    ctx.textAlign = 'left'
    drawBody(ctx, st)
    texture.needsUpdate = true
  }
  return { update, dispose: () => texture.dispose() }
}

export function drawProgress(ctx: CanvasRenderingContext2D, x: number, y: number, width: number, value: number): void {
  ctx.fillStyle = SCREEN_PANEL
  ctx.fillRect(x, y, width, 26)
  ctx.fillStyle = '#2fb6ff'
  ctx.fillRect(x, y, width * value, 26)
}
