<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>访问统计</h2>
        <p>按天汇总的上传、下载、流量与失败提取，帮助判断站点使用情况。</p>
      </div>
      <div class="head-actions">
        <div class="range">
          <button
            v-for="item in ranges"
            :key="item.value"
            type="button"
            :class="{ active: days === item.value }"
            @click="changeRange(item.value)"
          >
            {{ item.label }}
          </button>
        </div>
        <el-button :icon="Refresh" @click="load">刷新</el-button>
      </div>
    </div>

    <div class="summary">
      <div v-for="card in cards" :key="card.label" class="sum-card">
        <span class="s-icon" :class="card.tone"
          ><el-icon :size="18"><component :is="card.icon" /></el-icon
        ></span>
        <div>
          <span>{{ card.label }}</span>
          <strong>{{ card.value }}</strong>
        </div>
      </div>
    </div>

    <div class="grid">
      <section class="panel-card chart-card">
        <div class="chart-head">
          <div class="card-title"><span class="bar"></span>上传与下载趋势</div>
          <span class="hint">近 {{ days }} 天</span>
        </div>
        <div ref="trendRef" class="chart"></div>
      </section>

      <section class="panel-card chart-card">
        <div class="chart-head">
          <div class="card-title"><span class="bar"></span>文件类型分布</div>
          <span class="hint">按分享条数</span>
        </div>
        <div ref="typeRef" class="chart"></div>
      </section>
    </div>

    <section class="panel-card">
      <div class="chart-head">
        <div class="card-title"><span class="bar"></span>热门分享</div>
        <span class="hint">按下载次数排序</span>
      </div>
      <div class="table-wrap">
        <el-table :data="top" v-loading="loading" style="width: 100%">
          <el-table-column type="index" label="#" width="56" />
          <el-table-column label="文件" min-width="220">
            <template #default="{ row }">
              <div class="png-cell">
                <FileTypeIcon
                  :kind="row.kind === 'text' ? 'doc' : fileKind(row.filename)"
                  :size="30"
                />
                <div style="min-width: 0">
                  <span class="name">{{ row.kind === 'text' ? '文本分享' : row.filename }}</span>
                  <span class="sub">{{ formatDate(row.created_at) }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="提取码" width="110">
            <template #default="{ row }">
              <span class="code-chip" @click="copy(row.code)">{{ row.code }}</span>
            </template>
          </el-table-column>
          <el-table-column label="大小" width="100">
            <template #default="{ row }">{{ formatBytes(row.size) }}</template>
          </el-table-column>
          <el-table-column label="下载次数" width="100">
            <template #default="{ row }">{{ row.download_count }} 次</template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag
                size="small"
                effect="light"
                round
                :type="row.status === 'active' ? 'success' : 'info'"
              >
                {{
                  row.status === 'active'
                    ? '进行中'
                    : row.status === 'exhausted'
                      ? '次数用尽'
                      : '已过期'
                }}
              </el-tag>
            </template>
          </el-table-column>
          <template #empty>
            <div class="empty-block">
              <el-icon :size="24"><TrendCharts /></el-icon>
              <span>还没有下载数据</span>
            </div>
          </template>
        </el-table>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import echarts from '@/lib/echarts'
import { Download, Refresh, TrendCharts, Upload, Warning } from '@element-plus/icons-vue'
import { adminStatsOverview, adminStatsTop, adminStatsTypes } from '@/api'
import { useAppStore } from '@/stores/app'
import { fileKind, formatBytes, formatDate, formatNumber } from '@/utils/format'
import FileTypeIcon from '@/components/FileTypeIcon.vue'

const app = useAppStore()
const days = ref(30)
const series = ref([])
const types = ref([])
const top = ref([])
const loading = ref(false)

const trendRef = ref(null)
const typeRef = ref(null)
let trendChart = null
let typeChart = null

const ranges = [
  { label: '近7天', value: 7 },
  { label: '近30天', value: 30 },
  { label: '近90天', value: 90 }
]

const summary = computed(() => {
  const list = series.value
  return {
    uploads: list.reduce((sum, item) => sum + item.uploads, 0),
    downloads: list.reduce((sum, item) => sum + item.downloads, 0),
    bytes: list.reduce((sum, item) => sum + item.upload_bytes, 0),
    failed: list.reduce((sum, item) => sum + item.failed_pickups, 0)
  }
})

const cards = computed(() => [
  {
    label: `近 ${days.value} 天上传`,
    value: formatNumber(summary.value.uploads),
    icon: Upload,
    tone: 'mint'
  },
  {
    label: `近 ${days.value} 天下载`,
    value: formatNumber(summary.value.downloads),
    icon: Download,
    tone: 'blue'
  },
  { label: '流转流量', value: formatBytes(summary.value.bytes), icon: TrendCharts, tone: 'violet' },
  { label: '提取失败', value: formatNumber(summary.value.failed), icon: Warning, tone: 'amber' }
])

const typeNames = {
  image: '图片',
  video: '视频',
  audio: '音频',
  document: '文档',
  archive: '压缩包',
  code: '代码',
  text: '文本',
  other: '其他'
}

async function load() {
  loading.value = true
  try {
    const [overview, typeData, topData] = await Promise.all([
      adminStatsOverview(days.value),
      adminStatsTypes(),
      adminStatsTop(8)
    ])
    series.value = overview.series
    types.value = typeData.items
    top.value = topData.items
    await nextTick()
    renderCharts()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function cssColor(name, fallback) {
  // ECharts 画在 canvas 上，无法解析 CSS 变量，必须先取到实际颜色值
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return value || fallback
}

function chartColors() {
  const dark = app.theme === 'dark'
  return {
    dark,
    axis: dark ? '#7f9c98' : '#86a29f',
    split: dark ? 'rgba(255,255,255,0.06)' : 'rgba(15,47,45,0.06)',
    tooltipBg: dark ? 'rgba(18,37,35,0.96)' : 'rgba(255,255,255,0.98)',
    tooltipBorder: dark ? '#284543' : '#e3f0ee',
    tooltipText: dark ? '#d8eeea' : '#173f3c',
    brand400: cssColor('--brand-400', '#3aa9a4'),
    brand500: cssColor('--brand-500', '#1a8683')
  }
}

function renderCharts() {
  if (!trendRef.value || !typeRef.value) return
  const c = chartColors()
  if (!trendChart) trendChart = echarts.init(trendRef.value)
  if (!typeChart) typeChart = echarts.init(typeRef.value)

  trendChart.setOption(
    {
      grid: { left: 6, right: 14, top: 24, bottom: 4, containLabel: true },
      tooltip: {
        trigger: 'axis',
        backgroundColor: c.tooltipBg,
        borderColor: c.tooltipBorder,
        textStyle: { color: c.tooltipText, fontSize: 12 }
      },
      legend: {
        right: 4,
        top: 0,
        icon: 'roundRect',
        itemWidth: 10,
        itemHeight: 10,
        textStyle: { color: c.axis, fontSize: 11 }
      },
      xAxis: {
        type: 'category',
        data: series.value.map((item) => item.day.slice(5)),
        axisTick: { show: false },
        axisLine: { lineStyle: { color: c.split } },
        axisLabel: { color: c.axis, fontSize: 10.5 }
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { color: c.split, type: 'dashed' } },
        axisLabel: { color: c.axis, fontSize: 10.5 }
      },
      series: [
        {
          name: '上传',
          type: 'bar',
          barWidth: '38%',
          data: series.value.map((item) => item.uploads),
          itemStyle: {
            borderRadius: [4, 4, 0, 0],
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: c.brand400 },
              { offset: 1, color: c.brand500 }
            ])
          }
        },
        {
          name: '下载',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 5,
          showSymbol: false,
          data: series.value.map((item) => item.downloads),
          lineStyle: { width: 2, color: '#2f8ff5' },
          itemStyle: { color: '#2f8ff5' }
        }
      ]
    },
    true
  )

  typeChart.setOption(
    {
      color: [c.brand500, '#2f8ff5', '#8b5cf6', '#f59e0b', '#f472b6', '#22c55e', '#94a3b8'],
      tooltip: {
        trigger: 'item',
        backgroundColor: c.tooltipBg,
        borderColor: c.tooltipBorder,
        textStyle: { color: c.tooltipText, fontSize: 12 },
        formatter: (params) => `${params.name}<br/>${params.value} 个 · ${params.percent}%`
      },
      legend: {
        bottom: 0,
        icon: 'circle',
        itemWidth: 8,
        itemHeight: 8,
        textStyle: { color: c.axis, fontSize: 11 }
      },
      series: [
        {
          type: 'pie',
          radius: ['46%', '70%'],
          center: ['50%', '44%'],
          avoidLabelOverlap: true,
          itemStyle: { borderColor: c.dark ? '#122523' : '#fff', borderWidth: 2, borderRadius: 4 },
          label: { show: false },
          labelLine: { show: false },
          data: types.value.length
            ? types.value.map((item) => ({
                name: typeNames[item.name] || item.name,
                value: item.count
              }))
            : [{ name: '暂无数据', value: 1 }]
        }
      ]
    },
    true
  )
}

function changeRange(value) {
  days.value = value
  load()
}

async function copy(code) {
  try {
    await navigator.clipboard.writeText(code)
    ElMessage.success('提取码已复制')
  } catch {
    ElMessage.warning('复制失败')
  }
}

const resize = () => {
  trendChart?.resize()
  typeChart?.resize()
}

onMounted(async () => {
  if (!app.site) await app.bootstrap()
  await load()
  window.addEventListener('resize', resize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  trendChart?.dispose()
  typeChart?.dispose()
  trendChart = null
  typeChart = null
})

watch([() => app.theme, () => app.colorTheme], async () => {
  await nextTick()
  renderCharts()
})
</script>

<style scoped>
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
  padding: 5px 12px;
  border-radius: 7px;
  font-size: 11.5px;
  color: var(--ink-500);
  cursor: pointer;
}

.range button.active {
  background: var(--card);
  color: var(--brand-700);
  font-weight: 600;
  box-shadow: 0 3px 10px -6px rgba(10, 90, 82, 0.5);
}

.summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.sum-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-radius: 14px;
  background: var(--card);
  border: 1px solid var(--line);
}

.sum-card > div span {
  display: block;
  font-size: 11.5px;
  color: var(--ink-500);
}

.sum-card > div strong {
  display: block;
  margin-top: 3px;
  font-size: 19px;
  color: var(--ink-900);
  letter-spacing: -0.3px;
}

.s-icon {
  width: 36px;
  height: 36px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
}

.s-icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.s-icon.blue {
  background: rgba(47, 143, 245, 0.11);
  color: #2f8ff5;
}
.s-icon.violet {
  background: rgba(139, 92, 246, 0.11);
  color: #8b5cf6;
}
.s-icon.amber {
  background: rgba(245, 158, 11, 0.12);
  color: #f59e0b;
}

.grid {
  display: grid;
  grid-template-columns: 1.45fr 1fr;
  gap: 12px;
}

.chart-card {
  padding-bottom: 6px;
}

.chart-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 15px 18px 4px;
}

.hint {
  font-size: 11px;
  color: var(--ink-400);
}

.chart {
  height: 288px;
  width: 100%;
}

@media (max-width: 1200px) {
  .summary {
    grid-template-columns: repeat(2, 1fr);
  }
  .grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .summary {
    grid-template-columns: 1fr;
  }
}
</style>
