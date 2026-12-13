<template>
  <div>
    <PageHero
      eyebrow="关于我们"
      title="把「传个文件」这件事做得更干净"
      subtitle="极简快传（MiniSpeed）是一个可自托管的文件与文本分享服务：没有账号体系，没有信息流，只有提取码和一份加密的文件。"
    />

    <div class="container body">
      <section class="surface story">
        <div class="story-copy">
          <h2>为什么做这个项目</h2>
          <p>
            日常协作里最频繁的一步，往往是把一个文件从 A 交到
            B：聊天工具压缩画质、邮箱限制大小、网盘要求对方注册登录。
            我们希望保留最简单的心智模型——<strong>把文件放进柜子，给对方一个取件码</strong>——同时把加密、去重、审计这些工程细节做完整。
          </p>
          <p>
            项目参考了 FileCodeBox
            的产品思路，但在存储与安全模型上做了不同选择：内容寻址去重、分块加密落盘、提取码不可反查、
            短时效下载票据、自动清理与安全审计。前端与后台也重新设计了视觉语言。
          </p>
        </div>
        <div class="stats">
          <div v-for="item in stats" :key="item.label" class="stat">
            <strong>{{ item.value }}</strong>
            <span>{{ item.label }}</span>
          </div>
        </div>
      </section>

      <div class="grid">
        <section class="surface card">
          <h2 class="card-title"><span class="bar"></span>技术栈</h2>
          <div class="chips">
            <span v-for="tech in techs" :key="tech" class="chip">{{ tech }}</span>
          </div>
          <p class="note">
            前后端分离，单容器或前后端双容器均可部署，默认 SQLite，可平滑切换 MySQL。
          </p>
        </section>

        <section class="surface card">
          <h2 class="card-title"><span class="bar"></span>开源与许可</h2>
          <p class="note">
            项目以 AGPL-3.0
            许可证开源，可自由自托管与二次开发。若你对外提供服务，请保留原作者署名与开源地址。
          </p>
          <div class="links">
            <a href="https://github.com/cosolar/minispeed" target="_blank" rel="noopener"
              >GitHub 仓库</a
            >
            <a href="https://github.com/cosolar/minispeed/issues" target="_blank" rel="noopener"
              >问题反馈</a
            >
            <a href="https://www.gnu.org/licenses/agpl-3.0.html" target="_blank" rel="noopener"
              >AGPL-3.0</a
            >
          </div>
        </section>
      </div>

      <section class="surface deploy">
        <div class="deploy-head">
          <div>
            <h2 class="card-title"><span class="bar"></span>30 秒部署</h2>
            <p>准备好 Docker 与一个持久化目录，即可在自己的服务器上跑起来。</p>
          </div>
          <button class="copy-code" type="button" @click="copy">
            <el-icon><CopyDocument /></el-icon> 复制命令
          </button>
        </div>
        <pre><code>git clone https://github.com/cosolar/minispeed.git
cd minispeed
cp .env.example .env
docker compose up -d</code></pre>
        <p class="tip">
          默认访问 http://localhost:8080 ，首次启动请使用 .env 中的管理员账号登录后台。
        </p>
      </section>
    </div>
  </div>
</template>

<script setup>
import PageHero from '@/components/PageHero.vue'

const stats = [
  { value: '6 位', label: '取件码长度' },
  { value: 'AES-256', label: '落盘加密' },
  { value: '0', label: '注册步骤' },
  { value: 'AGPL', label: '开源许可' }
]

const techs = [
  'FastAPI',
  'SQLAlchemy 2',
  'SQLite / MySQL',
  'APScheduler',
  'Vue 3',
  'Vite',
  'Element Plus',
  'ECharts',
  'Docker',
  'Nginx'
]

const command = `git clone https://github.com/cosolar/minispeed.git
cd minispeed
cp .env.example .env
docker compose up -d`

async function copy() {
  try {
    await navigator.clipboard.writeText(command)
    ElMessage.success('部署命令已复制')
  } catch {
    ElMessage.warning('复制失败，请手动选择命令')
  }
}
</script>

<style scoped>
.body {
  padding: 40px 0 10px;
}

.story {
  display: grid;
  grid-template-columns: 1.6fr 1fr;
  gap: 36px;
  padding: 32px 34px;
  align-items: center;
}

.story-copy h2 {
  font-size: 20px;
  margin-bottom: 14px;
}

.story-copy p {
  font-size: 14px;
  line-height: 2;
  color: var(--ink-500);
  margin-bottom: 12px;
}

.story-copy strong {
  color: var(--brand-700);
}

.stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.stat {
  padding: 18px 16px;
  border-radius: 16px;
  background: var(--grad-brand-soft);
  border: 1px solid var(--line);
  text-align: center;
}

.stat strong {
  display: block;
  font-size: 22px;
  color: var(--brand-700);
  letter-spacing: -0.4px;
}

.stat span {
  display: block;
  margin-top: 6px;
  font-size: 12px;
  color: var(--ink-500);
}

.grid {
  display: grid;
  grid-template-columns: 1.3fr 1fr;
  gap: 18px;
  margin-top: 18px;
}

.card {
  padding: 26px 28px;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}

.chip {
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 12.5px;
  color: var(--ink-700);
  background: var(--bg-soft);
  border: 1px solid var(--line);
}

.note {
  margin-top: 14px;
  font-size: 13px;
  line-height: 1.9;
  color: var(--ink-500);
}

.links {
  display: flex;
  gap: 18px;
  margin-top: 16px;
  font-size: 13.5px;
}

.links a {
  color: var(--brand-700);
  border-bottom: 1px dashed rgb(var(--brand-rgb) / 0.4);
  padding-bottom: 2px;
}

.deploy {
  margin-top: 18px;
  padding: 26px 28px;
}

.deploy-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.deploy-head p {
  margin-top: 8px;
  font-size: 13px;
  color: var(--ink-500);
}

.copy-code {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--line-strong);
  background: var(--card);
  border-radius: 9px;
  padding: 8px 12px;
  font-size: 12.5px;
  color: var(--ink-700);
  cursor: pointer;
}

pre {
  margin: 18px 0 14px;
  padding: 18px 20px;
  border-radius: 14px;
  background: #0e2422;
  color: #d3efed;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12.5px;
  line-height: 1.9;
  overflow: auto;
}

.tip {
  font-size: 12.5px;
  color: var(--ink-400);
}

@media (max-width: 900px) {
  .story,
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
