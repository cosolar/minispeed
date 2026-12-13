<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>安全审计</h2>
        <p>记录上传、下载、取件、登录、配置变更与清理动作，用于排查异常访问与操作追溯。</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Refresh" @click="load">刷新</el-button>
      </div>
    </div>

    <div class="panel-card">
      <div class="toolbar">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索对象 / 详情 / IP"
          clearable
          style="width: 240px"
          :prefix-icon="Search"
          @keyup.enter="search"
          @clear="search"
        />
        <el-select
          v-model="filters.action"
          placeholder="全部行为"
          clearable
          style="width: 140px"
          @change="search"
        >
          <el-option v-for="item in actions" :key="item" :label="actionText(item)" :value="item" />
        </el-select>
        <el-select
          v-model="filters.success"
          placeholder="全部结果"
          clearable
          style="width: 120px"
          @change="search"
        >
          <el-option label="成功" :value="true" />
          <el-option label="失败" :value="false" />
        </el-select>
        <el-select v-model="filters.days" style="width: 120px" @change="search">
          <el-option label="近 7 天" :value="7" />
          <el-option label="近 30 天" :value="30" />
          <el-option label="近 90 天" :value="90" />
          <el-option label="近 365 天" :value="365" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <div class="spacer"></div>
        <span class="count">共 {{ total }} 条</span>
      </div>

      <div class="table-wrap">
        <el-table :data="rows" v-loading="loading" style="width: 100%">
          <el-table-column type="expand">
            <template #default="{ row }">
              <div class="expand">
                <div>
                  <span>User-Agent</span>
                  <p>{{ row.user_agent || '-' }}</p>
                </div>
                <div>
                  <span>详情</span>
                  <p>{{ row.detail || '-' }}</p>
                </div>
                <div>
                  <span>对象</span>
                  <p>{{ row.target || '-' }}</p>
                </div>
                <div>
                  <span>记录 ID</span>
                  <p>#{{ row.id }}</p>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="时间" width="160">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>

          <el-table-column label="行为" width="120">
            <template #default="{ row }">
              <el-tag size="small" effect="light" :type="actionType(row.action)">{{
                actionText(row.action)
              }}</el-tag>
            </template>
          </el-table-column>

          <el-table-column label="对象" width="200">
            <template #default="{ row }">
              <span class="mono">{{ row.target || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column label="详情" min-width="240" show-overflow-tooltip>
            <template #default="{ row }">{{ row.detail || '-' }}</template>
          </el-table-column>

          <el-table-column label="IP" width="130">
            <template #default="{ row }">
              <span class="mono">{{ row.ip || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column label="大小" width="90">
            <template #default="{ row }">{{ row.size ? formatBytes(row.size) : '-' }}</template>
          </el-table-column>

          <el-table-column label="结果" width="92">
            <template #default="{ row }">
              <span class="result-pill" :class="row.success ? 'ok' : 'fail'">
                <el-icon>
                  <CircleCheck v-if="row.success" />
                  <CircleClose v-else />
                </el-icon>
                {{ row.success ? '成功' : '失败' }}
              </span>
            </template>
          </el-table-column>

          <template #empty>
            <div class="empty-block">
              <el-icon :size="24"><Warning /></el-icon>
              <span>没有匹配的审计记录</span>
            </div>
          </template>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="size"
          :total="total"
          :page-sizes="[20, 50, 100]"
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
import { onMounted, reactive, ref } from 'vue'
import { CircleCheck, CircleClose, Refresh, Search, Warning } from '@element-plus/icons-vue'
import { adminAudit } from '@/api'
import { formatBytes, formatDate } from '@/utils/format'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(20)
const actions = ref([])
const filters = reactive({ keyword: '', action: '', success: '', days: 30 })

const actionMap = {
  upload: '上传',
  download: '下载',
  pickup: '取件成功',
  pickup_fail: '提取失败',
  login: '登录',
  login_fail: '登录失败',
  user_login: '前台登录',
  register: '用户注册',
  register_code: '发送验证码',
  user_password: '修改密码',
  user_manage: '用户管理',
  delete: '删除',
  settings: '配置变更',
  cleanup: '清理',
  expire: '到期销毁'
}

const actionText = (action) => actionMap[action] || action

const actionType = (action) => {
  if (action.includes('fail')) return 'danger'
  if (action === 'delete' || action === 'expire') return 'warning'
  if (action === 'login' || action === 'settings' || action === 'user_manage') return 'info'
  if (action === 'upload' || action === 'user_login' || action === 'register') return 'primary'
  return 'success'
}

async function load() {
  loading.value = true
  try {
    const data = await adminAudit({
      page: page.value,
      size: size.value,
      keyword: filters.keyword || undefined,
      action: filters.action || undefined,
      success: filters.success === '' ? undefined : filters.success,
      days: filters.days
    })
    rows.value = data.items
    total.value = data.total
    actions.value = data.actions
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

onMounted(load)
</script>

<style scoped>
.count {
  font-size: 12px;
  color: var(--ink-400);
}

.mono {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 11.5px;
  color: var(--ink-500);
}

.result-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
}

.result-pill .el-icon {
  font-size: 13px;
}

.result-pill.ok {
  color: #0f8a63;
  background: rgba(18, 184, 134, 0.1);
}

.result-pill.fail {
  color: #d1453f;
  background: rgba(226, 85, 79, 0.1);
}

.expand {
  padding: 8px 46px 12px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.expand span {
  font-size: 10.5px;
  color: var(--ink-400);
  text-transform: uppercase;
  letter-spacing: 0.6px;
}

.expand p {
  margin-top: 4px;
  font-size: 12px;
  color: var(--ink-700);
  line-height: 1.6;
  word-break: break-all;
}

@media (max-width: 720px) {
  .expand {
    grid-template-columns: 1fr;
    padding: 8px 16px;
  }
}
</style>
