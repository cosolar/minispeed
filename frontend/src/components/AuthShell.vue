<template>
  <section class="auth-page">
    <div class="auth-aurora" aria-hidden="true"></div>
    <div class="container auth-grid">
      <aside class="auth-aside">
        <span class="kicker"><i></i>{{ eyebrow }}</span>
        <h1>把文件交出去，<br />把隐私留下来。</h1>
        <p>
          一个为小团队和个人准备的私密传输柜。登录后，你发出的每一份文件都会留在自己的历史里，随时回来查看、复制或销毁。
        </p>
        <ul>
          <li v-for="item in points" :key="item"><span></span>{{ item }}</li>
        </ul>
        <div class="aside-orbit orbit-a"></div>
        <div class="aside-orbit orbit-b"></div>
        <div class="aside-chip">
          <el-icon><Promotion /></el-icon>
          <span>提取码取件 · 到期自动销毁</span>
        </div>
      </aside>

      <div class="auth-panel">
        <div class="panel-head">
          <span class="panel-eyebrow">{{ title }}</span>
          <h2>{{ heading }}</h2>
          <p>{{ subtitle }}</p>
        </div>
        <slot />
      </div>
    </div>
  </section>
</template>

<script setup>
import { Promotion } from '@element-plus/icons-vue'

defineProps({
  eyebrow: { type: String, default: 'PRIVATE FILE DELIVERY' },
  title: { type: String, default: 'WELCOME BACK' },
  heading: { type: String, default: '登录你的快传账号' },
  subtitle: { type: String, default: '登录后可查看上传历史，匿名使用则不会留存个人记录。' }
})

const points = [
  '文件加密落盘，提取码只存哈希',
  '登录后的传输记录集中可查',
  '到期或阅后即焚，自动清理'
]
</script>

<style scoped>
.auth-page {
  position: relative;
  min-height: calc(100vh - 70px);
  padding: 46px 0 64px;
  overflow: hidden;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.auth-page::before {
  content: '';
  position: absolute;
  inset: -40px;
  z-index: -2;
  background: url('/hero-bg.webp') center 32% / cover no-repeat;
  filter: blur(12px) saturate(128%);
  transform: scale(1.04);
  opacity: 0.72;
}

.auth-page::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: -1;
  background:
    radial-gradient(800px 520px at 14% 22%, rgba(255, 255, 255, 0.74), transparent 68%),
    linear-gradient(
      110deg,
      rgb(var(--hero-veil-rgb) / 0.82),
      rgb(var(--hero-veil-rgb) / 0.36) 52%,
      rgb(var(--brand-rgb) / 0.18)
    );
}

html.dark .auth-page::before {
  opacity: 0.34;
  filter: blur(16px) saturate(110%) brightness(0.7);
}

html.dark .auth-page::after {
  background: linear-gradient(115deg, rgba(7, 22, 20, 0.9), rgba(7, 22, 20, 0.62));
}

.auth-aurora {
  position: absolute;
  z-index: -1;
  width: 560px;
  height: 560px;
  right: -140px;
  top: -120px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(116, 201, 197, 0.34), transparent 65%);
  filter: blur(20px);
  animation: breathe 12s ease-in-out infinite alternate;
}

.auth-grid {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: 1.02fr 0.98fr;
  align-items: stretch;
  max-width: 1080px;
}

.auth-aside {
  position: relative;
  overflow: hidden;
  padding: 52px 48px;
  border-radius: 28px 0 0 28px;
  color: #eafffb;
  background:
    radial-gradient(520px 320px at 100% 0%, rgba(116, 201, 197, 0.34), transparent 64%),
    linear-gradient(148deg, var(--brand-900) 0%, var(--brand-700) 48%, var(--brand-500) 100%);
  box-shadow: 0 40px 80px -50px rgba(8, 70, 65, 0.8);
}

/* 暗色下品牌色阶会反向变浅，此处固定深色底，保证白色文案可读 */
html.dark .auth-aside {
  background:
    radial-gradient(520px 320px at 100% 0%, rgba(116, 201, 197, 0.2), transparent 64%),
    linear-gradient(148deg, #08211f 0%, #0d3b39 48%, #12605c 100%);
  box-shadow: 0 40px 80px -50px rgba(0, 0, 0, 0.9);
}

.kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 1.8px;
  color: rgba(224, 255, 250, 0.72);
}

.kicker i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #74c9c5;
  box-shadow: 0 0 0 4px rgba(116, 201, 197, 0.16);
}

.auth-aside h1 {
  margin-top: 34px;
  font-size: clamp(30px, 3vw, 40px);
  line-height: 1.32;
  letter-spacing: -0.8px;
  color: #fff;
}

.auth-aside p {
  margin-top: 18px;
  max-width: 390px;
  font-size: 13.5px;
  line-height: 1.95;
  color: rgba(226, 255, 250, 0.74);
}

.auth-aside ul {
  margin: 28px 0 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 11px;
  font-size: 12.5px;
  color: rgba(235, 255, 251, 0.9);
}

.auth-aside li {
  display: flex;
  align-items: center;
  gap: 9px;
}

.auth-aside li span {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #8ddbd6;
  box-shadow: 0 0 0 3px rgba(141, 219, 214, 0.12);
}

.aside-chip {
  position: absolute;
  left: 48px;
  bottom: 34px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 14px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: rgba(255, 255, 255, 0.09);
  backdrop-filter: blur(14px);
  font-size: 11.5px;
  color: rgba(236, 255, 252, 0.86);
}

.aside-orbit {
  position: absolute;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.12);
  pointer-events: none;
}

.orbit-a {
  width: 360px;
  height: 360px;
  right: -160px;
  bottom: -120px;
}

.orbit-b {
  width: 540px;
  height: 540px;
  right: -250px;
  bottom: -210px;
  border-color: rgba(255, 255, 255, 0.07);
}

.auth-panel {
  padding: 50px 46px 42px;
  border-radius: 0 28px 28px 0;
  border: 1px solid var(--glass-border);
  border-left: 0;
  background: var(--glass-strong);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  box-shadow: 0 40px 80px -46px rgba(8, 70, 65, 0.45);
}

.panel-eyebrow {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 1.7px;
  color: var(--brand-600);
}

.panel-head h2 {
  margin-top: 12px;
  font-size: 25px;
  letter-spacing: -0.4px;
  color: var(--ink-900);
}

.panel-head p {
  margin-top: 8px;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--ink-500);
}

@keyframes breathe {
  from {
    transform: translate3d(0, 0, 0) scale(1);
  }
  to {
    transform: translate3d(-24px, 18px, 0) scale(1.08);
  }
}

@media (max-width: 900px) {
  .auth-page {
    padding: 24px 0 40px;
  }
  .auth-grid {
    grid-template-columns: 1fr;
    max-width: 520px;
  }
  .auth-aside {
    display: none;
  }
  .auth-panel {
    border-radius: 24px;
    border-left: 1px solid var(--glass-border);
    padding: 34px 26px 30px;
  }
}
</style>
