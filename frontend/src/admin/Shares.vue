<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>{{ textMode ? '文本管理' : '传输记录' }}</h2>
        <p v-if="textMode">
          查看全站文本分享，支持检索、强制失效与批量清理，避免违规内容长期留存。
        </p>
        <p v-else>查看全站分享的提取码、过期时间与下载情况，可延长有效期、重置计数或立即删除。</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Refresh" @click="load">刷新</el-button>
      </div>
    </div>

    <div class="panel-card">
      <div class="toolbar">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索文件名 / 提取码 / 备注"
          clearable
          style="width: 260px"
          :prefix-icon="Search"
          @keyup.enter="search"
          @clear="search"
        />
        <el-select
          v-model="filters.status"
          placeholder="全部状态"
          clearable
          style="width: 130px"
          @change="search"
        >
          <el-option label="进行中" value="active" />
          <el-option label="已过期" value="expired" />
          <el-option label="次数用尽" value="exhausted" />
          <el-option label="回收站" value="deleted" />
        </el-select>
        <el-select
          v-if="!textMode"
          v-model="filters.kind"
          placeholder="全部类型"
          clearable
          style="width: 120px"
          @change="search"
        >
          <el-option label="文件" value="file" />
          <el-option label="文本" value="text" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <div class="spacer"></div>
        <span class="count">共 {{ total }} 条记录</span>
      </div>

      <div v-if="selectedIds.length" class="batch-bar">
        <span>已选 {{ selectedIds.length }} 条</span>
        <div class="batch-actions">
          <el-button size="small" @click="batch('expire')">批量失效</el-button>
          <el-button size="small" type="danger" plain @click="batch('delete')">批量删除</el-button>
        </div>
      </div>

      <div class="table-wrap">
        <el-table
          :data="rows"
          v-loading="loading"
          style="width: 100%"
          @row-dblclick="openDetail"
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="42" />
          <el-table-column label="文件名称" min-width="230">
            <template #default="{ row }">
              <div class="png-cell">
                <FileTypeIcon
                  :kind="row.kind === 'text' ? 'doc' : fileKind(row.filename)"
                  :size="34"
                />
                <div style="min-width: 0">
                  <span class="name" :title="row.filename">{{
                    row.kind === 'text' ? '文本分享' : row.filename
                  }}</span>
                  <span class="sub"
                    >{{ row.kind === 'text' ? '文本' : extensionOf(row.filename).toUpperCase() }} ·
                    {{ row.uploader_ip || '未知来源' }}</span
                  >
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="大小" width="96">
            <template #default="{ row }">{{ formatBytes(row.size) }}</template>
          </el-table-column>

          <el-table-column label="提取码" width="116">
            <template #default="{ row }">
              <span class="code-chip" @click="copy(row.code)">{{ row.code }}</span>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="statusType(row.status)" size="small" effect="light" round>
                {{ statusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="过期时间" width="170">
            <template #default="{ row }">
              <span class="expire">{{ row.expire_at ? formatDate(row.expire_at) : '永久' }}</span>
              <span class="expire-sub">{{
                row.expire_at ? remaining(row.expire_at) : '不自动过期'
              }}</span>
            </template>
          </el-table-column>

          <el-table-column label="下载" width="86">
            <template #default="{ row }">
              {{
                row.max_downloads
                  ? `${row.download_count}/${row.max_downloads}`
                  : `${row.download_count} 次`
              }}
            </template>
          </el-table-column>

          <el-table-column label="操作" width="196" fixed="right">
            <template #default="{ row }">
              <div class="cell-actions">
                <el-button link type="primary" @click="openExtend(row)">延长</el-button>
                <el-button link type="primary" @click="openDetail(row)">详情</el-button>
                <el-button link type="primary" @click="resetCount(row)">重置</el-button>
                <el-button link type="danger" @click="remove(row)">删除</el-button>
              </div>
            </template>
          </el-table-column>

          <template #empty>
            <div class="empty-block">
              <el-icon :size="24"><Document /></el-icon>
              <span>暂无传输记录</span>
            </div>
          </template>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="size"
          :total="total"
          :page-sizes="[12, 20, 50]"
          layout="total, sizes, prev, pager, next"
          background
          @current-change="load"
          @size-change="search"
        />
      </div>
    </div>

    <!-- 详情 -->
    <el-drawer
      v-model="detailVisible"
      class="detail-drawer"
      :with-header="false"
      size="min(480px, 94vw)"
      @closed="detail = null"
    >
      <div v-if="detail" class="detail">
        <header class="detail-top">
          <button
            class="detail-close"
            type="button"
            aria-label="关闭"
            @click="detailVisible = false"
          >
            <el-icon><Close /></el-icon>
          </button>
          <span class="detail-eyebrow">SHARE DETAIL</span>
          <div class="detail-hero">
            <FileTypeIcon
              :kind="detail.share.kind === 'text' ? 'doc' : fileKind(detail.share.filename)"
              :size="54"
            />
            <div class="hero-text">
              <strong>{{
                detail.share.kind === 'text' ? '文本分享' : detail.share.filename
              }}</strong>
              <p>
                {{ formatBytes(detail.share.size) }} · 创建于
                {{ formatDate(detail.share.created_at) }}
              </p>
            </div>
            <span class="status-pill" :class="`is-${detail.share.status}`">
              {{ statusText(detail.share.status) }}
            </span>
          </div>

          <div class="code-bar">
            <div>
              <span>提取码</span>
              <code>{{ detail.share.code }}</code>
            </div>
            <button type="button" @click="copy(detail.share.code)">
              <el-icon><CopyDocument /></el-icon> 复制
            </button>
          </div>
        </header>

        <div class="detail-body">
          <div class="stat-grid">
            <div class="stat">
              <span>取件次数</span>
              <strong
                >{{ detail.share.download_count
                }}<em>/ {{ detail.share.max_downloads || '不限' }}</em></strong
              >
            </div>
            <div class="stat">
              <span>剩余时间</span>
              <strong class="small">{{ remaining(detail.share.expire_at) }}</strong>
            </div>
            <div class="stat">
              <span>文件大小</span>
              <strong class="small">{{ formatBytes(detail.share.size) }}</strong>
            </div>
          </div>

          <section class="info-card">
            <h4>基本信息</h4>
            <div class="info-grid">
              <div>
                <span>创建时间</span><strong>{{ formatDate(detail.share.created_at) }}</strong>
              </div>
              <div>
                <span>过期时间</span
                ><strong>{{
                  detail.share.expire_at ? formatDate(detail.share.expire_at) : '永久有效'
                }}</strong>
              </div>
              <div>
                <span>分享类型</span
                ><strong>{{
                  detail.share.kind === 'text'
                    ? '文本'
                    : extensionOf(detail.share.filename).toUpperCase()
                }}</strong>
              </div>
              <div>
                <span>上传来源</span><strong>{{ detail.share.uploader_ip || '-' }}</strong>
              </div>
            </div>
          </section>

          <section class="timeline-card">
            <div class="timeline-head">
              <h4>访问轨迹</h4>
              <span>{{ detail.audit.length }} 条</span>
            </div>
            <el-timeline v-if="detail.audit.length" class="timeline">
              <el-timeline-item
                v-for="log in detail.audit"
                :key="log.created_at + log.action"
                :timestamp="formatDate(log.created_at)"
                :type="log.success ? 'success' : 'danger'"
                size="normal"
              >
                <div class="log-line">
                  <strong>{{ actionText(log.action) }}</strong>
                  <span>{{ log.detail || '-' }}</span>
                </div>
                <small
                  >{{ log.ip || '-' }}
                  <template v-if="log.size"> · {{ formatBytes(log.size) }}</template>
                </small>
              </el-timeline-item>
            </el-timeline>
            <div v-else class="timeline-empty">
              <el-icon><Clock /></el-icon>
              <span>该分享还没有访问轨迹</span>
            </div>
          </section>
        </div>

        <footer class="detail-actions">
          <el-button @click="openExtend(detail.share)">延长有效期</el-button>
          <el-button @click="resetCount(detail.share)">重置计数</el-button>
          <el-button @click="copy(detail.share.code)">复制提取码</el-button>
          <el-button type="danger" plain @click="remove(detail.share)">删除记录</el-button>
        </footer>
      </div>
    </el-drawer>

    <!-- 延长 -->
    <el-dialog v-model="extendVisible" title="延长有效期" width="400px" align-center>
      <p class="extend-tip">
        当前到期时间：<strong>{{
          currentRow?.expire_at ? formatDate(currentRow.expire_at) : '永久有效'
        }}</strong>
      </p>
      <el-form label-position="top">
        <el-form-item label="在原到期时间上追加">
          <el-select v-model="extendHours" style="width: 100%">
            <el-option label="1 天" :value="24" />
            <el-option label="3 天" :value="72" />
            <el-option label="7 天" :value="168" />
            <el-option label="30 天" :value="720" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="extendVisible = false">取消</el-button>
        <el-button type="primary" :loading="extending" @click="submitExtend">确认延长</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Clock, Close, CopyDocument, Document, Refresh, Search } from '@element-plus/icons-vue'
import {
  adminBatchShares,
  adminDeleteShare,
  adminExtendShare,
  adminResetDownloads,
  adminShareDetail,
  adminShares
} from '@/api'
import { extensionOf, fileKind, formatBytes, formatDate, remaining } from '@/utils/format'
import FileTypeIcon from '@/components/FileTypeIcon.vue'

const route = useRoute()
const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(12)

const textMode = computed(() => route.meta.kind === 'text')
const filters = reactive({
  keyword: route.query.keyword ? String(route.query.keyword) : '',
  status: '',
  kind: route.meta.kind === 'text' ? 'text' : ''
})
const selectedIds = ref([])

watch(
  () => route.meta.kind,
  (kind) => {
    filters.kind = kind === 'text' ? 'text' : ''
    filters.status = ''
    filters.keyword = route.query.keyword ? String(route.query.keyword) : ''
    page.value = 1
    selectedIds.value = []
    load()
  }
)

function onSelectionChange(rows) {
  selectedIds.value = rows.map((row) => row.id)
}

async function batch(action) {
  if (!selectedIds.value.length) return
  const label = action === 'delete' ? '删除' : '失效'
  try {
    await ElMessageBox.confirm(
      `确认对 ${selectedIds.value.length} 条记录批量${label}？`,
      '批量操作',
      {
        confirmButtonText: label,
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    return
  }
  try {
    const result = await adminBatchShares(selectedIds.value, action)
    ElMessage.success(`已处理 ${result.affected} 条`)
    selectedIds.value = []
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function resetCount(row) {
  try {
    await ElMessageBox.confirm(
      '重置后取件次数从 0 重新统计，已用尽的状态会恢复为进行中。',
      '重置取件计数？',
      {
        confirmButtonText: '重置',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    return
  }
  try {
    await adminResetDownloads(row.id)
    ElMessage.success('计数已重置')
    await load()
    if (detailVisible.value && detail.value) {
      detail.value = await adminShareDetail(detail.value.share.id)
    }
  } catch (error) {
    ElMessage.error(error.message)
  }
}

const detailVisible = ref(false)
const detail = ref(null)
const extendVisible = ref(false)
const extendHours = ref(24)
const extending = ref(false)
const currentRow = ref(null)

const statusText = (status) =>
  ({ active: '进行中', expired: '已过期', exhausted: '次数用尽', deleted: '已删除' })[status] ||
  status
const statusType = (status) =>
  ({ active: 'success', expired: 'info', exhausted: 'warning', deleted: 'danger' })[status] ||
  'info'
const actionText = (action) =>
  ({
    upload: '上传',
    download: '下载',
    pickup: '取件成功',
    pickup_fail: '提取失败',
    login: '登录',
    login_fail: '登录失败',
    delete: '删除',
    settings: '配置变更',
    cleanup: '自动清理',
    expire: '到期销毁'
  })[action] || action

async function load() {
  loading.value = true
  try {
    const data = await adminShares({
      page: page.value,
      size: size.value,
      keyword: filters.keyword || undefined,
      status: filters.status || undefined,
      kind: filters.kind || undefined
    })
    rows.value = data.items
    total.value = data.total
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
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

async function openDetail(row) {
  try {
    detail.value = await adminShareDetail(row.id)
    detailVisible.value = true
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function openExtend(row) {
  currentRow.value = row
  extendHours.value = 24
  extendVisible.value = true
}

async function submitExtend() {
  if (!currentRow.value) return
  extending.value = true
  try {
    await adminExtendShare(currentRow.value.id, extendHours.value)
    ElMessage.success('有效期已延长')
    extendVisible.value = false
    await load()
    if (detailVisible.value && detail.value) {
      detail.value = await adminShareDetail(detail.value.share.id)
    }
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    extending.value = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `删除后提取码 ${row.code} 立即失效，密文文件在没有其他引用时会被销毁。`,
      '确认删除这条记录？',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  try {
    await adminDeleteShare(row.id)
    ElMessage.success('已删除')
    if (detailVisible.value) detailVisible.value = false
    load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

onMounted(load)
</script>

<style scoped>
.count {
  font-size: 12px;
  color: var(--ink-400);
}

.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  padding: 8px 12px;
  border-radius: 11px;
  background: var(--brand-50);
  border: 1px solid var(--brand-200);
  font-size: 12px;
  color: var(--brand-700);
}

.batch-actions {
  display: flex;
  gap: 8px;
}

.expire {
  display: block;
  font-size: 12.5px;
  color: var(--ink-700);
}

.expire-sub {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

:global(.detail-drawer .el-drawer__body) {
  padding: 0;
  overflow: hidden;
}

.detail {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.detail-top {
  position: relative;
  flex: 0 0 auto;
  padding: 22px 22px 18px;
  border-bottom: 1px solid var(--glass-border);
  background: linear-gradient(150deg, rgb(var(--brand-rgb) / 0.16), rgba(255, 255, 255, 0) 62%);
}

html.dark .detail-top {
  background: linear-gradient(150deg, rgba(116, 201, 197, 0.12), rgba(255, 255, 255, 0) 62%);
}

.detail-close {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 30px;
  height: 30px;
  border: 1px solid var(--glass-border);
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.45);
  color: var(--ink-500);
  cursor: pointer;
  transition: all 0.18s ease;
}

.detail-close:hover {
  color: var(--brand-700);
  border-color: var(--brand-300);
}

html.dark .detail-close {
  background: rgba(255, 255, 255, 0.06);
  color: var(--ink-500);
}

.detail-eyebrow {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 1.6px;
  color: var(--brand-600);
  opacity: 0.8;
}

.detail-hero {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 12px;
  padding-right: 26px;
}

.hero-text {
  flex: 1;
  min-width: 0;
}

.hero-text strong {
  display: block;
  font-size: 15.5px;
  line-height: 1.35;
  color: var(--ink-900);
  word-break: break-all;
}

.hero-text p {
  margin-top: 5px;
  font-size: 11.5px;
  color: var(--ink-400);
}

.status-pill {
  flex: 0 0 auto;
  align-self: flex-start;
  margin-top: 4px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  color: var(--brand-700);
  background: var(--brand-50);
  border: 1px solid var(--brand-200);
}

.status-pill.is-expired {
  color: var(--ink-500);
  background: var(--bg-soft);
  border-color: var(--line);
}

.status-pill.is-exhausted {
  color: #9a5b06;
  background: rgba(245, 158, 11, 0.12);
  border-color: rgba(245, 158, 11, 0.24);
}

.code-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 16px;
  padding: 11px 14px;
  border-radius: 14px;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.42);
}

html.dark .code-bar {
  background: rgba(255, 255, 255, 0.04);
}

.code-bar span {
  display: block;
  font-size: 10.5px;
  color: var(--ink-400);
}

.code-bar code {
  display: block;
  margin-top: 3px;
  font-family: 'DIN Alternate', 'SFMono-Regular', Consolas, monospace;
  font-size: 23px;
  font-weight: 800;
  letter-spacing: 4px;
  color: var(--brand-700);
}

.code-bar button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 30px;
  padding: 0 11px;
  border-radius: 9px;
  border: 1px solid var(--brand-200);
  background: var(--brand-50);
  color: var(--brand-700);
  font-size: 11.5px;
  cursor: pointer;
}

.detail-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 20px 22px;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 9px;
}

.stat {
  padding: 11px 13px 12px;
  border-radius: 14px;
  border: 1px solid var(--glass-border);
  background: rgb(var(--glass-tint) / calc(var(--glass-alpha) * 0.7));
}

.stat span {
  display: block;
  font-size: 10.5px;
  color: var(--ink-400);
}

.stat strong {
  display: flex;
  align-items: baseline;
  gap: 2px;
  margin-top: 5px;
  font-size: 20px;
  color: var(--ink-900);
  letter-spacing: -0.4px;
}

.stat strong.small {
  font-size: 13px;
  line-height: 1.5;
  letter-spacing: 0;
}

.stat strong em {
  font-style: normal;
  font-size: 10.5px;
  font-weight: 500;
  color: var(--ink-400);
}

.info-card,
.timeline-card {
  margin-top: 12px;
  padding: 14px 16px;
  border-radius: 16px;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.36);
}

html.dark .info-card,
html.dark .timeline-card {
  background: rgba(255, 255, 255, 0.035);
}

.info-card h4,
.timeline-head h4 {
  font-size: 12px;
  color: var(--ink-700);
  letter-spacing: 0.2px;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 16px;
  margin-top: 12px;
}

.info-grid span {
  display: block;
  font-size: 10.5px;
  color: var(--ink-400);
}

.info-grid strong {
  display: block;
  margin-top: 3px;
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-800);
  word-break: break-all;
}

.timeline-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.timeline-head span {
  font-size: 10.5px;
  color: var(--ink-400);
}

.timeline {
  margin-top: 14px;
  padding-left: 2px;
}

.timeline :deep(.el-timeline-item) {
  padding-bottom: 16px;
}

.timeline :deep(.el-timeline-item__timestamp) {
  font-size: 10.5px;
  color: var(--ink-400);
}

.timeline-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 22px 0 12px;
  font-size: 11.5px;
  color: var(--ink-400);
}

.detail-actions {
  flex: 0 0 auto;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 13px 20px;
  border-top: 1px solid var(--glass-border);
  background: var(--glass-strong);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
}

.detail-actions :deep(.el-button:not(.el-button--danger)) {
  --el-button-bg-color: rgba(255, 255, 255, 0.55);
  --el-button-border-color: var(--line-strong);
  --el-button-text-color: var(--ink-700);
  --el-button-hover-bg-color: var(--brand-50);
  --el-button-hover-border-color: var(--brand-300);
  --el-button-hover-text-color: var(--brand-700);
}

html.dark .detail-actions :deep(.el-button:not(.el-button--danger)) {
  --el-button-bg-color: rgba(255, 255, 255, 0.04);
  --el-button-border-color: var(--glass-border);
  --el-button-text-color: var(--ink-700);
}

.log-line {
  display: flex;
  gap: 8px;
  align-items: baseline;
  flex-wrap: wrap;
}

.log-line strong {
  font-size: 12.5px;
  color: var(--ink-800);
}

.log-line span {
  font-size: 12px;
  color: var(--ink-500);
}

.timeline small {
  font-size: 10.5px;
  color: var(--ink-400);
}

.extend-tip {
  font-size: 13px;
  color: var(--ink-500);
  margin-bottom: 14px;
}

.extend-tip strong {
  color: var(--brand-700);
}
</style>
