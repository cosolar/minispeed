<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>关于项目</h2>
        <p>版本信息、运行环境、数据库与存储状态，以及开源地址。</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Refresh" @click="load">刷新</el-button>
      </div>
    </div>

    <section class="hero-card">
      <div class="hero-brand">
        <SiteLogo :size="46" :subtitle="true" />
        <div class="ver-line">
          <el-tag effect="dark" type="success" round>v{{ info?.app.version || '2027.1.2' }}</el-tag>
          <span>AGPL-3.0</span>
          <span>自托管</span>
        </div>
        <p>一个把「加密落盘、内容去重、自动销毁」做进提取码取件流程的轻量文件快递柜。</p>
      </div>
      <div class="hero-actions">
        <a class="btn-grad" :href="info?.links.repository || '#'" target="_blank" rel="noopener">
          <el-icon><Star /></el-icon> 开源仓库
        </a>
        <router-link to="/" target="_blank" class="ghost">打开前台</router-link>
      </div>
    </section>

    <el-alert
      v-for="warning in info?.warnings || []"
      :key="warning"
      :title="warning"
      type="warning"
      show-icon
      :closable="false"
      class="warn"
    />

    <div class="grid">
      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>运行环境</div>
        </div>
        <div class="kv">
          <div>
            <span>应用版本</span><strong>v{{ info?.app.version }}</strong>
          </div>
          <div>
            <span>Python</span><strong>{{ info?.app.python }}</strong>
          </div>
          <div>
            <span>操作系统</span><strong>{{ info?.app.platform }}</strong>
          </div>
          <div>
            <span>进程 PID</span><strong>{{ info?.app.pid }}</strong>
          </div>
          <div>
            <span>启动时间</span><strong>{{ formatDate(info?.app.started_at) }}</strong>
          </div>
          <div>
            <span>已运行</span><strong>{{ formatDuration(info?.app.uptime_seconds) }}</strong>
          </div>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>数据库</div>
        </div>
        <div class="kv">
          <div>
            <span>数据库类型</span><strong>{{ info?.database.dialect }}</strong>
          </div>
          <div>
            <span>连接地址</span
            ><strong class="db-url" :title="info?.database.url">{{ info?.database.url }}</strong>
          </div>
          <div>
            <span>传输记录</span><strong>{{ formatNumber(info?.database.shares) }}</strong>
          </div>
          <div>
            <span>密文文件</span><strong>{{ formatNumber(info?.database.blobs) }}</strong>
          </div>
          <div>
            <span>审计日志</span><strong>{{ formatNumber(info?.database.audit_logs) }}</strong>
          </div>
          <div>
            <span>管理员</span><strong>{{ info?.database.admins }}</strong>
          </div>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>存储</div>
        </div>
        <div class="kv">
          <div>
            <span>磁盘占用</span><strong>{{ info?.storage.disk_percent }}%</strong>
          </div>
          <div>
            <span>磁盘已用</span><strong>{{ formatBytes(info?.storage.disk_used) }}</strong>
          </div>
          <div>
            <span>密文实际大小</span><strong>{{ formatBytes(info?.storage.stored_bytes) }}</strong>
          </div>
          <div>
            <span>明文总大小</span><strong>{{ formatBytes(info?.storage.blob_bytes) }}</strong>
          </div>
          <div>
            <span>自动清理</span><strong>{{ info?.cleanup.enabled ? '已启用' : '已停用' }}</strong>
          </div>
          <div>
            <span>下次清理</span
            ><strong>{{
              info?.cleanup.next_run ? formatDate(info.cleanup.next_run) : '未调度'
            }}</strong>
          </div>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>技术栈</div>
        </div>
        <div class="tech">
          <span v-for="item in techs" :key="item">{{ item }}</span>
        </div>
        <p class="tech-note">
          前端 Vue 3 + Element Plus，后端 FastAPI + SQLAlchemy，定时任务使用 APScheduler， 文件以
          AES-256-GCM 分块加密后落盘，数据库仅保存被主密钥包裹的文件密钥。
        </p>
      </section>
    </div>

    <section class="panel-card block">
      <div class="block-head">
        <div class="card-title"><span class="bar"></span>部署命令</div>
        <button class="copy-btn" type="button" @click="copyCommand">
          <el-icon><CopyDocument /></el-icon> 复制
        </button>
      </div>
      <pre class="code">{{ command }}</pre>
      <div class="links">
        <a :href="info?.links.repository" target="_blank" rel="noopener">GitHub 仓库</a>
        <a :href="`${info?.links.repository}/issues`" target="_blank" rel="noopener">问题反馈</a>
        <a href="https://www.gnu.org/licenses/agpl-3.0.html" target="_blank" rel="noopener"
          >AGPL-3.0 许可证</a
        >
      </div>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { CopyDocument, Refresh, Star } from '@element-plus/icons-vue'
import SiteLogo from '@/components/SiteLogo.vue'
import { adminSystem } from '@/api'
import { formatBytes, formatDate, formatDuration, formatNumber } from '@/utils/format'

const info = ref(null)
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

async function load() {
  try {
    info.value = await adminSystem()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function copyCommand() {
  try {
    await navigator.clipboard.writeText(command)
    ElMessage.success('部署命令已复制')
  } catch {
    ElMessage.warning('复制失败')
  }
}

onMounted(load)
</script>

<style scoped>
.hero-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
  padding: 24px 26px;
  border-radius: 18px;
  border: 1px solid var(--line);
  background:
    radial-gradient(500px 240px at 92% 0%, rgba(67, 176, 172, 0.18), transparent 70%), var(--card);
}

.ver-line {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 14px;
  font-size: 11.5px;
  color: var(--ink-400);
}

.hero-brand p {
  margin-top: 10px;
  max-width: 560px;
  font-size: 12.5px;
  line-height: 1.8;
  color: var(--ink-500);
}

.hero-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.hero-actions .btn-grad {
  height: 40px;
  padding: 0 18px;
  border-radius: 11px;
  font-size: 13px;
}

.ghost {
  height: 40px;
  padding: 0 16px;
  border-radius: 11px;
  border: 1px solid var(--line-strong);
  display: inline-flex;
  align-items: center;
  font-size: 13px;
  color: var(--ink-700);
}

.warn {
  border-radius: 12px;
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.block-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 15px 18px;
  border-bottom: 1px solid var(--line);
}

.kv {
  padding: 8px 18px 14px;
}

.kv > div {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  padding: 9px 0;
  border-bottom: 1px dashed var(--line);
  font-size: 12.5px;
}

.kv > div:last-child {
  border-bottom: none;
}

.kv span {
  color: var(--ink-400);
  flex: 0 0 auto;
}

.kv strong {
  color: var(--ink-800);
  font-weight: 500;
  text-align: right;
  min-width: 0;
}

.db-url {
  max-width: 68%;
  overflow: hidden;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 11.5px;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tech {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 16px 18px 8px;
}

.tech span {
  font-size: 11.5px;
  padding: 5px 11px;
  border-radius: 999px;
  background: var(--bg-soft);
  border: 1px solid var(--line);
  color: var(--ink-600, var(--ink-700));
}

.tech-note {
  padding: 6px 18px 18px;
  font-size: 11.5px;
  line-height: 1.85;
  color: var(--ink-400);
}

.copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--ink-500);
  font-size: 11.5px;
  padding: 5px 10px;
  border-radius: 8px;
  cursor: pointer;
}

.copy-btn:hover {
  color: var(--brand-600);
  border-color: var(--brand-200);
}

.code {
  margin: 16px 18px;
  padding: 16px 18px;
  border-radius: 12px;
  background: #0e2422;
  color: #d3efed;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  line-height: 1.9;
  overflow: auto;
}

.links {
  display: flex;
  gap: 20px;
  padding: 0 18px 18px;
  font-size: 12px;
}

.links a {
  color: var(--brand-700);
  border-bottom: 1px dashed rgb(var(--brand-rgb) / 0.4);
}

@media (max-width: 900px) {
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
