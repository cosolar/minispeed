<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>存储空间</h2>
        <p>查看磁盘占用、存储配额与最大的文件，并管理自动清理任务。</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Refresh" @click="load">刷新</el-button>
        <el-button type="primary" :icon="Delete" :loading="cleaning" @click="runCleanup"
          >立即清理</el-button
        >
      </div>
    </div>

    <div class="metric-grid">
      <div class="metric">
        <div class="metric-top">
          <span class="m-icon mint"
            ><el-icon><Coin /></el-icon
          ></span>
          <span>磁盘使用率</span>
        </div>
        <strong>{{ data?.usage.disk_percent ?? 0 }}%</strong>
        <p>{{ formatBytes(data?.usage.disk_used) }} / {{ formatBytes(data?.usage.disk_total) }}</p>
        <el-progress
          :percentage="data?.usage.disk_percent || 0"
          :show-text="false"
          :stroke-width="6"
          color="var(--brand-500)"
        />
      </div>

      <div class="metric">
        <div class="metric-top">
          <span class="m-icon blue"
            ><el-icon><Files /></el-icon
          ></span>
          <span>存储配额用量</span>
        </div>
        <strong>{{ quotaLabel }}%</strong>
        <p>
          {{ formatBytes(data?.quota.used_bytes) }} /
          {{ data?.quota.limit_gb ? data.quota.limit_gb + ' GB' : '不限制' }}
        </p>
        <el-progress
          :percentage="Math.min(100, quotaPercent)"
          :show-text="false"
          :stroke-width="6"
          color="#2f8ff5"
        />
      </div>

      <div class="metric">
        <div class="metric-top">
          <span class="m-icon violet"
            ><el-icon><Box /></el-icon
          ></span>
          <span>密文文件</span>
        </div>
        <strong>{{ data?.usage.blob_count || 0 }}</strong>
        <p>实际占用 {{ formatBytes(data?.usage.actual_bytes) }}</p>
        <span class="m-foot">数据库统计 {{ formatBytes(data?.usage.stored_bytes) }}</span>
      </div>

      <div class="metric">
        <div class="metric-top">
          <span class="m-icon amber"
            ><el-icon><Warning /></el-icon
          ></span>
          <span>待处理</span>
        </div>
        <strong>{{ (data?.expired_pending || 0) + (data?.orphans || 0) }}</strong>
        <p>过期 {{ data?.expired_pending || 0 }} · 孤儿密文 {{ data?.orphans || 0 }}</p>
        <span class="m-foot">执行清理即可释放</span>
      </div>
    </div>

    <div class="grid">
      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>最大的文件</div>
          <span class="hint">按明文大小排序，最多 5 个</span>
        </div>
        <div class="table-wrap">
          <el-table :data="data?.largest || []" style="width: 100%">
            <el-table-column label="文件" min-width="180">
              <template #default="{ row }">
                <div class="png-cell">
                  <FileTypeIcon :kind="fileKind(row.filename || '')" :size="30" />
                  <span class="name">{{ row.filename || '（无关联记录）' }}</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="明文" width="100">
              <template #default="{ row }">{{ formatBytes(row.size) }}</template>
            </el-table-column>
            <el-table-column label="密文" width="100">
              <template #default="{ row }">{{ formatBytes(row.stored_size) }}</template>
            </el-table-column>
          </el-table>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>清理策略</div>
          <el-tag
            :type="data?.cleanup.enabled ? 'success' : 'info'"
            size="small"
            effect="light"
            round
          >
            {{ data?.cleanup.enabled ? '已启用' : '已停用' }}
          </el-tag>
        </div>
        <div class="policy">
          <div class="policy-row">
            <span>执行间隔</span>
            <strong>每 {{ data?.cleanup.interval_minutes || '-' }} 分钟</strong>
          </div>
          <div class="policy-row">
            <span>下次执行</span>
            <strong>{{
              data?.cleanup.next_run ? formatDate(data.cleanup.next_run) : '未调度'
            }}</strong>
          </div>
          <div class="policy-row">
            <span>过期内容</span>
            <strong>{{ data?.expired_pending || 0 }} 条待销毁</strong>
          </div>
        </div>
        <p class="policy-tip">
          清理任务会销毁到期分享的密文、回收孤儿文件、清除超时上传分片，并按保留周期清理历史记录与审计日志。
        </p>
      </section>
    </div>

    <section class="panel-card">
      <div class="block-head">
        <div class="card-title"><span class="bar"></span>清理日志</div>
        <span class="hint">最近 {{ logs.length }} 次执行</span>
      </div>
      <div class="table-wrap">
        <el-table :data="logs" v-loading="logsLoading" style="width: 100%">
          <el-table-column label="执行时间" width="160">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="触发" width="80">
            <template #default="{ row }">
              <el-tag
                size="small"
                effect="plain"
                :type="row.trigger === 'manual' ? 'warning' : 'info'"
              >
                {{ row.trigger === 'manual' ? '手动' : '自动' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="message" label="说明" min-width="260" show-overflow-tooltip />
          <el-table-column label="释放" width="100">
            <template #default="{ row }">{{ formatBytes(row.freed_bytes) }}</template>
          </el-table-column>
          <el-table-column label="耗时" width="90">
            <template #default="{ row }">{{ row.duration_ms }} ms</template>
          </el-table-column>
          <template #empty>
            <div class="empty-block">
              <el-icon :size="24"><Delete /></el-icon>
              <span>还没有清理记录</span>
            </div>
          </template>
        </el-table>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { Box, Coin, Delete, Files, Refresh, Warning } from '@element-plus/icons-vue'
import { adminCleanupLogs, adminCleanupRun, adminStorage } from '@/api'
import { fileKind, formatBytes, formatDate } from '@/utils/format'
import FileTypeIcon from '@/components/FileTypeIcon.vue'

const data = ref(null)
const logs = ref([])
const logsLoading = ref(false)
const cleaning = ref(false)

const quotaPercent = computed(() => {
  const quota = data.value?.quota
  if (!quota?.limit_bytes) return 0
  return Math.min(100, (quota.used_bytes / quota.limit_bytes) * 100)
})

const quotaLabel = computed(() => {
  const value = quotaPercent.value
  if (value > 0 && value < 0.1) return '<0.1'
  if (value < 10) return value.toFixed(1)
  return value.toFixed(0)
})

async function load() {
  try {
    data.value = await adminStorage()
  } catch (error) {
    ElMessage.error(error.message)
  }
  await loadLogs()
}

async function loadLogs() {
  logsLoading.value = true
  try {
    const result = await adminCleanupLogs(8)
    logs.value = result.items
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    logsLoading.value = false
  }
}

async function runCleanup() {
  try {
    await ElMessageBox.confirm(
      '将立即销毁已过期内容、回收孤儿密文并清理超时上传分片，此操作不可撤销。',
      '执行一次清理？',
      { confirmButtonText: '立即清理', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  cleaning.value = true
  try {
    const result = await adminCleanupRun()
    ElMessage.success(`清理完成，释放 ${formatBytes(result.freed_bytes)}`)
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    cleaning.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.metric {
  padding: 15px 18px 16px;
  border-radius: 15px;
  background: var(--card);
  border: 1px solid var(--line);
}

.metric-top {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--ink-500);
}

.m-icon {
  width: 28px;
  height: 28px;
  border-radius: 9px;
  display: grid;
  place-items: center;
}

.m-icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.m-icon.blue {
  background: rgba(47, 143, 245, 0.11);
  color: #2f8ff5;
}
.m-icon.violet {
  background: rgba(139, 92, 246, 0.11);
  color: #8b5cf6;
}
.m-icon.amber {
  background: rgba(245, 158, 11, 0.12);
  color: #f59e0b;
}

.metric strong {
  display: block;
  margin-top: 10px;
  font-size: 24px;
  letter-spacing: -0.5px;
  color: var(--ink-900);
}

.metric p {
  margin: 4px 0 10px;
  font-size: 11px;
  color: var(--ink-400);
}

.m-foot {
  font-size: 10.5px;
  color: var(--ink-400);
}

.grid {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 12px;
}

.block {
  display: flex;
  flex-direction: column;
}

.block-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 15px 18px 10px;
}

.hint {
  font-size: 11px;
  color: var(--ink-400);
}

.policy {
  padding: 4px 18px 0;
}

.policy-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 11px 0;
  border-bottom: 1px dashed var(--line);
  font-size: 12.5px;
}

.policy-row span {
  color: var(--ink-500);
}

.policy-row strong {
  color: var(--ink-800);
  font-weight: 500;
}

.policy-tip {
  padding: 14px 18px 18px;
  font-size: 11.5px;
  line-height: 1.8;
  color: var(--ink-400);
}

.block > .table-wrap {
  padding-bottom: 8px;
}

@media (max-width: 1200px) {
  .metric-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .metric-grid {
    grid-template-columns: 1fr;
  }
}
</style>
