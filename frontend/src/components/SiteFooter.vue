<template>
  <footer class="site-footer">
    <div class="container foot">
      <div class="left">
        <SiteLogo :size="30" />
        <p>一款开源免费的文件快递柜，让文件传输更简单。</p>
      </div>
      <div class="links">
        <router-link to="/features">功能特性</router-link>
        <router-link to="/help">使用帮助</router-link>
        <router-link to="/faq">常见问题</router-link>
        <a href="https://github.com/cosolar/minispeed" target="_blank" rel="noopener">GitHub</a>
      </div>
    </div>
    <div class="container bottom">
      <span>© {{ year }} {{ app.siteName }} · 基于 AGPL-3.0 开源</span>
      <span class="dot">·</span>
      <span>文件加密存储，到期自动销毁</span>
    </div>
  </footer>
</template>

<script setup>
import { computed } from 'vue'
import SiteLogo from './SiteLogo.vue'
import { useAppStore } from '@/stores/app'

const app = useAppStore()
const year = computed(() => new Date().getFullYear())
</script>

<style scoped>
.site-footer {
  margin-top: 72px;
  padding: 40px 0 26px;
  border-top: 1px solid var(--line);
  background: linear-gradient(180deg, transparent, rgb(var(--brand-rgb) / 0.045));
}

.foot {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 24px;
  flex-wrap: wrap;
}

.left p {
  margin-top: 10px;
  font-size: 13px;
  color: var(--ink-500);
}

.links {
  display: flex;
  gap: 22px;
  font-size: 13.5px;
  color: var(--ink-500);
  padding-top: 8px;
}

.links a:hover {
  color: var(--brand-600);
}

.bottom {
  margin-top: 28px;
  padding-top: 18px;
  border-top: 1px dashed var(--line);
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 12.5px;
  color: var(--ink-400);
}

.dot {
  opacity: 0.6;
}
</style>
