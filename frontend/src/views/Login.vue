<template>
  <AuthShell
    eyebrow="WELCOME BACK"
    title="MEMBER SIGN IN"
    heading="登录你的快传账号"
    :subtitle="
      mode === 'password'
        ? '登录后上传的文件会写入个人历史；不登录也可以继续匿名传输。'
        : '密码连续错误后，可用邮箱验证码直接登录，登录后还能免原密码重置密码。'
    "
  >
    <div class="auth-body">
      <div v-if="mode === 'email'" class="email-tip" :class="{ warn: !emailReady }">
        <el-icon><Message /></el-icon>
        <span>{{ emailTip }}</span>
      </div>

      <el-form :model="form" label-position="top" class="auth-form" @submit.prevent="submit">
        <el-form-item label="邮箱 / 用户名">
          <el-input
            v-model="form.email"
            size="large"
            placeholder="you@example.com 或 admin"
            autocomplete="username"
          >
            <template #prefix
              ><el-icon><Message /></el-icon
            ></template>
          </el-input>
        </el-form-item>

        <el-form-item v-if="mode === 'password'">
          <template #label>
            <span class="label-row">
              <span>密码</span>
              <router-link class="label-link" :to="{ name: 'forgot', query: forgotQuery }">
                忘记密码？
              </router-link>
            </span>
          </template>
          <el-input
            v-model="form.password"
            size="large"
            type="password"
            show-password
            placeholder="请输入登录密码"
            autocomplete="current-password"
            @keyup.enter="submit"
          >
            <template #prefix
              ><el-icon><Lock /></el-icon
            ></template>
          </el-input>
        </el-form-item>

        <el-form-item v-else label="邮箱验证码">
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

        <button class="btn-grad auth-submit" type="button" :disabled="loading" @click="submit">
          <span>{{ submitLabel }}</span>
          <el-icon v-if="!loading" class="submit-arrow"><Right /></el-icon>
        </button>
      </el-form>

      <div v-if="mode === 'email'" class="mode-switch">
        <button class="text-btn" type="button" @click="setMode('password')">改用密码登录</button>
      </div>

      <div class="auth-foot">
        <template v-if="allowRegistration">
          <span>还没有账号？</span>
          <router-link :to="{ name: 'register', query: route.query }">用邮箱注册</router-link>
        </template>
        <span v-else>站点暂未开放注册</span>
      </div>
    </div>

    <el-dialog
      v-model="resetVisible"
      title="是否修改登录密码"
      width="420px"
      align-center
      :close-on-click-modal="false"
      @closed="finishLogin"
    >
      <p class="reset-tip">
        你已通过邮箱验证码登录，<strong>无需输入原密码</strong>即可设置新的登录密码。
        暂时不改也可以，之后仍可在个人中心修改。
      </p>
      <el-form label-position="top" class="reset-form" @submit.prevent="confirmReset">
        <el-form-item label="新密码">
          <el-input
            v-model="resetForm.password"
            size="large"
            type="password"
            show-password
            placeholder="至少 8 位"
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input
            v-model="resetForm.confirm"
            size="large"
            type="password"
            show-password
            placeholder="再输入一次"
            autocomplete="new-password"
            @keyup.enter="confirmReset"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="reset-foot">
          <button class="reset-skip" type="button" @click="finishLogin">暂时不改</button>
          <button
            class="btn-grad reset-save"
            type="button"
            :disabled="resetting"
            @click="confirmReset"
          >
            {{ resetting ? '保存中…' : '立即修改' }}
          </button>
        </div>
      </template>
    </el-dialog>
  </AuthShell>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Lock, Message, Right } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { userLoginEmailCode } from '@/api'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'

const app = useAppStore()
const user = useUserStore()
const route = useRoute()
const router = useRouter()
const loading = ref(false)
const sending = ref(false)
const countdown = ref(0)
const mode = ref('password')
const emailHint = ref('')
const emailReady = ref(true)
const form = reactive({ email: '', password: '', code: '' })
const resetVisible = ref(false)
const resetting = ref(false)
const resetTicket = ref('')
const resetForm = reactive({ password: '', confirm: '' })
const allowRegistration = computed(() => Boolean(app.site?.settings?.allow_registration))
const forgotQuery = computed(() => (form.email.trim() ? { account: form.email.trim() } : {}))
const submitLabel = computed(() => {
  if (loading.value) return mode.value === 'password' ? '登录中…' : '验证中…'
  return mode.value === 'password' ? '登录' : '验证并登录'
})
const emailTip = computed(() => {
  if (!emailReady.value) return '该账号绑定的邮箱暂时无法接收验证码，请联系管理员处理。'
  const target = emailHint.value
    ? `验证码将发送至 ${emailHint.value}`
    : '验证码将发送至账号绑定的邮箱'
  return `密码已连续错误，请改用邮箱验证码登录。${target}，验证通过后可直接重置密码。`
})
let timer = null

onMounted(() => {
  if (!app.site) app.bootstrap()
})
onUnmounted(() => {
  if (timer) clearInterval(timer)
})

function destination() {
  const redirect = String(route.query.redirect || '')
  return redirect.startsWith('/') && !redirect.startsWith('//') ? redirect : '/account'
}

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

function setMode(next) {
  if (mode.value === next) return
  mode.value = next
  form.code = ''
}

function switchToEmail(detail = {}) {
  mode.value = 'email'
  form.code = ''
  if (detail.account) form.email = detail.account
  emailHint.value = detail.email_hint || ''
  emailReady.value = detail.email_login_ready !== false
}

async function sendCode() {
  const account = form.email.trim()
  if (!validAccount(account)) {
    ElMessage.warning('请先填写正确的邮箱或用户名')
    return
  }
  sending.value = true
  try {
    const data = await userLoginEmailCode({ account })
    emailHint.value = data?.email_hint || emailHint.value
    ElMessage.success(`验证码已发送，${Math.round((data?.expires_in || 600) / 60)} 分钟内有效`)
    startCountdown(60)
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    sending.value = false
  }
}

async function submit() {
  if (mode.value === 'email') return submitEmailCode()

  const account = form.email.trim()
  if (!validAccount(account)) {
    ElMessage.warning('请输入邮箱或用户名')
    return
  }
  if (!form.password) {
    ElMessage.warning('请输入密码')
    return
  }
  loading.value = true
  try {
    await user.login({ email: account, password: form.password })
    ElMessage.success('欢迎回来')
    router.replace(destination())
  } catch (error) {
    if (error.detail?.email_login_required) {
      switchToEmail(error.detail)
      ElMessage.warning(error.message)
    } else {
      ElMessage.error(error.message)
    }
  } finally {
    loading.value = false
  }
}

async function submitEmailCode() {
  const account = form.email.trim()
  if (!validAccount(account)) {
    ElMessage.warning('请输入邮箱或用户名')
    return
  }
  if (!/^\d{6}$/.test(form.code)) {
    ElMessage.warning('请输入 6 位邮箱验证码')
    return
  }
  loading.value = true
  try {
    const data = await user.loginByEmail({ account, code: form.code })
    ElMessage.success('登录成功')
    if (data?.password_reset_ticket) {
      resetTicket.value = data.password_reset_ticket
      resetForm.password = ''
      resetForm.confirm = ''
      resetVisible.value = true
    } else {
      router.replace(destination())
    }
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function finishLogin() {
  resetVisible.value = false
  resetTicket.value = ''
  router.replace(destination())
}

async function confirmReset() {
  if (resetForm.password.length < 8) return ElMessage.warning('密码至少 8 位')
  if (resetForm.password !== resetForm.confirm) return ElMessage.warning('两次输入的密码不一致')
  resetting.value = true
  try {
    await user.resetPassword({ ticket: resetTicket.value, new_password: resetForm.password })
    ElMessage.success('密码已重置，请牢记新密码')
    finishLogin()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    resetting.value = false
  }
}
</script>

<style scoped>
.auth-body {
  animation: auth-rise 0.52s cubic-bezier(0.22, 0.8, 0.28, 1) both;
}

/* 标签行：右侧放「忘记密码」入口 */
.label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.label-link {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--brand-700);
}

.label-link:hover {
  text-decoration: underline;
}

/* 验证码模式的说明条 */
.email-tip {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-top: 16px;
  padding: 11px 13px;
  border-radius: 12px;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--brand-800);
  background: rgb(var(--brand-rgb) / 0.07);
  box-shadow: 0 0 0 1px rgb(var(--brand-rgb) / 0.13) inset;
}

.email-tip .el-icon {
  flex: none;
  margin-top: 1px;
  color: var(--brand-500);
}

.email-tip.warn {
  color: #8a5a12;
  background: rgba(214, 150, 42, 0.1);
  box-shadow: 0 0 0 1px rgba(214, 150, 42, 0.22) inset;
}

.email-tip.warn .el-icon {
  color: #b8791d;
}

/* 表单 */
.auth-form {
  margin-top: 20px;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.auth-form :deep(.el-form-item__label) {
  width: 100%;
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

.submit-arrow {
  transition: transform 0.22s ease;
}

.auth-submit:hover .submit-arrow {
  transform: translateX(3px);
}

/* 验证码模式下返回密码登录 */
.mode-switch {
  display: flex;
  justify-content: center;
  margin-top: 14px;
}

.text-btn {
  border: 0;
  background: none;
  padding: 0;
  font-size: 12.5px;
  color: var(--brand-700);
  cursor: pointer;
}

.text-btn:hover {
  text-decoration: underline;
}

/* 底部引导与说明 */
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

/* 改密弹窗 */
.reset-tip {
  margin: 0 0 18px;
  font-size: 13px;
  line-height: 1.9;
  color: var(--ink-500);
}

.reset-tip strong {
  color: var(--brand-700);
}

.reset-form {
  margin-top: 4px;
}

.reset-foot {
  display: flex;
  justify-content: center;
  gap: 12px;
}

.reset-skip {
  min-width: 132px;
  height: 42px;
  padding: 0 20px;
  border: 1px solid var(--line-strong);
  border-radius: 11px;
  background: transparent;
  color: var(--ink-500);
  font-size: 13.5px;
  cursor: pointer;
  transition: all 0.18s ease;
}

.reset-skip:hover {
  border-color: var(--brand-300);
  color: var(--brand-700);
}

.reset-save {
  min-width: 156px;
  height: 42px;
  padding: 0 20px;
  border-radius: 11px;
  font-size: 13.5px;
}

/* 暗色 */
html.dark .email-tip {
  color: #bfe7e2;
  background: rgba(116, 201, 197, 0.1);
  box-shadow: 0 0 0 1px rgba(116, 201, 197, 0.18) inset;
}

html.dark .email-tip.warn {
  color: #f0cc9a;
  background: rgba(214, 150, 42, 0.12);
  box-shadow: 0 0 0 1px rgba(214, 150, 42, 0.24) inset;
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

html.dark .reset-skip {
  border-color: rgba(116, 201, 197, 0.22);
  color: var(--ink-300);
}

html.dark .auth-submit,
html.dark .reset-save {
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
