<template>
  <div class="dashboard">
    <!-- Banner -->
    <section class="banner">
      <div class="banner-bg"></div>
      <div class="banner-veil"></div>
      <div class="banner-glow"></div>
      <div class="banner-content">
        <div class="banner-title">
          <span class="mini">MiniSpeed Console</span>
          <h1>{{ app.siteName }}</h1>
          <p>让文件传输更简单、更快捷、更安全</p>
        </div>
        <ul class="chips">
          <li v-for="chip in chips" :key="chip">
            <el-icon><CircleCheck /></el-icon>{{ chip }}
          </li>
        </ul>
      </div>
      <div class="banner-art">
        <div class="tile">
          <el-icon :size="44"><Promotion /></el-icon>
        </div>
      </div>
    </section>

    <!-- 指标 -->
    <section class="stat-grid">
      <article v-for="card in statCards" :key="card.label" class="stat-card surface">
        <div class="stat-top">
          <span class="stat-icon" :class="card.tone"
            ><el-icon :size="21"><component :is="card.icon" /></el-icon
          ></span>
          <span
            v-if="card.growth !== undefined && card.growth !== null"
            class="growth"
            :class="{ down: card.growth < 0 }"
          >
            <el-icon><Top v-if="card.growth >= 0" /><Bottom v-else /></el-icon>
            {{ Math.abs(card.growth) }}%
          </span>
          <span v-else-if="card.badge" class="badge-soft">{{ card.badge }}</span>
        </div>
        <strong class="value">{{ card.value }}</strong>
        <span class="label">{{ card.label }}</span>
        <span v-if="card.hint" class="hint">{{ card.hint }}</span>
        <div v-if="hasSpark(card.series)" class="spark-wrap">
          <Sparkline :values="card.series" :color="card.color" :width="96" :height="30" />
        </div>
      </article>
    </section>

    <!-- 趋势 + 最近记录 -->
    <section class="grid-main">
      <div class="surface panel">
        <div class="panel-head">
          <div class="card-title"><span class="bar"></span>流量趋势</div>
          <div class="range">
            <button
              v-for="item in ranges"
              :key="item.value"
              type="button"
              :class="{ active: range === item.value }"
              @click="changeRange(item.value)"
            >
              {{ item.label }}
            </button>
          </div>
        </div>
        <div ref="trendRef" class="chart"></div>
      </div>

      <div class="surface panel">
        <div class="panel-head">
          <div class="card-title"><span class="bar"></span>最近传输记录</div>
          <router-link to="/console/shares" class="more"
            >查看全部 <el-icon><ArrowRight /></el-icon
          ></router-link>
        </div>
        <div v-loading="loading" class="recent">
          <div v-for="row in data?.recent || []" :key="row.id" class="recent-row">
            <FileTypeIcon :kind="row.kind === 'text' ? 'doc' : fileKind(row.filename)" :size="34" />
            <div class="recent-main">
              <strong :title="row.filename">{{
                row.kind === 'text' ? '文本分享' : row.filename
              }}</strong>
              <span>{{ formatBytes(row.size) }} · {{ remaining(row.expire_at) }}</span>
            </div>
            <button class="code" type="button" title="复制提取码" @click="copy(row.code)">
              {{ row.code }}
            </button>
            <el-dropdown trigger="click" @command="(command) => onRowCommand(command, row)">
              <button class="row-more" type="button">
                <el-icon><MoreFilled /></el-icon>
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="copy">复制提取码</el-dropdown-item>
                  <el-dropdown-item command="detail">查看记录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          <div v-if="!loading && !(data?.recent || []).length" class="empty">
            <el-icon :size="26"><Files /></el-icon>
            <span>还没有传输记录，去前台分享第一个文件吧</span>
          </div>
        </div>
      </div>
    </section>

    <!-- 系统状态 + 快捷操作 -->
    <section class="grid-bottom">
      <div class="surface panel">
        <div class="panel-head">
          <div class="card-title"><span class="bar"></span>系统状态</div>
          <span class="status"><i></i>运行中</span>
        </div>
        <div class="status-grid">
          <div class="status-item">
            <span class="s-icon mint"
              ><el-icon><Cpu /></el-icon
            ></span>
            <strong>{{ serverStatus }}</strong>
            <span>服务器状态</span>
          </div>
          <div class="status-item">
            <span class="s-icon blue"
              ><el-icon><Timer /></el-icon
            ></span>
            <strong>{{ uptimeText }}</strong>
            <span>运行时长</span>
          </div>
          <div class="status-item">
            <span class="s-icon amber"
              ><el-icon><Coin /></el-icon
            ></span>
            <strong>{{ storagePercent }}%</strong>
            <span>存储使用</span>
          </div>
          <div class="status-item">
            <span class="s-icon violet"
              ><el-icon><User /></el-icon
            ></span>
            <strong>{{ data?.totals.online_users || 0 }}</strong>
            <span>在线用户</span>
          </div>
        </div>
        <div class="storage-bar">
          <div class="storage-text">
            <span
              >磁盘 {{ formatBytes(data?.system.storage.disk_used) }} /
              {{ formatBytes(data?.system.storage.disk_total) }}</span
            >
            <span>文件占用 {{ formatBytes(data?.system.storage.stored_bytes) }}</span>
          </div>
          <el-progress
            :percentage="storagePercent"
            :stroke-width="8"
            :show-text="false"
            color="#1a8683"
          />
        </div>
      </div>

      <div class="surface panel">
        <div class="panel-head">
          <div class="card-title"><span class="bar"></span>快捷操作</div>
        </div>
        <div class="quick-grid">
          <router-link to="/" target="_blank" class="quick">
            <span class="q-icon mint"
              ><el-icon><UploadFilled /></el-icon
            ></span>
            <strong>上传文件</strong>
            <span>开始分享</span>
          </router-link>
          <router-link to="/console/files" class="quick">
            <span class="q-icon blue"
              ><el-icon><FolderOpened /></el-icon
            ></span>
            <strong>文件管理</strong>
            <span>清理与预览</span>
          </router-link>
          <router-link to="/console/settings" class="quick">
            <span class="q-icon violet"
              ><el-icon><Setting /></el-icon
            ></span>
            <strong>系统设置</strong>
            <span>配置参数</span>
          </router-link>
          <router-link to="/console/stats" class="quick">
            <span class="q-icon amber"
              ><el-icon><TrendCharts /></el-icon
            ></span>
            <strong>查看统计</strong>
            <span>了解使用情况</span>
          </router-link>
        </div>
        <div class="today">
          <div>
            <span>今日上传</span><strong>{{ data?.today.uploads || 0 }}</strong>
          </div>
          <div>
            <span>今日下载</span><strong>{{ data?.today.downloads || 0 }}</strong>
          </div>
          <div>
            <span>进行中分享</span><strong>{{ data?.totals.active_shares || 0 }}</strong>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import echarts from '@/lib/echarts'
import {
  ArrowRight,
  Bottom,
  CircleCheck,
  Coin,
  Cpu,
  Files,
  FolderOpened,
  MoreFilled,
  Promotion,
  Setting,
  Timer,
  Top,
  TrendCharts,
  UploadFilled,
  User
} from '@element-plus/icons-vue'
import { adminDashboard, adminStatsOverview } from '@/api'
import { useAppStore } from '@/stores/app'
import { fileKind, formatBytes, formatDuration, formatNumber, remaining } from '@/utils/format'
import FileTypeIcon from '@/components/FileTypeIcon.vue'
import Sparkline from '@/components/Sparkline.vue'

const app = useAppStore()
const router = useRouter()

const loading = ref(true)
const data = ref(null)
const series = ref([])
const range = ref(7)
const trendRef = ref(null)
let chart = null

const chips = ['开源免费', '极速传输', '隐私保护', '无需注册']
const ranges = [
  { label: '近7天', value: 7 },
  { label: '近30天', value: 30 },
  { label: '近90天', value: 90 }
]

const serverStatus = computed(() => (data.value ? '正常运行' : '连接中'))
const uptimeText = computed(() => formatDuration(data.value?.system.uptime_seconds || 0))
const storagePercent = computed(() => data.value?.system.storage.disk_percent || 0)

const seriesValues = (key) => series.value.map((item) => item[key])
const hasSpark = (values) => (values || []).filter((value) => value > 0).length >= 3
const todayStat = computed(() => series.value[series.value.length - 1] || {})

const statCards = computed(() => {
  const totals = data.value?.totals || {}
  const growth = data.value?.growth || {}
  return [
    {
      label: '总传输次数',
      value: formatNumber(totals.transfers || 0),
      growth: growth.transfers,
      badge: `今日 ${formatNumber(todayStat.value.uploads || 0)}`,
      icon: Promotion,
      tone: 'blue',
      color: '#2f8ff5',
      series: seriesValues('uploads')
    },
    {
      label: '总传输大小',
      value: formatBytes(totals.bytes || 0),
      growth: growth.bytes,
      badge: `今日 ${formatBytes(todayStat.value.upload_bytes || 0)}`,
      icon: Coin,
      tone: 'mint',
      color: '#1a8683',
      series: seriesValues('upload_bytes')
    },
    {
      label: '服务可用性',
      value: `${(totals.availability ?? 100).toFixed(2)}%`,
      hint: totals.availability >= 99 ? '稳定运行' : '存在失败请求',
      badge: '近 7 天',
      icon: Timer,
      tone: 'violet',
      color: '#8b5cf6',
      series: seriesValues('downloads')
    },
    {
      label: '活跃用户',
      value: formatNumber(totals.active_users || 0),
      growth: growth.users,
      badge: '近 7 天',
      icon: User,
      tone: 'amber',
      color: '#f59e0b',
      series: seriesValues('visits')
    }
  ]
})

async function load() {
  loading.value = true
  try {
    const [dashboard, overview] = await Promise.all([adminDashboard(), adminStatsOverview(90)])
    data.value = dashboard
    series.value = overview.series
    await nextTick()
    renderChart()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function renderChart() {
  if (!trendRef.value) return
  if (!chart) chart = echarts.init(trendRef.value)
  const source = series.value.slice(-range.value)
  const dark = app.theme === 'dark'
  const gridColor = dark ? 'rgba(255,255,255,0.06)' : 'rgba(15,47,45,0.06)'
  const textColor = dark ? '#7f9c98' : '#86a29f'
  // canvas 无法解析 CSS 变量，先取出当前主题的品牌色
  const brand =
    getComputedStyle(document.documentElement).getPropertyValue('--brand-500').trim() || '#1a8683'
  const brandRgb = brand
    .replace('#', '')
    .match(/.{2}/g)
    ?.map((part) => parseInt(part, 16)) || [26, 134, 131]
  chart.setOption(
    {
      grid: { left: 8, right: 18, top: 18, bottom: 6, containLabel: true },
      tooltip: {
        trigger: 'axis',
        backgroundColor: dark ? 'rgba(18,37,35,0.96)' : 'rgba(255,255,255,0.98)',
        borderColor: dark ? '#284543' : '#e3f0ee',
        textStyle: { color: dark ? '#d8eeea' : '#173f3c', fontSize: 12 },
        formatter: (params) => {
          const item = params[0]
          const point = source[item.dataIndex]
          return `${point.day}<br/>流转 ${formatBytes(point.upload_bytes)}<br/>上传 ${point.uploads} 次 · 下载 ${point.downloads} 次`
        }
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: source.map((item) => item.day.slice(5)),
        axisLine: { lineStyle: { color: gridColor } },
        axisTick: { show: false },
        axisLabel: { color: textColor, fontSize: 11, interval: 'auto' }
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { color: gridColor, type: 'dashed' } },
        axisLabel: {
          color: textColor,
          fontSize: 11,
          formatter: (value) => formatBytes(value, 1)
        }
      },
      series: [
        {
          type: 'line',
          smooth: 0.4,
          symbol: 'circle',
          symbolSize: 6,
          showSymbol: false,
          data: source.map((item) => item.upload_bytes),
          lineStyle: { width: 2.4, color: brand },
          itemStyle: { color: brand, borderColor: '#fff', borderWidth: 2 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: `rgba(${brandRgb.join(',')},0.30)` },
              { offset: 1, color: `rgba(${brandRgb.join(',')},0.02)` }
            ])
          },
          emphasis: { focus: 'series', scale: 1.2 }
        }
      ]
    },
    true
  )
}

function changeRange(value) {
  range.value = value
  renderChart()
}

async function copy(code) {
  try {
    await navigator.clipboard.writeText(code)
    ElMessage.success('提取码已复制')
  } catch {
    ElMessage.warning('复制失败')
  }
}

function onRowCommand(command, row) {
  if (command === 'copy') copy(row.code)
  if (command === 'detail') router.push({ path: '/console/shares', query: { keyword: row.code } })
}

const resize = () => chart?.resize()

onMounted(async () => {
  if (!app.site) await app.bootstrap()
  await load()
  window.addEventListener('resize', resize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  chart?.dispose()
  chart = null
})

watch([() => app.theme, () => app.colorTheme], () => renderChart())
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* ---------------- Banner ---------------- */
.banner {
  position: relative;
  height: 172px;
  border-radius: 20px;
  overflow: hidden;
  isolation: isolate;
  border: 1px solid var(--glass-border);
  background:
    linear-gradient(
      118deg,
      rgb(var(--brand-rgb) / 0.18) 0%,
      rgb(var(--brand-rgb) / 0.06) 52%,
      rgb(var(--brand-rgb) / 0.02) 100%
    ),
    var(--glass-bg);
  box-shadow:
    0 0 0 1px var(--glass-ring),
    0 30px 64px -38px rgb(var(--brand-deep-rgb) / 0.45),
    inset 0 1px 0 var(--glass-highlight),
    inset 0 -1px 0 rgb(var(--brand-rgb) / 0.12);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  transition: box-shadow 0.3s ease;
}

/* 顶部高光细线，强化玻璃边缘 */
.banner::before {
  content: '';
  position: absolute;
  inset: 0 0 auto 0;
  height: 1px;
  z-index: 3;
  background: linear-gradient(90deg, transparent, rgb(var(--brand-rgb) / 0.55), transparent);
  pointer-events: none;
}

.banner-bg {
  position: absolute;
  inset: 0;
  background: var(--hero-image) right center / cover no-repeat;
  opacity: 0.55;
  transform: scale(1.06);
  filter: blur(1.5px) saturate(1.08);
  -webkit-mask-image: linear-gradient(90deg, transparent 0%, rgba(0, 0, 0, 0.35) 34%, #000 82%);
  mask-image: linear-gradient(90deg, transparent 0%, rgba(0, 0, 0, 0.35) 34%, #000 82%);
}

.banner-veil {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(
      95deg,
      rgb(var(--hero-veil-rgb) / 0.94) 0%,
      rgb(var(--hero-veil-rgb) / 0.78) 38%,
      rgb(var(--hero-veil-rgb) / 0.34) 68%,
      rgb(var(--hero-veil-rgb) / 0.08) 100%
    ),
    radial-gradient(90% 140% at 0% 0%, rgb(var(--brand-rgb) / 0.26), transparent 62%);
}

/* 底部环境光，让卡片有悬浮的厚度感 */
.banner-glow {
  position: absolute;
  left: -8%;
  bottom: -70%;
  width: 62%;
  height: 130%;
  border-radius: 50%;
  background: radial-gradient(circle, rgb(var(--brand-rgb) / 0.3), transparent 66%);
  filter: blur(28px);
  pointer-events: none;
}

.banner-content {
  position: relative;
  z-index: 2;
  padding: 26px 30px;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.mini {
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 2.6px;
  text-transform: uppercase;
  color: var(--brand-600);
}

.banner h1 {
  margin-top: 7px;
  font-size: 28px;
  font-weight: 700;
  letter-spacing: 0.4px;
  color: var(--ink-900);
}

.banner p {
  margin-top: 6px;
  font-size: 12.5px;
  color: var(--ink-500);
}

.chips {
  display: flex;
  gap: 9px;
  list-style: none;
  margin: 15px 0 0;
  padding: 0;
  flex-wrap: wrap;
}

.chips li {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  padding: 5px 11px;
  border-radius: 999px;
  color: var(--ink-700);
  background: rgb(var(--glass-tint) / 0.55);
  border: 1px solid var(--glass-border);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    0 6px 14px -12px rgb(var(--brand-deep-rgb) / 0.55);
  backdrop-filter: blur(10px) saturate(150%);
  -webkit-backdrop-filter: blur(10px) saturate(150%);
  transition:
    transform 0.2s ease,
    background 0.2s ease;
}

.chips li:hover {
  transform: translateY(-1px);
  background: rgb(var(--glass-tint) / 0.75);
}

.chips .el-icon {
  color: var(--brand-600);
}

/* 右侧 3D 玻璃方块 */
.banner-art {
  position: absolute;
  right: 46px;
  top: 50%;
  z-index: 2;
  transform: translateY(-50%);
  perspective: 680px;
  pointer-events: none;
}

.tile {
  position: relative;
  width: 112px;
  height: 112px;
  display: grid;
  place-items: center;
  border-radius: 28px;
  color: var(--brand-600);
  background: linear-gradient(
    152deg,
    rgb(var(--glass-tint) / 0.78) 0%,
    rgb(var(--glass-tint) / 0.42) 52%,
    rgb(var(--brand-rgb) / 0.2) 100%
  );
  border: 1px solid var(--glass-border);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    inset 0 -24px 36px -24px rgb(var(--brand-rgb) / 0.45),
    0 30px 48px -26px rgb(var(--brand-deep-rgb) / 0.55);
  backdrop-filter: blur(10px) saturate(160%);
  -webkit-backdrop-filter: blur(10px) saturate(160%);
  transform: rotateX(14deg) rotateY(-18deg) rotate(-5deg);
  transform-style: preserve-3d;
  transition:
    transform 0.55s cubic-bezier(0.22, 1, 0.36, 1),
    box-shadow 0.55s ease;
}

/* 方块内部的品牌光晕 */
.tile::before {
  content: '';
  position: absolute;
  width: 78px;
  height: 78px;
  border-radius: 50%;
  background: radial-gradient(circle, rgb(var(--brand-rgb) / 0.4), transparent 68%);
  filter: blur(8px);
  pointer-events: none;
}

.tile .el-icon {
  position: relative;
  z-index: 1;
}

/* 斜向玻璃反光 */
.tile::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(
    125deg,
    rgb(var(--glass-tint) / 0.62) 0%,
    transparent 42%,
    transparent 62%,
    rgb(var(--glass-tint) / 0.26) 100%
  );
  opacity: 0.8;
  pointer-events: none;
}

/* 方块下方的柔和投影，增强悬浮感 */
.banner-art::after {
  content: '';
  position: absolute;
  left: 12%;
  right: -6%;
  bottom: -18px;
  height: 22px;
  border-radius: 50%;
  background: radial-gradient(ellipse, rgb(var(--brand-deep-rgb) / 0.35), transparent 70%);
  filter: blur(9px);
}

.banner:hover .tile {
  transform: rotateX(6deg) rotateY(-8deg) rotate(-1deg) translateY(-4px);
  box-shadow:
    inset 0 1px 0 var(--glass-highlight),
    inset 0 -24px 36px -24px rgb(var(--brand-rgb) / 0.42),
    0 36px 56px -26px rgb(var(--brand-deep-rgb) / 0.58);
}

/* ---------------- 指标 ---------------- */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}

.stat-card {
  position: relative;
  padding: 16px 18px 14px;
  border-radius: 16px;
  overflow: hidden;
}

.stat-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-icon {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  display: grid;
  place-items: center;
}

.stat-icon.blue {
  background: rgba(47, 143, 245, 0.11);
  color: #2f8ff5;
}
.stat-icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.stat-icon.violet {
  background: rgba(139, 92, 246, 0.11);
  color: #8b5cf6;
}
.stat-icon.amber {
  background: rgba(245, 158, 11, 0.12);
  color: #f59e0b;
}

.growth {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 11px;
  color: var(--brand-700);
  background: var(--brand-50);
  padding: 3px 7px;
  border-radius: 999px;
}

.growth.down {
  color: #e2554f;
  background: rgba(226, 85, 79, 0.09);
}

.badge-soft {
  padding: 3px 8px;
  border: 1px solid var(--glass-border);
  border-radius: 999px;
  font-size: 10.5px;
  color: var(--ink-400);
  background: rgba(255, 255, 255, 0.32);
}

html.dark .badge-soft {
  background: rgba(255, 255, 255, 0.05);
}

.value {
  display: block;
  margin-top: 14px;
  font-size: 25px;
  font-weight: 700;
  letter-spacing: -0.5px;
  color: var(--ink-900);
}

.label {
  display: block;
  margin-top: 3px;
  font-size: 12px;
  color: var(--ink-500);
}

.hint {
  display: inline-block;
  margin-top: 6px;
  font-size: 10.5px;
  color: var(--brand-700);
  background: var(--brand-50);
  padding: 2px 7px;
  border-radius: 999px;
}

.spark-wrap {
  position: absolute;
  right: 12px;
  bottom: 10px;
  opacity: 0.9;
}

/* ---------------- 面板 ---------------- */
.panel {
  padding: 16px 18px 18px;
  border-radius: 16px;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.range {
  display: flex;
  gap: 4px;
  padding: 3px;
  background: var(--bg-soft);
  border-radius: 9px;
}

.range button {
  border: 0;
  background: transparent;
  padding: 5px 11px;
  border-radius: 7px;
  font-size: 11.5px;
  color: var(--ink-500);
  cursor: pointer;
  transition: all 0.2s ease;
}

.range button.active {
  background: var(--card);
  color: var(--brand-700);
  box-shadow: 0 3px 10px -6px rgba(10, 90, 82, 0.5);
  font-weight: 600;
}

.more {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 11.5px;
  color: var(--ink-400);
}

.more:hover {
  color: var(--brand-600);
}

.grid-main {
  display: grid;
  grid-template-columns: 1.55fr 1fr;
  gap: 14px;
}

.chart {
  height: 268px;
  width: 100%;
}

/* 最近记录 */
.recent {
  min-height: 268px;
  display: flex;
  flex-direction: column;
}

.recent-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 4px;
  border-bottom: 1px dashed var(--line);
}

.recent-row:last-child {
  border-bottom: none;
}

.recent-main {
  flex: 1;
  min-width: 0;
}

.recent-main strong {
  display: block;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--ink-800);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-main span {
  display: block;
  margin-top: 3px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.code {
  border: 1px solid var(--line);
  background: var(--bg-soft);
  color: var(--ink-700);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 11px;
  letter-spacing: 0.5px;
  padding: 4px 7px;
  border-radius: 7px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.code:hover {
  color: var(--brand-700);
  border-color: var(--brand-200);
  background: var(--brand-50);
}

.row-more {
  border: 0;
  background: transparent;
  color: var(--ink-300);
  cursor: pointer;
  padding: 3px;
}

.row-more:hover {
  color: var(--brand-600);
}

.empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--ink-400);
  font-size: 12px;
}

/* 系统状态 */
.grid-bottom {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: var(--brand-600);
}

.status i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--brand-500);
  box-shadow: 0 0 0 3px rgba(26, 134, 131, 0.16);
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  padding: 6px 0 14px;
}

.status-item {
  text-align: center;
  padding: 8px 4px;
  border-right: 1px dashed var(--line);
}

.status-item:last-child {
  border-right: none;
}

.s-icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  margin: 0 auto 8px;
  display: grid;
  place-items: center;
}

.s-icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.s-icon.blue {
  background: rgba(47, 143, 245, 0.11);
  color: #2f8ff5;
}
.s-icon.amber {
  background: rgba(245, 158, 11, 0.12);
  color: #f59e0b;
}
.s-icon.violet {
  background: rgba(139, 92, 246, 0.11);
  color: #8b5cf6;
}

.status-item strong {
  display: block;
  font-size: 13.5px;
  color: var(--ink-900);
}

.status-item span {
  display: block;
  margin-top: 3px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.storage-bar {
  padding-top: 6px;
}

.storage-text {
  display: flex;
  justify-content: space-between;
  font-size: 10.5px;
  color: var(--ink-400);
  margin-bottom: 7px;
}

/* 快捷操作 */
.quick-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  padding: 4px 0 14px;
}

.quick {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  padding: 14px 6px 12px;
  border-radius: 13px;
  background: var(--bg-soft);
  border: 1px solid transparent;
  transition: all 0.2s ease;
}

.quick:hover {
  border-color: var(--brand-200);
  background: var(--brand-50);
  transform: translateY(-1px);
}

.q-icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
}

.q-icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.q-icon.blue {
  background: rgba(47, 143, 245, 0.13);
  color: #2f8ff5;
}
.q-icon.violet {
  background: rgba(139, 92, 246, 0.13);
  color: #8b5cf6;
}
.q-icon.amber {
  background: rgba(245, 158, 11, 0.14);
  color: #f59e0b;
}

.quick strong {
  font-size: 11.5px;
  color: var(--ink-800);
  font-weight: 600;
}

.quick span:last-child {
  font-size: 10px;
  color: var(--ink-400);
}

.today {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  border-top: 1px dashed var(--line);
  padding-top: 12px;
  text-align: center;
}

.today div {
  border-right: 1px dashed var(--line);
}

.today div:last-child {
  border-right: none;
}

.today span {
  display: block;
  font-size: 10.5px;
  color: var(--ink-400);
}

.today strong {
  display: block;
  margin-top: 3px;
  font-size: 16px;
  color: var(--brand-700);
}

@media (max-width: 1280px) {
  .stat-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .grid-main,
  .grid-bottom {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .banner {
    height: 186px;
  }
  .banner-content {
    padding: 22px 20px;
  }
  .banner-art {
    display: none;
  }
  .stat-grid {
    grid-template-columns: 1fr;
  }
  .quick-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .status-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .status-item:nth-child(2) {
    border-right: none;
  }
}
</style>
