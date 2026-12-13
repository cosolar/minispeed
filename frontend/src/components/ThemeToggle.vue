<template>
  <button
    class="theme-toggle"
    :class="{ 'is-dark': isDark }"
    type="button"
    role="switch"
    :aria-checked="isDark"
    :title="isDark ? '切换到浅色模式' : '切换到深色模式'"
    @click="app.toggleTheme()"
  >
    <el-icon class="ghost ghost-sun"><Sunny /></el-icon>
    <el-icon class="ghost ghost-moon"><Moon /></el-icon>
    <span class="thumb">
      <el-icon><Sunny v-if="!isDark" /><Moon v-else /></el-icon>
    </span>
  </button>
</template>

<script setup>
import { computed } from 'vue'
import { Moon, Sunny } from '@element-plus/icons-vue'

import { useAppStore } from '../stores/app'

const app = useAppStore()
const isDark = computed(() => app.theme === 'dark')
</script>

<style scoped>
.theme-toggle {
  position: relative;
  flex: 0 0 auto;
  width: 60px;
  height: 32px;
  padding: 0;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  background: linear-gradient(120deg, rgb(var(--brand-rgb) / 0.34), rgb(var(--brand-rgb) / 0.12));
  box-shadow:
    inset 0 1px 2px rgba(255, 255, 255, 0.9),
    0 8px 20px -14px rgb(var(--brand-deep-rgb) / 0.75);
  cursor: pointer;
  transition:
    background 0.35s ease,
    border-color 0.35s ease,
    box-shadow 0.35s ease,
    transform 0.2s ease;
}

.theme-toggle:hover {
  transform: translateY(-1px);
  box-shadow:
    inset 0 1px 2px rgba(255, 255, 255, 0.9),
    0 12px 24px -14px rgb(var(--brand-deep-rgb) / 0.7);
}

.theme-toggle.is-dark {
  border-color: rgba(255, 255, 255, 0.14);
  background: linear-gradient(120deg, rgb(var(--brand-rgb) / 0.3), rgb(var(--brand-rgb) / 0.1));
  box-shadow:
    inset 0 1px 2px rgba(255, 255, 255, 0.14),
    0 0 0 3px rgb(var(--brand-rgb) / 0.08),
    0 8px 20px -14px rgba(0, 0, 0, 0.8);
}

.theme-toggle.is-dark:hover {
  box-shadow:
    inset 0 1px 2px rgba(255, 255, 255, 0.14),
    0 0 0 3px rgb(var(--brand-rgb) / 0.14),
    0 12px 24px -14px rgba(0, 0, 0, 0.8);
}

.thumb {
  position: absolute;
  top: 3px;
  left: 3px;
  z-index: 1;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 13px;
  color: var(--brand-600);
  background: #fff;
  box-shadow:
    0 2px 6px rgb(var(--brand-deep-rgb) / 0.3),
    0 0 0 1px rgba(255, 255, 255, 0.7) inset;
  transition:
    transform 0.38s cubic-bezier(0.34, 1.42, 0.5, 1),
    background 0.3s ease,
    color 0.3s ease,
    box-shadow 0.3s ease;
}

.theme-toggle.is-dark .thumb {
  transform: translateX(28px);
  color: var(--brand-300);
  background: #10201f;
  box-shadow:
    0 2px 8px rgba(0, 0, 0, 0.55),
    0 0 0 1px rgba(255, 255, 255, 0.1) inset;
}

.ghost {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  font-size: 12px;
  transition: opacity 0.3s ease;
}

.ghost-sun {
  left: 10px;
  color: var(--brand-600);
  opacity: 0;
}

.ghost-moon {
  right: 10px;
  color: var(--brand-600);
  opacity: 0.45;
}

.theme-toggle.is-dark .ghost-sun {
  opacity: 0.55;
}

.theme-toggle.is-dark .ghost-moon {
  opacity: 0;
}
</style>
