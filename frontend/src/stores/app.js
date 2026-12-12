import { defineStore } from 'pinia'
import { getSite } from '@/api'

const THEME_KEY = 'minispeed_theme'
const COLOR_THEME_KEY = 'minispeed_color_theme'
const COLOR_THEMES = ['teal', 'ocean', 'sunset', 'violet', 'sakura']
const THEME_BG = {
  teal: '/hero-bg.webp',
  ocean: '/themes/ocean.webp',
  sunset: '/themes/sunset.webp',
  violet: '/themes/violet.webp',
  sakura: '/themes/sakura.webp'
}

export const useAppStore = defineStore('app', {
  state: () => ({
    site: null,
    loading: false,
    theme: localStorage.getItem(THEME_KEY) || 'light',
    colorTheme: localStorage.getItem(COLOR_THEME_KEY) || 'teal'
  }),
  getters: {
    settings: (state) => state.site?.settings || {},
    stats: (state) => state.site?.stats || {},
    siteName: (state) => state.site?.settings?.site_name || '极简快传',
    maxFileMb: (state) => state.site?.settings?.max_file_size_mb || 10240
  },
  actions: {
    async bootstrap() {
      this.applyTheme(this.theme)
      this.watchSettings()
      if (this.site) {
        this.applyLayout()
        return
      }
      if (this.loading) return
      this.loading = true
      try {
        this.site = await getSite()
        this.applyLayout()
      } catch (error) {
        console.warn('站点信息加载失败', error)
      } finally {
        this.loading = false
      }
    },
    watchSettings() {
      if (window.__minispeedSettingsWatch) return
      window.__minispeedSettingsWatch = true
      window.addEventListener('storage', (event) => {
        if (event.key === 'minispeed_settings_version') {
          this.refreshSite().catch(() => {})
        }
      })
    },
    async refreshSite() {
      this.site = await getSite()
      this.applyLayout()
    },
    applyLayout() {
      const config = this.site?.settings || {}
      const full = config.portal_width_mode === 'full'
      const width = Math.min(1920, Math.max(960, Number(config.portal_width_px) || 1200))
      const root = document.documentElement
      root.dataset.portalWidth = full ? 'full' : 'fixed'
      root.style.setProperty('--site-max-width', full ? '100%' : `${width}px`)

      // 毛玻璃：模糊半径、背景不透明度、饱和度均由后台配置
      const clamp = (value, min, max, fallback) => {
        const number = Number(value)
        return Number.isFinite(number) ? Math.min(max, Math.max(min, number)) : fallback
      }
      const blur = clamp(config.glass_blur, 0, 60, 26)
      const opacity = clamp(config.glass_opacity, 10, 100, 56)
      const saturation = clamp(config.glass_saturation, 80, 240, 175)
      root.style.setProperty('--glass-blur', `${blur}px`)
      root.style.setProperty('--glass-alpha', String(opacity / 100))
      root.style.setProperty('--glass-saturate', `${saturation}%`)

      // 门户配色主题：用户未手动选择时跟随后台默认主题
      const savedColor = localStorage.getItem(COLOR_THEME_KEY)
      this.applyColorTheme(savedColor || config.portal_theme || 'teal', false)
      this.applyHeroImage()
    },
    applyColorTheme(name, persist = false) {
      const key = COLOR_THEMES.includes(name) ? name : 'teal'
      this.colorTheme = key
      document.documentElement.dataset.theme = key
      if (persist) localStorage.setItem(COLOR_THEME_KEY, key)
      this.applyHeroImage()
    },
    setColorTheme(name) {
      this.applyColorTheme(name, true)
    },
    applyHeroImage() {
      const config = this.site?.settings || {}
      const url = config[`hero_bg_${this.colorTheme}`] || THEME_BG[this.colorTheme] || THEME_BG.teal
      document.documentElement.style.setProperty('--hero-image', `url("${url}")`)
    },
    applyTheme(theme) {
      this.theme = theme
      localStorage.setItem(THEME_KEY, theme)
      document.documentElement.classList.toggle('dark', theme === 'dark')
      this.applyColorTheme(this.colorTheme, false)
    },
    toggleTheme() {
      this.applyTheme(this.theme === 'dark' ? 'light' : 'dark')
    }
  }
})
