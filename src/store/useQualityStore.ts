import { create } from 'zustand'

/** 실제로 적용되는 화면 품질 */
export type Quality = 'high' | 'basic'
/** 사용자가 고른 값. 자동이면 이 PC의 속도를 재서 정한다 */
export type QualitySetting = 'auto' | Quality

const SETTING_KEY = 'factory-twin.quality'
/** 자동 측정에서 느리다고 판정된 PC는 다음 접속부터 바로 기본 품질로 시작한다 */
const AUTO_KEY = 'factory-twin.quality.auto'

// 저장소가 막힌 브라우저(사생활 보호 설정 등)에서도 화면은 떠야 한다
function load(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
function save(key: string, value: string | null): void {
  try {
    if (value === null) localStorage.removeItem(key)
    else localStorage.setItem(key, value)
  } catch {
    // 저장하지 못하면 이번 접속에만 적용한다
  }
}

interface QualityStore {
  setting: QualitySetting
  quality: Quality
  /** 자동을 다시 고르면 고품질부터 새로 측정한다 */
  setSetting: (setting: QualitySetting) => void
  /** 자동 측정 결과 이 PC에는 고품질이 무거울 때 호출한다 */
  reportSlow: () => void
}

function initial(): Pick<QualityStore, 'setting' | 'quality'> {
  const saved = load(SETTING_KEY)
  if (saved === 'high' || saved === 'basic') return { setting: saved, quality: saved }
  return { setting: 'auto', quality: load(AUTO_KEY) === 'basic' ? 'basic' : 'high' }
}

export const useQualityStore = create<QualityStore>((set, get) => ({
  ...initial(),
  setSetting: (setting) => {
    save(SETTING_KEY, setting)
    if (setting === 'auto') save(AUTO_KEY, null)
    set({ setting, quality: setting === 'auto' ? 'high' : setting })
  },
  reportSlow: () => {
    if (get().setting !== 'auto') return
    save(AUTO_KEY, 'basic')
    set({ quality: 'basic' })
  },
}))
