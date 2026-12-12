<template>
  <AuthShell
    eyebrow="WELCOME BACK"
    title="MEMBER SIGN IN"
    heading="登录你的快传账号"
    subtitle="登录后上传的文件会写入个人历史；不登录也可以继续匿名传输。"
  >
    <el-form :model="form" label-position="top" class="auth-form" @submit.prevent="submit">
      <el-form-item label="邮箱 / 用户名">
        <el-input v-model="form.email" size="large" placeholder="you@example.com 或 admin" autocomplete="username">
          <template #prefix><el-icon><Message /></el-icon></template>
        </el-input>
      </el-form-item>
      <el-form-item label="密码">
        <el-input
          v-model="form.password"
          size="large"
          type="password"
          show-password
          placeholder="请输入密码"
          autocomplete="current-password"
          @keyup.enter="submit"
        >
          <template #prefix><el-icon><Lock /></el-icon></template>
        </el-input>
      </el-form-item>

      <button class="btn-grad auth-submit" type="button" :disabled="loading" @click="submit">
        {{ loading ? '登录中…' : '登录' }}
        <el-icon v-if="!loading"><Right /></el-icon>
      </button>

      <div class="auth-foot">
        <template v-if="allowRegistration">
          <span>还没有账号？</span>
          <router-link :to="{ name: 'register', query: route.query }">用邮箱注册</router-link>
        </template>
        <span v-else>站点暂未开放注册</span>
      </div>
      <p class="privacy-note">匿名用户不会生成个人历史记录；你的提取码仍然可以正常分享。</p>
      <p class="privacy-note">管理员使用同一个登录入口，登录后右上角会多出「后台管理」。</p>
    </el-form>
  </AuthShell>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Lock, Message, Right } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'

const app = useAppStore()
const user = useUserStore()
const route = useRoute()
const router = useRouter()
const loading = ref(false)
const form = reactive({ email: '', password: '' })
const allowRegistration = computed(() => Boolean(app.site?.settings?.allow_registration))

onMounted(() => {
  if (!app.site) app.bootstrap()
})

function destination() {
  const redirect = String(route.query.redirect || '')
  return redirect.startsWith('/') && !redirect.startsWith('//') ? redirect : '/account'
}

async function submit() {
  const account = form.email.trim()
  if (!account) {
    ElMessage.warning('请输入邮箱或用户名')
    return
  }
  if (account.includes('@') && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(account)) {
    ElMessage.warning('请输入正确的邮箱地址')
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
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-form {
  margin-top: 26px;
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
  align-items: center;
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

.auth-foot a:hover {
  text-decoration: underline;
}

.privacy-note {
  margin-top: 16px;
  text-align: center;
  font-size: 11px;
  line-height: 1.7;
  color: var(--ink-400);
}
</style>
