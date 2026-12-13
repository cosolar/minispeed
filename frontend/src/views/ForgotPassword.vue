<template>
  <AuthShell
    eyebrow="RESET PASSWORD"
    title="PASSWORD RECOVERY"
    heading="找回你的登录密码"
    subtitle="验证账号绑定的邮箱后即可重设密码，不需要输入原密码。"
  >
    <div class="reset-body">
      <div v-if="accountHint" class="hint-tip">
        <el-icon><Message /></el-icon>
        <span>{{ accountHint }}</span>
      </div>

      <el-form :model="form" label-position="top" class="auth-form" @submit.prevent="submit">
        <el-form-item label="邮箱 / 用户名">
          <el-input
            v-model="form.account"
            size="large"
            placeholder="you@example.com 或 admin"
            autocomplete="username"
          >
            <template #prefix
              ><el-icon><Message /></el-icon
            ></template>
          </el-input>
        </el-form-item>

        <el-form-item label="邮箱验证码">
          <div class="code-row">
            <el-input
              v-model="form.code"
              size="large"
              maxlength="6"
              placeholder="6 位验证码"
              autocomplete="one-time-code"
              @keyup.enter="submit"
            />
            <button
              class="code-btn"
              type="button"
              :disabled="sending || countdown > 0"
              @click="sendCode"
            >
              {{ countdown > 0 ? `${countdown}s` : sending ? '发送中…' : '获取验证码' }}
            </button>
          </div>
        </el-form-item>

        <el-form-item label="新密码">
          <el-input
            v-model="form.password"
            size="large"
            type="password"
            show-password
            placeholder="至少 8 位"
            autocomplete="new-password"
          >
            <template #prefix
              ><el-icon><Lock /></el-icon
            ></template>
          </el-input>
        </el-form-item>

        <el-form-item label="确认新密码">
          <el-input
            v-model="form.confirm"
            size="large"
            type="password"
            show-password
            placeholder="再输入一次"
            autocomplete="new-password"
            @keyup.enter="submit"
          />
        </el-form-item>

        <button class="btn-grad auth-submit" type="button" :disabled="loading" @click="submit">
          <span>{{ loading ? '提交中…' : '重置密码' }}</span>
          <el-icon v-if="!loading"><Right /></el-icon>
        </button>
      </el-form>

      <div class="auth-foot">
        <span>想起密码了？</span>
        <router-link :to="{ name: 'login' }">返回登录</router-link>
      </div>
    </div>
  </AuthShell>
</template>

<script setup>
import { computed, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Lock, Message, Right } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { userForgotPassword, userLoginEmailCode } from '@/api'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const sending = ref(false)
const countdown = ref(0)
const hint = ref('')
const form = reactive({
  account: String(route.query.account || ''),
  code: '',
  password: '',
  confirm: ''
})
const accountHint = computed(() => hint.value)
let timer = null

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

function validAccount(account) {
  if (!account) return false
  if (!account.includes('@')) return true
  return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(account)
}

function startCountdown(seconds = 60) {
  countdown.value = seconds
  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

async function sendCode() {
  const account = form.account.trim()
  if (!validAccount(account)) {
    ElMessage.warning('请先填写正确的邮箱或用户名')
    return
  }
  sending.value = true
  try {
    const data = await userLoginEmailCode({ account })
    hint.value = `验证码已发送至 ${data?.email_hint || '账号绑定的邮箱'}，10 分钟内有效`
    ElMessage.success('验证码已发送')
    startCountdown(60)
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    sending.value = false
  }
}

async function submit() {
  const account = form.account.trim()
  if (!validAccount(account)) return ElMessage.warning('请填写正确的邮箱或用户名')
  if (!/^\d{6}$/.test(form.code)) return ElMessage.warning('请输入 6 位邮箱验证码')
  if (form.password.length < 8) return ElMessage.warning('新密码至少 8 位')
  if (form.password !== form.confirm) return ElMessage.warning('两次输入的密码不一致')

  loading.value = true
  try {
    await userForgotPassword({
      account,
      code: form.code,
      new_password: form.password
    })
    ElMessage.success('密码已重置，请用新密码登录')
    router.replace({ name: 'login' })
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.reset-body {
  animation: auth-rise 0.52s cubic-bezier(0.22, 0.8, 0.28, 1) both;
}

.hint-tip {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-top: 20px;
  padding: 11px 13px;
  border-radius: 12px;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--brand-800);
  background: rgb(var(--brand-rgb) / 0.07);
  box-shadow: 0 0 0 1px rgb(var(--brand-rgb) / 0.13) inset;
}

.hint-tip .el-icon {
  flex: none;
  margin-top: 1px;
  color: var(--brand-500);
}

.auth-form {
  margin-top: 22px;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.auth-form :deep(.el-form-item__label) {
  padding-bottom: 7px;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.4px;
  color: var(--ink-500);
}

.auth-form :deep(.el-input__wrapper) {
  height: 50px;
  padding: 0 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.66);
  box-shadow:
    0 0 0 1px rgb(var(--brand-rgb) / 0.12) inset,
    0 1px 2px rgba(9, 66, 62, 0.03);
  transition:
    background 0.2s ease,
    box-shadow 0.2s ease;
}

.auth-form :deep(.el-input__wrapper:hover) {
  background: rgba(255, 255, 255, 0.8);
  box-shadow: 0 0 0 1px rgb(var(--brand-rgb) / 0.2) inset;
}

.auth-form :deep(.el-input__wrapper.is-focus) {
  background: #ffffff;
  box-shadow:
    0 0 0 1px rgb(var(--brand-rgb) / 0.5) inset,
    0 0 0 4px rgb(var(--brand-rgb) / 0.1);
}

.auth-form :deep(.el-input__prefix) {
  margin-right: 2px;
  color: var(--brand-500);
}

.auth-form :deep(.el-input__inner) {
  font-size: 13.5px;
}

.auth-form :deep(.el-input__inner::placeholder) {
  color: var(--ink-300);
}

.code-row {
  display: flex;
  gap: 10px;
  width: 100%;
}

.code-row .el-input {
  flex: 1;
}

.code-btn {
  flex: 0 0 112px;
  height: 50px;
  border: 1px solid rgb(var(--brand-rgb) / 0.22);
  border-radius: 14px;
  background: rgb(var(--brand-rgb) / 0.08);
  color: var(--brand-700);
  font-size: 12.5px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
  transition:
    background 0.18s ease,
    border-color 0.18s ease,
    transform 0.18s ease;
}

.code-btn:hover:not(:disabled) {
  border-color: rgb(var(--brand-rgb) / 0.4);
  background: rgb(var(--brand-rgb) / 0.14);
  transform: translateY(-1px);
}

.code-btn:disabled {
  opacity: 0.55;
  cursor: default;
}

.auth-submit {
  width: 100%;
  height: 50px;
  margin-top: 6px;
  border-radius: 14px;
  font-size: 14.5px;
  font-weight: 600;
  letter-spacing: 0.6px;
  box-shadow: 0 16px 30px -18px rgba(13, 92, 89, 0.9);
}

.auth-foot {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid rgb(var(--brand-rgb) / 0.1);
  font-size: 12.5px;
  color: var(--ink-500);
}

.auth-foot a {
  color: var(--brand-700);
  font-weight: 600;
}

.auth-foot a:hover {
  text-decoration: underline;
}

html.dark .hint-tip {
  color: #bfe7e2;
  background: rgba(116, 201, 197, 0.1);
  box-shadow: 0 0 0 1px rgba(116, 201, 197, 0.18) inset;
}

html.dark .auth-form :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.06);
  box-shadow: 0 0 0 1px rgba(116, 201, 197, 0.16) inset;
}

html.dark .auth-form :deep(.el-input__wrapper:hover) {
  background: rgba(255, 255, 255, 0.09);
  box-shadow: 0 0 0 1px rgba(116, 201, 197, 0.28) inset;
}

html.dark .auth-form :deep(.el-input__wrapper.is-focus) {
  background: rgba(255, 255, 255, 0.11);
  box-shadow:
    0 0 0 1px rgba(116, 201, 197, 0.5) inset,
    0 0 0 4px rgba(116, 201, 197, 0.12);
}

html.dark .code-btn {
  border-color: rgba(116, 201, 197, 0.24);
  background: rgba(116, 201, 197, 0.1);
  color: #cdeeea;
}

html.dark .auth-submit {
  background: linear-gradient(120deg, #2a8d88 0%, #1f7c78 52%, #176662 100%);
  box-shadow: 0 16px 30px -18px rgba(0, 0, 0, 0.9);
}

@keyframes auth-rise {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

@media (max-width: 520px) {
  .code-btn {
    flex: 0 0 96px;
  }
}
</style>
