<template>
  <div class="admin" :class="{ collapsed }">
    <aside class="sidebar">
      <div class="brand-row">
        <SiteLogo :size="30" :compact="true" :icon-only="collapsed" />
        <button
          class="collapse-btn"
          type="button"
          :title="collapsed ? '展开菜单' : '收起菜单'"
          @click="collapsed = !collapsed"
        >
          <el-icon :size="15"><Expand v-if="collapsed" /><Fold v-else /></el-icon>
        </button>
      </div>

      <nav class="menu">
        <div v-for="group in menuGroups" :key="group.title" class="menu-group">
          <p v-if="!collapsed" class="menu-group-label">{{ group.title }}</p>
          <router-link
            v-for="item in group.items"
            :key="item.path"
            :to="item.path"
            class="menu-item"
            :style="{ '--ic': item.color }"
            :title="item.label"
          >
            <span class="ic">
              <el-icon :size="16"><component :is="item.icon" /></el-icon>
            </span>
            <span v-if="!collapsed" class="label">{{ item.label }}</span>
            <i v-if="item.badge && !collapsed" class="badge">{{ item.badge }}</i>
          </router-link>
        </div>
      </nav>
    </aside>

    <div class="main">
      <header class="topbar">
        <button class="menu-toggle" type="button" @click="drawer = true">
          <el-icon><Menu /></el-icon>
        </button>
        <div class="crumbs">
          <span>控制台</span>
          <el-icon><ArrowRight /></el-icon>
          <strong>{{ route.meta.title || '仪表盘' }}</strong>
        </div>

        <div class="top-actions">
          <router-link to="/" class="visit" target="_blank">
            <el-icon><Monitor /></el-icon> 访问前台
          </router-link>
          <button
            class="icon-btn"
            type="button"
            :title="isDark ? '切换浅色' : '切换深色'"
            @click="app.toggleTheme()"
          >
            <el-icon><Sunny v-if="isDark" /><Moon v-else /></el-icon>
          </button>
          <el-dropdown
            trigger="click"
            placement="bottom-end"
            popper-class="admin-theme-dropdown"
            @command="app.setColorTheme"
          >
            <button class="icon-btn" type="button" title="切换主题配色">
              <el-icon><Brush /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="item in colorThemes" :key="item.key" :command="item.key">
                  <span class="theme-dot" :style="{ background: item.dot }"></span>
                  <span class="theme-name">{{ item.label }}</span>
                  <el-icon v-if="app.colorTheme === item.key" class="theme-check"><Check /></el-icon>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-dropdown trigger="click" @command="onCommand">
            <div class="user">
              <span class="avatar">{{ initial }}</span>
              <span class="name">{{ user.displayName }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="password">
                  <el-icon><Lock /></el-icon> 修改密码
                </el-dropdown-item>
                <el-dropdown-item command="front">
                  <el-icon><Monitor /></el-icon> 返回前台
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>

    <el-drawer v-model="drawer" direction="ltr" size="240px" :with-header="false">
      <div class="drawer-head"><SiteLogo :size="30" /></div>
      <nav class="drawer-menu">
        <router-link
          v-for="item in menus"
          :key="item.path"
          :to="item.path"
          class="drawer-item"
          :style="{ '--ic': item.color }"
          @click="drawer = false"
        >
          <span class="ic"><el-icon :size="15"><component :is="item.icon" /></el-icon></span>
          {{ item.label }}
        </router-link>
      </nav>
    </el-drawer>

    <el-dialog v-model="passwordDialog" title="修改管理员密码" width="420px" align-center>
      <el-form label-position="top">
        <el-form-item label="原密码">
          <el-input v-model="passwordForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码（至少 8 位）">
          <el-input v-model="passwordForm.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="passwordForm.confirm" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialog = false">取消</el-button>
        <el-button type="primary" :loading="savingPassword" @click="submitPassword">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowDown,
  ArrowRight,
  Brush,
  ChatLineSquare,
  Check,
  DataAnalysis,
  Document,
  Expand,
  Files,
  Fold,
  Help,
  Lock,
  Menu,
  Monitor,
  PieChart,
  Setting,
  Sunny,
  Moon,
  SwitchButton,
  TrendCharts,
  User,
  Warning
} from '@element-plus/icons-vue'
import SiteLogo from '@/components/SiteLogo.vue'
import { adminMe } from '@/api'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const app = useAppStore()
const user = useUserStore()

const collapsed = ref(false)
const drawer = ref(false)
const isDark = computed(() => app.theme === 'dark')
const initial = computed(() => (user.displayName || 'A').slice(0, 1).toUpperCase())
const mustChangePassword = ref(false)

const colorThemes = [
  { key: 'teal', label: '清野绿', dot: 'linear-gradient(135deg, #43b0ac, #1a8683)' },
  { key: 'ocean', label: '深海蓝', dot: 'linear-gradient(135deg, #5a94f2, #1f57bd)' },
  { key: 'sunset', label: '暖霞橙', dot: 'linear-gradient(135deg, #fa8547, #c4531f)' },
  { key: 'violet', label: '夜幕紫', dot: 'linear-gradient(135deg, #987cfb, #6643d1)' },
  { key: 'sakura', label: '樱雾粉', dot: 'linear-gradient(135deg, #f97fa6, #cd4575)' }
]

const menuGroups = [
  {
    title: '概览',
    items: [{ path: '/console/dashboard', label: '仪表盘', icon: DataAnalysis, color: '#3b82f6' }]
  },
  {
    title: '内容管理',
    items: [
      { path: '/console/shares', label: '传输记录', icon: Document, color: '#06b6d4' },
      { path: '/console/texts', label: '文本管理', icon: ChatLineSquare, color: '#8b5cf6' },
      { path: '/console/files', label: '文件管理', icon: Files, color: '#ec4899' }
    ]
  },
  {
    title: '数据',
    items: [
      { path: '/console/storage', label: '存储空间', icon: PieChart, color: '#22c55e' },
      { path: '/console/stats', label: '访问统计', icon: TrendCharts, color: '#6366f1' }
    ]
  },
  {
    title: '用户与安全',
    items: [
      { path: '/console/users', label: '用户管理', icon: User, color: '#f59e0b' },
      { path: '/console/audit', label: '安全审计', icon: Warning, color: '#ef4444' }
    ]
  },
  {
    title: '系统',
    items: [
      { path: '/console/settings', label: '系统设置', icon: Setting, color: '#0ea5e9' },
      { path: '/console/about', label: '关于项目', icon: Help, color: '#14b8a6' }
    ]
  }
]

const menus = menuGroups.flatMap((group) => group.items)

const passwordDialog = ref(false)
const savingPassword = ref(false)
const passwordForm = reactive({ old_password: '', new_password: '', confirm: '' })

function onCommand(command) {
  if (command === 'logout') {
    user.logout()
    router.push('/login')
  } else if (command === 'password') {
    passwordForm.old_password = ''
    passwordForm.new_password = ''
    passwordForm.confirm = ''
    passwordDialog.value = true
  } else if (command === 'front') {
    window.open('/', '_blank')
  }
}

async function submitPassword() {
  if (!passwordForm.old_password || !passwordForm.new_password) {
    ElMessage.warning('请填写完整')
    return
  }
  if (passwordForm.new_password !== passwordForm.confirm) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  if (passwordForm.new_password.length < 8) {
    ElMessage.warning('新密码至少 8 位')
    return
  }
  savingPassword.value = true
  try {
    await user.changePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    ElMessage.success('密码已更新')
    mustChangePassword.value = false
    passwordDialog.value = false
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingPassword.value = false
  }
}

onMounted(async () => {
  if (!app.site) app.bootstrap()
  user.bootstrap()
  try {
    const me = await adminMe()
    mustChangePassword.value = Boolean(me.must_change_password)
    if (mustChangePassword.value) {
      ElMessageBox.confirm(
        '当前使用的是初始密码，建议立即修改，以免后台被他人登录。',
        '安全提示',
        { confirmButtonText: '去修改', cancelButtonText: '稍后', type: 'warning' }
      )
        .then(() => {
          passwordDialog.value = true
        })
        .catch(() => {})
    }
  } catch (error) {
    ElMessage.error(error.message || '没有管理员权限')
    router.push('/')
  }
})
</script>

<style scoped>
.admin {
  min-height: 100vh;
  background: rgba(246, 252, 251, 0.5);
}

html.dark .admin {
  background: rgba(12, 26, 25, 0.55);
}

/* ---------------- 侧栏 ---------------- */
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: 240px;
  background: var(--card);
  border-right: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  padding: 14px 12px 12px;
  z-index: 30;
  overflow: hidden;
  transition: width 0.22s ease, padding 0.22s ease;
}

/* 顶部环境光，让侧栏有层次但不干扰内容 */
.sidebar::before {
  content: '';
  position: absolute;
  inset: 0 0 auto 0;
  height: 220px;
  background:
    radial-gradient(130% 100% at 0% 0%, rgb(var(--brand-rgb) / 0.14), transparent 70%),
    radial-gradient(90% 70% at 100% 0%, rgb(var(--brand-rgb) / 0.06), transparent 72%);
  pointer-events: none;
}

.collapsed .sidebar {
  width: 78px;
  padding-left: 10px;
  padding-right: 10px;
}

.brand-row {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 2px 4px 14px 6px;
  margin-bottom: 6px;
  border-bottom: 1px solid var(--line);
}

.collapsed .brand-row {
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 2px 0 12px;
}

.menu {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 12px;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 12px 2px 8px;
  scrollbar-width: none;
}

.menu::-webkit-scrollbar {
  display: none;
}

.menu-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.menu-group-label {
  padding: 0 10px 6px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: var(--ink-400);
}

.menu-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  height: 40px;
  padding: 0 10px;
  border-radius: 12px;
  color: var(--ink-700);
  font-size: 13.5px;
  white-space: nowrap;
  transition: background 0.18s ease, color 0.18s ease, box-shadow 0.18s ease;
}

.menu-item .ic,
.drawer-item .ic {
  flex: 0 0 auto;
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 9px;
  color: var(--ic);
  background: color-mix(in srgb, var(--ic) 12%, transparent);
  transition: background 0.18s ease, color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.menu-item:hover {
  background: color-mix(in srgb, var(--ic) 8%, transparent);
  color: var(--ink-900);
}

.menu-item:hover .ic {
  background: color-mix(in srgb, var(--ic) 18%, transparent);
  transform: translateY(-1px);
}

.menu-item.router-link-exact-active {
  background: color-mix(in srgb, var(--ic) 11%, transparent);
  color: var(--ink-900);
  font-weight: 600;
}

.menu-item.router-link-exact-active .ic {
  color: #fff;
  background: linear-gradient(140deg, var(--ic), color-mix(in srgb, var(--ic) 78%, #0b1220));
  box-shadow: 0 8px 16px -8px color-mix(in srgb, var(--ic) 72%, transparent);
}

html.dark .menu-item.router-link-exact-active {
  background: color-mix(in srgb, var(--ic) 18%, transparent);
}

.badge {
  margin-left: auto;
  font-size: 10px;
  font-style: normal;
  padding: 2px 7px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--ic) 16%, transparent);
  color: var(--ic);
}

.collapsed .menu {
  gap: 10px;
  padding-top: 10px;
}

.collapsed .menu-item {
  justify-content: center;
  height: 42px;
  padding: 0;
}

/* 侧栏折叠：去掉了原来那块实心白底，改成描边玻璃圆钮，和顶栏图标按钮同一套语言 */
.collapse-btn {
  position: relative;
  flex: 0 0 auto;
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  border-radius: 999px;
  border: 1px solid rgb(var(--brand-rgb) / 0.22);
  background: transparent;
  color: var(--ink-500);
  cursor: pointer;
  transition:
    color 0.18s ease,
    border-color 0.18s ease,
    background 0.18s ease,
    transform 0.16s ease;
}

.collapse-btn:hover {
  color: var(--brand-600);
  border-color: rgb(var(--brand-rgb) / 0.45);
  background: rgb(var(--brand-rgb) / 0.1);
  transform: scale(1.06);
}

.collapse-btn:active {
  transform: scale(0.93);
}

.collapse-btn:focus-visible {
  outline: 2px solid var(--brand-500);
  outline-offset: 2px;
}

html.dark .collapse-btn {
  border-color: rgba(116, 201, 197, 0.24);
  color: var(--ink-400);
}

html.dark .collapse-btn:hover {
  color: var(--brand-300);
  border-color: rgba(116, 201, 197, 0.48);
  background: rgba(116, 201, 197, 0.14);
}

/* ---------------- 主区 ---------------- */
.main {
  margin-left: 240px;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  transition: margin-left 0.22s ease;
}

.collapsed .main {
  margin-left: 78px;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  height: 62px;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 0 24px;
  background: var(--glass-strong);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  border-bottom: 1px solid var(--glass-border);
}

html.dark .topbar {
  background: var(--glass-strong);
}

.menu-toggle {
  display: none;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--ink-700);
  width: 34px;
  height: 34px;
  border-radius: 9px;
}

.crumbs {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13px;
  color: var(--ink-400);
}

.crumbs strong {
  color: var(--ink-800);
  font-weight: 600;
}

.top-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 10px;
}

.visit {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  color: var(--ink-500);
  padding: 7px 11px;
  border-radius: 8px;
  border: 1px solid var(--line);
}

.visit:hover {
  color: var(--brand-700);
  border-color: var(--brand-200);
}

.icon-btn {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink-500);
  display: grid;
  place-items: center;
  cursor: pointer;
}

.icon-btn:hover {
  color: var(--brand-600);
  border-color: var(--brand-200);
}

:global(.admin-theme-dropdown) {
  padding: 6px;
  border-radius: 14px;
  border: 1px solid var(--glass-border);
  background: var(--glass-strong);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  box-shadow: 0 24px 60px -28px var(--glass-shadow);
}

:global(.admin-theme-dropdown .el-dropdown-menu__item) {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 12px;
  border-radius: 9px;
  font-size: 13px;
}

:global(.admin-theme-dropdown .theme-dot) {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  box-shadow: 0 0 0 2px rgb(255 255 255 / 0.85);
}

:global(.admin-theme-dropdown .theme-name) {
  flex: 1;
}

:global(.admin-theme-dropdown .theme-check) {
  color: var(--brand-500);
  margin-left: auto;
}

.user {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 5px 8px 5px 5px;
  border-radius: 999px;
  transition: background 0.2s ease;
}

.user:hover {
  background: var(--bg-soft);
}

.avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 12.5px;
  font-weight: 700;
  color: #fff;
  background: var(--grad-brand);
}

.user .name {
  font-size: 13px;
  color: var(--ink-700);
}

.content {
  padding: 22px 24px 40px;
  flex: 1;
}

.drawer-head {
  padding: 10px 8px 18px;
}

.drawer-menu {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.drawer-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 11px;
  font-size: 13.5px;
  color: var(--ink-700);
  transition: background 0.18s ease, color 0.18s ease;
}

.drawer-item:hover {
  background: color-mix(in srgb, var(--ic) 8%, transparent);
  color: var(--ink-900);
}

.drawer-item.router-link-exact-active {
  background: color-mix(in srgb, var(--ic) 12%, transparent);
  color: var(--ink-900);
  font-weight: 600;
}

.drawer-item.router-link-exact-active .ic {
  color: #fff;
  background: linear-gradient(140deg, var(--ic), color-mix(in srgb, var(--ic) 78%, #0b1220));
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.18s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 900px) {
  .sidebar {
    display: none;
  }
  .main,
  .collapsed .main {
    margin-left: 0;
  }
  .menu-toggle {
    display: grid;
    place-items: center;
  }
  .content {
    padding: 16px 14px 32px;
  }
  .user .name {
    display: none;
  }
  .visit {
    display: none;
  }
}
</style>
