<template>
  <router-link to="/" class="brand" :class="{ compact, light }">
    <span class="mark" :style="{ width: size + 'px', height: size + 'px' }">
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <defs>
          <linearGradient :id="gradId" x1="8" y1="56" x2="56" y2="8" gradientUnits="userSpaceOnUse">
            <stop style="stop-color: var(--brand-500)" />
            <stop offset="0.55" style="stop-color: var(--brand-400)" />
            <stop offset="1" style="stop-color: var(--brand-300)" />
          </linearGradient>
        </defs>
        <path
          d="M57.4 8.3 6.9 27.9c-2.9 1.1-2.8 5.1.1 6.1l11.5 3.8 4.2 12.7c.9 2.7 4.5 3.3 6.2 1l6.1-8 10.7 7.8c1.9 1.4 4.6.4 5.1-1.9l7-34.1c.5-2.7-2.2-4.8-4.7-3.8ZM51 15l-23.6 20.8c-.4.3-.6.8-.7 1.2l-1.5 7.1-3.1-9.2L51 15Z"
          :fill="`url(#${gradId})`"
        />
      </svg>
    </span>
    <span class="word" v-if="!iconOnly">
      <strong>{{ siteName }}</strong>
      <small v-if="subtitle">MiniSpeed</small>
    </span>
  </router-link>
</template>

<script setup>
import { computed } from 'vue'
import { useAppStore } from '@/stores/app'

defineProps({
  size: { type: Number, default: 38 },
  subtitle: { type: Boolean, default: false },
  compact: { type: Boolean, default: false },
  light: { type: Boolean, default: false },
  iconOnly: { type: Boolean, default: false }
})
const app = useAppStore()
const siteName = computed(() => app.siteName)
const gradId = computed(() => `plane-${Math.random().toString(36).slice(2, 9)}`)
</script>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  user-select: none;
}

.mark {
  display: inline-flex;
  transition: transform 0.3s ease;
}

.brand:hover .mark {
  transform: rotate(-6deg) translateY(-1px);
}

.word {
  display: flex;
  flex-direction: column;
  line-height: 1.05;
}

.word strong {
  font-family:
    'MiniSpeed Logo', 'HarmonyOS Sans SC', 'MiSans', 'Alibaba PuHuiTi 3.0', 'Source Han Sans SC',
    'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 23px;
  font-weight: 400;
  letter-spacing: 0.6px;
  line-height: 1;
  color: var(--ink-900);
  -webkit-font-smoothing: antialiased;
  text-rendering: geometricPrecision;
  transition: color 0.2s ease;
}

.brand:hover .word strong {
  color: var(--brand-700);
}

.word small {
  font-size: 10px;
  letter-spacing: 2.4px;
  color: var(--ink-400);
  text-transform: uppercase;
  margin-top: 4px;
}

.brand.compact .word strong {
  font-size: 17px;
}

.brand.light .word strong {
  color: #ffffff;
}

.brand.light .word small {
  color: rgba(214, 255, 247, 0.6);
}
</style>
