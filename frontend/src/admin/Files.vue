<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>文件管理</h2>
        <p>
          按内容寻址的加密文件实体。同一份内容被多次上传时只保留一份密文，引用数显示当前被多少条记录使用。
        </p>
      </div>
      <div class="head-actions">
        <el-button :icon="Refresh" @click="load">刷新</el-button>
      </div>
    </div>

    <div class="summary">
      <div class="sum-card">
        <span>密文文件</span>
        <strong>{{ total }}</strong>
      </div>
      <div class="sum-card">
        <span>明文体积</span>
        <strong>{{ formatBytes(summary.size) }}</strong>
      </div>
      <div class="sum-card">
        <span>实际占用（含加密开销）</span>
        <strong>{{ formatBytes(summary.stored) }}</strong>
      </div>
    </div>

    <div class="panel-card">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          placeholder="搜索文件名或 SHA-256 前缀"
          clearable
          style="width: 280px"
          :prefix-icon="Search"
          @keyup.enter="search"
          @clear="search"
        />
        <el-button type="primary" plain @click="search">查询</el-button>
        <div class="spacer"></div>
        <span class="tip">删除密文会同时移除引用它的传输记录</span>
      </div>

      <div class="table-wrap">
        <el-table :data="rows" v-loading="loading" style="width: 100%">
          <el-table-column label="文件" min-width="240">
            <template #default="{ row }">
              <div class="png-cell">
                <FileTypeIcon :kind="fileKind(row.filename)" :size="34" />
                <div style="min-width: 0">
                  <span class="name" :title="row.filename">{{ row.filename }}</span>
                  <span class="sub mono">{{ row.sha256.slice(0, 20) }}…</span>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="明文大小" width="110">
            <template #default="{ row }">{{ formatBytes(row.size, 2) }}</template>
          </el-table-column>

          <el-table-column label="密文大小" width="110">
            <template #default="{ row }">{{ formatBytes(row.stored_size, 2) }}</template>
          </el-table-column>

          <el-table-column label="引用" width="90">
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="row.share_count ? 'success' : 'info'"
                effect="plain"
                round
              >
                {{ row.share_count }} 条
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="SHA-256" width="150">
            <template #default="{ row }">
              <span class="code-chip" @click="copy(row.sha256)"
                >{{ row.sha256.slice(0, 12) }}…</span
              >
            </template>
          </el-table-column>

          <el-table-column label="创建时间" width="160">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>

          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{ row }">
              <el-button link type="danger" @click="remove(row)">删除</el-button>
            </template>
          </el-table-column>

          <template #empty>
            <div class="empty-block">
              <el-icon :size="24"><FolderOpened /></el-icon>
              <span>暂无文件</span>
            </div>
          </template>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="size"
          :total="total"
          :page-sizes="[15, 30, 50]"
          layout="total, sizes, prev, pager, next"
          background
          @current-change="load"
          @size-change="search"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { FolderOpened, Refresh, Search } from '@element-plus/icons-vue'
import { adminDeleteFile, adminFiles, adminStorage } from '@/api'
import { fileKind, formatBytes, formatDate } from '@/utils/format'
import FileTypeIcon from '@/components/FileTypeIcon.vue'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(15)
const keyword = ref('')
const usage = ref(null)

const summary = computed(() => ({
  size: usage.value?.blob_bytes || 0,
  stored: usage.value?.stored_bytes || 0
}))

async function load() {
  loading.value = true
  try {
    const [data, storage] = await Promise.all([
      adminFiles({
        page: page.value,
        size: size.value,
        keyword: keyword.value || undefined
      }),
      adminStorage()
    ])
    rows.value = data.items
    total.value = data.total
    usage.value = storage.usage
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

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('SHA-256 已复制')
  } catch {
    ElMessage.warning('复制失败')
  }
}

async function remove(row) {
  const force = row.share_count > 0
  try {
    await ElMessageBox.confirm(
      force
        ? `该密文仍被 ${row.share_count} 条传输记录引用，强制删除会一并移除这些记录，且无法恢复。`
        : '删除后密文文件将从磁盘移除，且无法恢复。',
      '确认删除文件？',
      { confirmButtonText: force ? '强制删除' : '删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  try {
    const result = await adminDeleteFile(row.id, force)
    ElMessage.success(`已删除，释放 ${formatBytes(result.freed_bytes)}`)
    load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

onMounted(load)
</script>

<style scoped>
.summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.sum-card {
  padding: 14px 18px;
  border-radius: 14px;
  background: var(--card);
  border: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.sum-card span {
  font-size: 12px;
  color: var(--ink-500);
}

.sum-card strong {
  font-size: 17px;
  color: var(--ink-900);
}

.tip {
  font-size: 11.5px;
  color: var(--ink-400);
}

.mono {
  font-family: 'SFMono-Regular', Consolas, monospace;
}

@media (max-width: 720px) {
  .summary {
    grid-template-columns: 1fr;
  }
}
</style>
