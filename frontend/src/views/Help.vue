<template>
  <div>
    <PageHero
      eyebrow="使用帮助"
      title="像取快递一样取文件"
      subtitle="无需注册账号，上传后获得 6 位提取码，对方输入提取码即可下载。整个过程不超过三步。"
    />

    <div class="container body">
      <div class="steps">
        <div v-for="(step, index) in steps" :key="step.title" class="step surface">
          <span class="no">0{{ index + 1 }}</span>
          <div class="step-icon">
            <el-icon :size="22"><component :is="step.icon" /></el-icon>
          </div>
          <h3>{{ step.title }}</h3>
          <p>{{ step.desc }}</p>
        </div>
      </div>

      <div class="grid">
        <section class="surface card">
          <h2 class="card-title"><span class="bar"></span>发送文件</h2>
          <ol class="list">
            <li>在首页点击「选择文件上传」，或直接把文件拖拽到虚线区域。</li>
            <li>设置有效期与下载次数，需要保密时可开启上传口令或设置更短的有效期。</li>
            <li>上传完成后会得到 6 位提取码、取件链接与二维码，任选一种发给对方。</li>
            <li>在结果弹窗中可以随时「立即销毁」，提前让这次分享失效。</li>
          </ol>
        </section>

        <section class="surface card">
          <h2 class="card-title"><span class="bar"></span>提取文件</h2>
          <ol class="list">
            <li>打开首页，在「提取文件」输入框中填写 6 位提取码，点击「立即提取」。</li>
            <li>也可以直接扫描二维码，或打开分享链接，提取码会自动填入。</li>
            <li>文本分享会直接展示内容，可一键复制；文件分享点击「下载文件」即可。</li>
            <li>下载凭证有效期 5 分钟，过期后重新输入提取码即可再次获取。</li>
          </ol>
        </section>
      </div>

      <section class="surface card account">
        <h2 class="card-title"><span class="bar"></span>登录与账号</h2>
        <ul class="list">
          <li>不登录也能上传和取件，只是不会生成个人历史记录，提取码照常可以分享。</li>
          <li>管理员与普通用户使用同一个登录入口，管理员登录后右上角会多出「后台管理」。</li>
          <li>
            忘记密码时，在登录页点「忘记密码？」，用邮箱验证码即可重设；密码连续输错 3
            次也会自动切换为验证码登录。
          </li>
        </ul>
      </section>

      <section class="surface tip">
        <div class="tip-icon">
          <el-icon :size="22"><Lock /></el-icon>
        </div>
        <div>
          <h3>关于安全</h3>
          <p>
            所有文件在写入磁盘前都会使用 AES-256-GCM
            分块加密，数据库只保存被主密钥包裹的随机文件密钥。 提取码在数据库中仅以 HMAC
            索引与密文形式存在，即使数据库泄露也无法直接还原。
            分享到期或取件次数用尽后，密文文件会被自动销毁。
          </p>
        </div>
      </section>

      <div class="more">
        <router-link to="/faq" class="btn-grad more-btn"
          >查看常见问题 <el-icon><Right /></el-icon
        ></router-link>
        <router-link to="/features" class="ghost-btn">了解功能特性</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Download, Lock, Upload } from '@element-plus/icons-vue'
import PageHero from '@/components/PageHero.vue'

const steps = [
  { title: '上传内容', desc: '选择文件或粘贴文本，设置有效期与取件次数。', icon: Upload },
  { title: '获得提取码', desc: '系统生成 6 位提取码，并附取件链接与二维码。', icon: Lock },
  { title: '对方取件', desc: '输入提取码即可下载，到期自动销毁。', icon: Download }
]
</script>

<style scoped>
.body {
  padding: 40px 0 10px;
}

.steps {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.step {
  position: relative;
  padding: 26px 24px;
  overflow: hidden;
}

.no {
  position: absolute;
  right: 18px;
  top: 10px;
  font-size: 42px;
  font-weight: 800;
  color: var(--brand-100);
  letter-spacing: -2px;
}

html.dark .no {
  color: rgb(var(--brand-rgb) / 0.12);
}

.step-icon {
  width: 44px;
  height: 44px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  color: var(--brand-600);
  background: var(--brand-50);
  margin-bottom: 16px;
}

.step h3 {
  font-size: 16px;
  margin-bottom: 8px;
}

.step p {
  font-size: 13px;
  line-height: 1.75;
  color: var(--ink-500);
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  margin-top: 18px;
}

.card {
  padding: 26px 28px;
}

.account {
  margin-top: 18px;
}

.list {
  margin: 16px 0 0;
  padding-left: 18px;
  color: var(--ink-700);
  font-size: 14px;
  line-height: 2;
}

.list li::marker {
  color: var(--brand-500);
}

.tip {
  margin-top: 18px;
  padding: 24px 28px;
  display: flex;
  gap: 16px;
  align-items: flex-start;
  background: var(--grad-brand-soft);
}

.tip-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  background: var(--card);
  color: var(--brand-600);
  flex: 0 0 auto;
}

.tip h3 {
  font-size: 15px;
  margin-bottom: 8px;
}

.tip p {
  font-size: 13.5px;
  line-height: 1.9;
  color: var(--ink-600, var(--ink-500));
}

.more {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 26px;
}

.more-btn {
  height: 44px;
  padding: 0 22px;
  border-radius: 12px;
  font-size: 14px;
}

.ghost-btn {
  height: 44px;
  padding: 0 20px;
  border-radius: 12px;
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--line-strong);
  color: var(--ink-700);
  font-size: 14px;
}

.ghost-btn:hover {
  border-color: var(--brand-300);
  color: var(--brand-700);
}

@media (max-width: 860px) {
  .steps,
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
