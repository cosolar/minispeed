<template>
  <div>
    <PageHero
      eyebrow="功能特性"
      title="不是又一个网盘，而是一个更轻的传输柜"
      subtitle="保留「输入提取码取件」的极简体验，同时把加密、去重、审计、清理这些工程能力做扎实。"
    />

    <div class="container body">
      <div class="grid">
        <article v-for="item in features" :key="item.title" class="surface feat">
          <div class="icon" :class="item.tone">
            <el-icon :size="22"><component :is="item.icon" /></el-icon>
          </div>
          <h3>{{ item.title }}</h3>
          <p>{{ item.desc }}</p>
          <span class="tag">{{ item.tag }}</span>
        </article>
      </div>

      <section class="split">
        <div class="surface panel">
          <h2 class="card-title"><span class="bar"></span>技术栈</h2>
          <ul class="stack">
            <li><strong>后端</strong><span>FastAPI · SQLAlchemy 2 · APScheduler</span></li>
            <li><strong>数据库</strong><span>SQLite 默认，MySQL 可切换</span></li>
            <li><strong>前端</strong><span>Vue 3 · Vite · Element Plus · ECharts</span></li>
            <li><strong>加密</strong><span>AES-256-GCM 分块加密 · HKDF 密钥派生</span></li>
            <li><strong>部署</strong><span>Docker 多阶段构建 · Nginx 反向代理</span></li>
          </ul>
        </div>
        <div class="surface panel">
          <h2 class="card-title"><span class="bar"></span>适合这些场景</h2>
          <ul class="scenes">
            <li v-for="scene in scenes" :key="scene">
              <el-icon color="var(--brand-500)"><CircleCheck /></el-icon>
              {{ scene }}
            </li>
          </ul>
        </div>
      </section>

      <section class="compare surface">
        <div class="compare-head">
          <h2>和「直接把文件发过去」有什么不同？</h2>
          <p>不依赖聊天工具的文件大小限制，也不需要对方登录任何账号。</p>
        </div>
        <div class="rows">
          <div v-for="row in rows" :key="row.label" class="row">
            <span>{{ row.label }}</span>
            <span class="bad">{{ row.chat }}</span>
            <span class="good">{{ row.us }}</span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import {
  CircleCheck,
  Cpu,
  Files,
  Key,
  Lock,
  Odometer,
  Refresh
} from '@element-plus/icons-vue'
import PageHero from '@/components/PageHero.vue'

const features = [
  {
    icon: Lock,
    tone: 'mint',
    title: '信封式加密存储',
    desc: '文件落盘前用 AES-256-GCM 分块加密，每个文件独立随机密钥，再由主密钥包裹保存。',
    tag: '零明文落盘'
  },
  {
    icon: Odometer,
    tone: 'blue',
    title: '秒传与内容去重',
    desc: '按 SHA-256 内容寻址，相同文件只保留一份密文，再次上传瞬间完成并生成新的提取码。',
    tag: '省空间'
  },
  {
    icon: Key,
    tone: 'violet',
    title: '提取码不可反查',
    desc: '库中只存 HMAC 索引与加密密文，不保存明文提取码，泄露数据库也无法批量取件。',
    tag: '防撞库'
  },
  {
    icon: Refresh,
    tone: 'amber',
    title: '自动清理与阅后即焚',
    desc: '按有效期与取件次数自动销毁，响应结束后立即释放密文，清理任务留有执行日志。',
    tag: '自动销毁'
  },
  {
    icon: Files,
    tone: 'green',
    title: '分片上传与断点续传',
    desc: '大文件按 4MB 分片上传，失败后可继续未完成的分片，弱网环境也能稳定传完。',
    tag: '大文件友好'
  },
  {
    icon: Cpu,
    tone: 'rose',
    title: '可观察的管理后台',
    desc: '传输记录、存储占用、流量趋势、安全审计、系统设置集中在一个轻量后台里。',
    tag: '自托管'
  }
]

const scenes = [
  '给同事传一份不便走 IM 的设计稿或数据集',
  '在会议室电脑与个人设备之间快速搬运文件',
  '把一段配置、日志或文本临时分享给外部同学',
  '内网或私有云环境中搭建自己的文件中转站'
]

const rows = [
  { label: '文件大小', chat: '受平台限制，常被压缩', us: '按部署磁盘容量，可到 GB 级' },
  { label: '是否需要账号', chat: '双方都要登录', us: '无需注册，6 位提取码即可' },
  { label: '有效期控制', chat: '长期留在聊天记录里', us: '按小时/天设置，到期自动销毁' },
  { label: '数据归属', chat: '存放在第三方平台', us: '部署在自己的服务器与磁盘' }
]
</script>

<style scoped>
.body {
  padding: 40px 0 10px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.feat {
  position: relative;
  padding: 26px 24px 30px;
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.feat:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-card);
}

.icon {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  margin-bottom: 16px;
}

.icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.icon.blue {
  background: rgba(56, 189, 248, 0.13);
  color: #0284c7;
}
.icon.violet {
  background: rgba(139, 92, 246, 0.12);
  color: #7c3aed;
}
.icon.amber {
  background: rgba(245, 158, 11, 0.14);
  color: #d97706;
}
.icon.green {
  background: rgba(34, 197, 94, 0.12);
  color: #16a34a;
}
.icon.rose {
  background: rgba(244, 63, 94, 0.1);
  color: #e11d48;
}

.feat h3 {
  font-size: 16px;
  margin-bottom: 8px;
}

.feat p {
  font-size: 13px;
  line-height: 1.8;
  color: var(--ink-500);
  min-height: 66px;
}

.tag {
  display: inline-block;
  margin-top: 12px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  color: var(--brand-700);
  background: var(--brand-50);
}

.split {
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  gap: 18px;
  margin-top: 18px;
}

.panel {
  padding: 26px 28px;
}

.stack,
.scenes {
  list-style: none;
  margin: 18px 0 0;
  padding: 0;
}

.stack li {
  display: flex;
  gap: 16px;
  padding: 11px 0;
  border-bottom: 1px dashed var(--line);
  font-size: 13.5px;
}

.stack li:last-child {
  border-bottom: none;
}

.stack strong {
  width: 64px;
  color: var(--ink-400);
  font-weight: 500;
  flex: 0 0 auto;
}

.stack span {
  color: var(--ink-800);
}

.scenes li {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 0;
  font-size: 13.5px;
  color: var(--ink-700);
  line-height: 1.7;
}

.compare {
  margin-top: 18px;
  padding: 26px 28px 18px;
}

.compare-head h2 {
  font-size: 18px;
}

.compare-head p {
  margin-top: 6px;
  font-size: 13px;
  color: var(--ink-500);
}

.rows {
  margin-top: 18px;
}

.row {
  display: grid;
  grid-template-columns: 120px 1fr 1fr;
  gap: 16px;
  padding: 12px 0;
  border-top: 1px dashed var(--line);
  font-size: 13px;
  align-items: center;
}

.row > span:first-child {
  color: var(--ink-400);
}

.bad {
  color: var(--ink-500);
  text-decoration: line-through;
  text-decoration-color: rgba(148, 163, 163, 0.5);
}

.good {
  color: var(--brand-700);
  font-weight: 500;
}

@media (max-width: 960px) {
  .grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .split {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .grid {
    grid-template-columns: 1fr;
  }
  .row {
    grid-template-columns: 90px 1fr;
  }
  .row .good {
    grid-column: 2;
  }
}
</style>
