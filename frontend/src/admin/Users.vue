<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>用户管理</h2>
        <p>查看通过邮箱验证码注册的前台用户。禁用后无法登录，已上传的分享记录仍然保留。</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Refresh" @click="load">刷新</el-button>
        <el-button type="primary" plain :icon="Setting" @click="router.push('/console/settings')"
          >邮件与注册设置</el-button
        >
      </div>
    </div>

    <div class="summary">
      <div class="sum-card">
        <span>注册用户</span>
        <strong>{{ summary.total }}</strong>
      </div>
      <div class="sum-card">
        <span>正常使用</span>
        <strong>{{ summary.active }}</strong>
      </div>
      <div class="sum-card">
        <span>近 7 天新增</span>
        <strong>{{ summary.new_7d }}</strong>
      </div>
      <div class="sum-card">
        <span>已禁用</span>
        <strong>{{ summary.disabled }}</strong>
      </div>
    </div>

    <div class="panel-card">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          placeholder="搜索邮箱或昵称"
          clearable
          style="width: 260px"
          :prefix-icon="Search"
          @keyup.enter="search"
          @clear="search"
        />
        <el-select
          v-model="status"
          placeholder="全部状态"
          clearable
          style="width: 130px"
          @change="search"
        >
          <el-option label="正常" value="active" />
          <el-option label="已禁用" value="disabled" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <div class="spacer"></div>
        <span class="tip">共 {{ total }} 位用户</span>
      </div>

      <div class="table-wrap">
        <el-table v-loading="loading" :data="rows" style="width: 100%">
          <el-table-column label="用户" min-width="240">
            <template #default="{ row }">
              <div class="user-cell">
                <span class="user-avatar">{{
                  (row.nickname || row.email).slice(0, 1).toUpperCase()
                }}</span>
                <div>
                  <strong>{{ row.nickname || '未设置昵称' }}</strong>
                  <span>{{ row.email }}</span>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <span class="user-state" :class="row.status">
                <i></i>{{ row.status === 'active' ? '正常' : '已禁用' }}
              </span>
            </template>
          </el-table-column>

          <el-table-column label="传输记录" width="110">
            <template #default="{ row }">
              <span class="count-cell">{{ row.share_count }} 条</span>
              <small class="bytes">{{ formatBytes(row.bytes) }}</small>
            </template>
          </el-table-column>

          <el-table-column label="存储配额" width="150">
            <template #default="{ row }">
              <span class="count-cell">
                {{
                  row.quota_mb
                    ? formatBytes(row.used_bytes) + ' / ' + row.quota_mb + ' MB'
                    : '不限制'
                }}
              </span>
              <small v-if="row.quota_mb" class="bytes">
                <span class="quota-bar"><i :style="{ width: quotaPercent(row) + '%' }"></i></span>
              </small>
            </template>
          </el-table-column>

          <el-table-column label="注册时间" width="150">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>

          <el-table-column label="最近登录" width="160">
            <template #default="{ row }">
              <span v-if="row.last_login_at">{{ formatDate(row.last_login_at) }}</span>
              <span v-else class="muted">从未登录</span>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="252" fixed="right">
            <template #default="{ row }">
              <div class="row-actions">
                <button type="button" @click="viewShares(row)">清单</button>
                <span>·</span>
                <button type="button" @click="openQuota(row)">配额</button>
                <span>·</span>
                <button type="button" @click="toggleStatus(row)">
                  {{ row.status === 'active' ? '禁用' : '启用' }}
                </button>
                <span>·</span>
                <button type="button" @click="openReset(row)">重置密码</button>
                <span>·</span>
                <button class="danger" type="button" @click="remove(row)">删除</button>
              </div>
            </template>
          </el-table-column>

          <template #empty>
            <div class="empty-block">
              <el-icon :size="24"><User /></el-icon>
              <span>还没有注册用户</span>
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

    <el-dialog v-model="quotaVisible" title="调整存储配额" width="400px" align-center>
      <p class="dialog-tip">
        为 <strong>{{ currentUser?.email }}</strong> 设置个人存储上限，0 表示跟随站点默认值。
      </p>
      <el-form label-position="top">
        <el-form-item label="配额（MB）">
          <el-input-number
            v-model="quotaValue"
            :min="0"
            :max="1048576"
            :step="1024"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="quotaVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingQuota" @click="submitQuota">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resetVisible" title="重置用户密码" width="420px" align-center>
      <p class="dialog-tip">
        为 <strong>{{ currentUser?.email }}</strong> 设置一个新的登录密码。
      </p>
      <el-form label-position="top">
        <el-form-item label="新密码">
          <el-input
            v-model="resetForm.password"
            type="password"
            show-password
            size="large"
            placeholder="至少 8 位"
          />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="resetForm.confirm" type="password" show-password size="large" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetVisible = false">取消</el-button>
        <el-button type="primary" :loading="resetting" @click="submitReset">确认重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Refresh, Search, Setting, User } from '@element-plus/icons-vue'
import {
  adminDeleteUser,
  adminResetUserPassword,
  adminSetUserQuota,
  adminSetUserStatus,
  adminUsers
} from '@/api'
import { formatBytes, formatDate } from '@/utils/format'

const router = useRouter()
const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(15)
const keyword = ref('')
const status = ref('')
const summary = reactive({ total: 0, active: 0, disabled: 0, new_7d: 0 })

const resetVisible = ref(false)
const resetting = ref(false)
const currentUser = ref(null)
const resetForm = reactive({ password: '', confirm: '' })

const quotaVisible = ref(false)
const savingQuota = ref(false)
const quotaValue = ref(0)

function quotaPercent(row) {
  if (!row.quota_mb) return 0
  return Math.min(100, Math.round((row.used_bytes / (row.quota_mb * 1024 * 1024)) * 100))
}

function viewShares(row) {
  router.push({ path: '/console/shares', query: { keyword: row.email } })
}

function openQuota(row) {
  currentUser.value = row
  quotaValue.value = row.quota_mb || 0
  quotaVisible.value = true
}

async function submitQuota() {
  if (!currentUser.value) return
  savingQuota.value = true
  try {
    await adminSetUserQuota(currentUser.value.id, quotaValue.value)
    ElMessage.success('配额已更新')
    quotaVisible.value = false
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingQuota.value = false
  }
}

async function load() {
  loading.value = true
  try {
    const data = await adminUsers({
      page: page.value,
      size: size.value,
      keyword: keyword.value || undefined,
      status: status.value || undefined
    })
    rows.value = data.items
    total.value = data.total
    Object.assign(summary, data.summary)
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

async function toggleStatus(row) {
  const next = row.status === 'active' ? 'disabled' : 'active'
  const label = next === 'disabled' ? '禁用' : '启用'
  try {
    await ElMessageBox.confirm(
      next === 'disabled'
        ? `禁用后 ${row.email} 将无法登录，已上传的分享仍可正常取件。`
        : `确认恢复 ${row.email} 的登录权限？`,
      `${label}用户`,
      { confirmButtonText: label, cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  try {
    await adminSetUserStatus(row.id, next)
    ElMessage.success(`已${label}`)
    load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function openReset(row) {
  currentUser.value = row
  resetForm.password = ''
  resetForm.confirm = ''
  resetVisible.value = true
}

async function submitReset() {
  if (resetForm.password.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (resetForm.password !== resetForm.confirm) return ElMessage.warning('两次输入的密码不一致')
  resetting.value = true
  try {
    await adminResetUserPassword(currentUser.value.id, resetForm.password)
    ElMessage.success('密码已重置，请通知用户')
    resetVisible.value = false
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    resetting.value = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `删除 ${row.email} 后，该用户的传输记录会转为匿名记录，无法恢复账号。`,
      '删除用户',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  try {
    await adminDeleteUser(row.id)
    ElMessage.success('用户已删除')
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
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.sum-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 15px 18px;
  border-radius: 14px;
  background: var(--card);
  border: 1px solid var(--line);
}

.sum-card span {
  font-size: 12px;
  color: var(--ink-500);
}

.sum-card strong {
  font-size: 22px;
  letter-spacing: -0.5px;
  color: var(--ink-900);
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
}

.user-avatar {
  width: 34px;
  height: 34px;
  flex: 0 0 auto;
  border-radius: 11px;
  display: grid;
  place-items: center;
  font-size: 13px;
  font-weight: 800;
  color: var(--brand-700);
  background: var(--brand-50);
  border: 1px solid var(--brand-100);
}

.user-cell strong {
  display: block;
  font-size: 12.5px;
  color: var(--ink-800);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-cell span:not(.user-avatar) {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-state {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
}

.user-state i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}

.user-state.active {
  color: #0f8a63;
  background: rgba(18, 184, 134, 0.1);
}

.user-state.disabled {
  color: var(--ink-500);
  background: var(--bg-soft);
}

.count-cell {
  display: block;
  font-size: 12px;
  color: var(--ink-700);
}

.bytes {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.quota-bar {
  display: block;
  width: 100%;
  height: 4px;
  margin-top: 4px;
  border-radius: 999px;
  background: var(--line);
  overflow: hidden;
}

.quota-bar i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: var(--grad-brand);
}

.muted {
  font-size: 11px;
  color: var(--ink-400);
}

.row-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  flex-wrap: nowrap;
  white-space: nowrap;
}

.row-actions button {
  border: 0;
  background: none;
  padding: 0;
  color: var(--brand-600);
  cursor: pointer;
}

.row-actions button.danger {
  color: #d1453f;
}

.dialog-tip {
  margin-bottom: 16px;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--ink-500);
}

@media (max-width: 900px) {
  .summary {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
