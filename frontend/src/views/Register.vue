<template>
  <AuthShell
    eyebrow="CREATE ACCOUNT"
    title="EMAIL SIGN UP"
    heading="用邮箱，建一个快传账号"
    subtitle="验证码会发送到你的邮箱。注册后，上传记录会留在个人中心，换设备也能查。"
  >
    <el-alert
      v-if="!allowRegistration"
      class="closed-tip"
      type="info"
      :closable="false"
      show-icon
      title="站点暂未开放注册"
      description="管理员启用注册并配置邮件服务器后，这里就可以创建账号。"
    />
    <el-alert
      v-else-if="!emailReady"
      class="closed-tip"
      type="warning"
      :closable="false"
      show-icon
      title="邮件服务尚未配置"
      description="注册开关已开启，但管理员还没有配置 SMTP，暂时无法发送验证码。"
    />

    <el-form
      :model="form"
      label-position="top"
      class="auth-form"
      :disabled="!allowRegistration || !emailReady"
      @submit.prevent="submit"
    >
      <el-form-item label="邮箱">
        <el-input
          v-model="form.email"
          size="large"
          placeholder="you@example.com"
          autocomplete="email"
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
          />
          <button
            class="code-btn"
            type="button"
            :disabled="!allowRegistration || !emailReady || sending || countdown > 0"
            @click="sendCode"
          >
            {{ countdown > 0 ? `${countdown}s` : sending ? '发送中…' : '获取验证码' }}
          </button>
        </div>
      </el-form-item>

      <div class="two-col">
        <el-form-item label="昵称">
          <el-input v-model="form.nickname" size="large" maxlength="32" placeholder="选填" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            size="large"
            type="password"
            show-password
            placeholder="至少 8 位"
            autocomplete="new-password"
          />
        </el-form-item>
      </div>

      <el-form-item label="确认密码">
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

      <button
        class="btn-grad auth-submit"
        type="button"
        :disabled="loading || !allowRegistration || !emailReady"
        @click="submit"
      >
        {{ loading ? '创建中…' : '创建账号' }}
        <el-icon v-if="!loading"><Right /></el-icon>
      </button>

      <div class="auth-foot">
        <span>已经有账号？</span>
        <router-link :to="{ name: 'login', query: route.query }">直接登录</router-link>
      </div>
    </el-form>
  </AuthShell>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Message, Right } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { sendEmailCode } from '@/api'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'

const app = useAppStore()
const user = useUserStore()
const route = useRoute()
const router = useRouter()
const loading = ref(false)
const sending = ref(false)
const countdown = ref(0)
const form = reactive({ email: '', code: '', nickname: '', password: '', confirm: '' })
const allowRegistration = computed(() => Boolean(app.site?.settings?.allow_registration))
const emailReady = computed(() => Boolean(app.site?.settings?.email_ready))
let timer = null

onMounted(() => {
  if (!app.site) app.bootstrap()
})
onUnmounted(() => timer && clearInterval(timer))

function validEmail(value) {
  return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value)
}

function startCountdown(seconds = 60) {
  countdown.value = seconds
  timer && clearInterval(timer)
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

async function sendCode() {
  if (!allowRegistration.value || !emailReady.value) {
    ElMessage.warning('注册或邮件服务尚未开启')
    return
  }
  if (!validEmail(form.email.trim())) {
    ElMessage.warning('请先填写正确的邮箱')
    return
  }
  sending.value = true
  try {
    const data = await sendEmailCode({ email: form.email.trim() })
    ElMessage.success(`验证码已发送，${Math.round((data.expires_in || 600) / 60)} 分钟内有效`)
    startCountdown(60)
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    sending.value = false
  }
}

async function submit() {
  if (!validEmail(form.email.trim())) return ElMessage.warning('请填写正确的邮箱')
  if (!/^\d{6}$/.test(form.code)) return ElMessage.warning('请输入 6 位邮箱验证码')
  if (form.password.length < 8) return ElMessage.warning('密码至少 8 位')
  if (form.password !== form.confirm) return ElMessage.warning('两次输入的密码不一致')

  loading.value = true
  try {
    await user.register({
      email: form.email.trim(),
      code: form.code,
      password: form.password,
      nickname: form.nickname.trim() || null
    })
    ElMessage.success('账号创建成功')
    router.replace('/account')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-form {
  margin-top: 24px;
}

.closed-tip {
  margin-top: 24px;
  border-radius: 12px;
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
  flex: 0 0 116px;
  border: 1px solid var(--brand-200);
  border-radius: 10px;
  background: var(--brand-50);
  color: var(--brand-700);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.18s ease;
}

.code-btn:hover:not(:disabled) {
  border-color: var(--brand-400);
  transform: translateY(-1px);
}

.code-btn:disabled {
  opacity: 0.55;
  cursor: default;
}

.two-col {
  display: grid;
  grid-template-columns: 0.8fr 1.2fr;
  gap: 0 14px;
}

.auth-submit {
  width: 100%;
  height: 48px;
  margin-top: 4px;
  border-radius: 13px;
  font-size: 15px;
}

.auth-foot {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin-top: 20px;
  font-size: 12.5px;
  color: var(--ink-500);
}

.auth-foot a {
  color: var(--brand-700);
  font-weight: 600;
}

@media (max-width: 520px) {
  .two-col {
    grid-template-columns: 1fr;
  }
}
</style>
