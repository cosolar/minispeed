<template>
  <header class="site-header" :class="{ scrolled }">
    <div class="container head">
      <SiteLogo />

      <nav class="nav">
        <router-link
          v-for="item in navs"
          :key="item.key || item.path"
          :to="item.path"
          class="nav-link"
          :class="{ 'is-current': isNavActive(item) }"
        >
          {{ item.label }}
        </router-link>
      </nav>

      <div class="actions">
        <ThemeToggle />

        <el-dropdown
          trigger="click"
          placement="bottom-end"
          popper-class="theme-dropdown"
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

        <a
          class="gh"
          :href="repoUrl"
          target="_blank"
          rel="noopener"
          title="GitHub 开源仓库"
          aria-label="GitHub"
        >
          <svg viewBox="0 0 16 16" width="17" height="17" aria-hidden="true" fill="currentColor">
            <path
              d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"
            />
          </svg>
        </a>

        <el-dropdown
          trigger="click"
          placement="bottom-end"
          popper-class="user-dropdown"
          @command="handleCommand"
        >
          <button
            class="user-btn"
            :class="{ active: highlighted }"
            type="button"
            :title="userLabel"
          >
            <span v-if="user.loggedIn" class="avatar" :style="avatarStyle">
              <img v-if="user.avatarUrl" :src="user.avatarUrl" alt="" />
              <template v-else>{{ user.initial }}</template>
            </span>
            <el-icon v-else><User /></el-icon>
            <i v-if="highlighted" class="active-dot"></i>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <div v-if="user.loggedIn" class="dropdown-identity">
                <strong>{{ user.displayName }}</strong>
                <span>{{ user.user?.email }}</span>
              </div>

              <template v-if="user.loggedIn">
                <el-dropdown-item command="account"
                  ><el-icon><User /></el-icon>个人中心</el-dropdown-item
                >
                <el-dropdown-item command="security"
                  ><el-icon><Lock /></el-icon>修改密码</el-dropdown-item
                >
                <el-dropdown-item v-if="user.isAdmin" command="console"
                  ><el-icon><Monitor /></el-icon>后台管理</el-dropdown-item
                >
                <el-dropdown-item divided command="logout"
                  ><el-icon><SwitchButton /></el-icon>退出登录</el-dropdown-item
                >
              </template>
              <template v-else>
                <el-dropdown-item command="login"
                  ><el-icon><Right /></el-icon>登录</el-dropdown-item
                >
                <el-dropdown-item command="register"
                  ><el-icon><UserFilled /></el-icon>注册账号</el-dropdown-item
                >
              </template>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>

      <button class="mobile-menu" type="button" aria-label="打开菜单" @click="drawer = true">
        <span class="menu-bars"><i></i><i></i><i></i></span>
      </button>
    </div>

    <el-drawer v-model="drawer" direction="rtl" size="280px" :with-header="false" append-to-body>
      <div class="drawer-body">
        <div class="drawer-top">
          <SiteLogo :size="32" />
          <button class="drawer-close" type="button" aria-label="关闭菜单" @click="drawer = false">
            <el-icon><Close /></el-icon>
          </button>
        </div>

        <div class="drawer-user">
          <div v-if="user.loggedIn" class="drawer-identity">
            <span class="avatar" :style="avatarStyle">
              <img v-if="user.avatarUrl" :src="user.avatarUrl" alt="" />
              <template v-else>{{ user.initial }}</template>
            </span>
            <div>
              <strong>{{ user.displayName }}</strong><small>{{ user.user?.email }}</small>
            </div>
          </div>
          <template v-if="user.loggedIn">
            <router-link to="/account" class="drawer-user-link" @click="drawer = false"
              >个人中心</router-link
            >
            <router-link
              :to="{ path: '/account', query: { tab: 'settings' } }"
              class="drawer-user-link"
              @click="drawer = false"
              >修改密码</router-link
            >
            <button class="drawer-user-link" type="button" @click="logout">退出登录</button>
          </template>
          <template v-else>
            <router-link to="/login" class="drawer-user-link" @click="drawer = false"
              >登录</router-link
            >
            <router-link to="/register" class="drawer-user-link" @click="drawer = false"
              >注册账号</router-link
            >
          </template>
          <button v-if="user.isAdmin" class="drawer-user-link" type="button" @click="openConsole">
            后台管理
          </button>
        </div>

        <router-link
          v-for="item in navs"
          :key="item.key || item.path"
          :to="item.path"
          class="drawer-link"
          :class="{ 'is-current': isNavActive(item) }"
          @click="drawer = false"
        >
          {{ item.label }}
        </router-link>

        <div class="drawer-themes">
          <span class="drawer-themes-label">主题配色</span>
          <div class="theme-chips">
            <button
              v-for="item in colorThemes"
              :key="item.key"
              type="button"
              class="theme-chip"
              :class="{ active: app.colorTheme === item.key }"
              @click="app.setColorTheme(item.key)"
            >
              <i :style="{ background: item.dot }"></i>
              {{ item.label }}
            </button>
          </div>
        </div>

        <div class="drawer-theme">
          <span>{{ isDark ? '深色模式' : '浅色模式' }}</span>
          <ThemeToggle />
        </div>
      </div>
    </el-drawer>
  </header>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Brush,
  Check,
  Close,
  Lock,
  Monitor,
  Right,
  SwitchButton,
  User,
  UserFilled
} from '@element-plus/icons-vue'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'
import SiteLogo from './SiteLogo.vue'
import ThemeToggle from './ThemeToggle.vue'

const app = useAppStore()
const user = useUserStore()
const router = useRouter()
const route = useRoute()
const drawer = ref(false)
const scrolled = ref(false)
const isDark = computed(() => app.theme === 'dark')
const highlighted = computed(() => user.loggedIn)
const userLabel = computed(() => (highlighted.value ? user.displayName : '登录 / 注册'))
const repoUrl = 'https://github.com/cosolar/minispeed'

const colorThemes = [
  { key: 'teal', label: '清野绿', dot: 'linear-gradient(135deg, #43b0ac, #1a8683)' },
  { key: 'ocean', label: '深海蓝', dot: 'linear-gradient(135deg, #5a94f2, #1f57bd)' },
  { key: 'sunset', label: '暖霞橙', dot: 'linear-gradient(135deg, #fa8547, #c4531f)' },
  { key: 'violet', label: '夜幕紫', dot: 'linear-gradient(135deg, #987cfb, #6643d1)' },
  { key: 'sakura', label: '樱雾粉', dot: 'linear-gradient(135deg, #f97fa6, #cd4575)' }
]

// 未上传头像时，顶部头像沿用用户选择的默认配色
const AVATAR_GRADIENTS = {
  teal: 'linear-gradient(145deg, #7fe3d9, #1a8683)',
  ocean: 'linear-gradient(145deg, #a8c6ff, #1f57bd)',
  sunset: 'linear-gradient(145deg, #ffc09a, #c4531f)',
  violet: 'linear-gradient(145deg, #cdbcff, #6643d1)',
  sakura: 'linear-gradient(145deg, #ffc7d9, #cd4575)'
}

const avatarStyle = computed(() => {
  if (user.avatarUrl) return null
  const gradient = AVATAR_GRADIENTS[user.user?.avatar_color]
  return gradient ? { background: gradient } : null
})

const guestNavs = [
  { key: 'home', label: '首页', path: '/' },
  { key: 'help', label: '使用帮助', path: '/help' },
  { key: 'features', label: '功能特性', path: '/features' },
  { key: 'faq', label: '常见问题', path: '/faq' },
  { key: 'about', label: '关于我们', path: '/about' }
]

const memberNavs = [
  { key: 'home', label: '首页', path: '/' },
  { key: 'account', label: '个人中心', path: '/account' }
]

const navs = computed(() => (user.loggedIn ? memberNavs : guestNavs))

function isNavActive(item) {
  if (item.tab) {
    const current = String(route.query.tab || 'shares')
    return route.path === '/account' && current === item.tab
  }
  return route.path === item.path
}

function handleCommand(command) {
  if (command === 'login') router.push('/login')
  else if (command === 'register') router.push('/register')
  else if (command === 'account') router.push('/account')
  else if (command === 'security') router.push({ path: '/account', query: { tab: 'settings' } })
  else if (command === 'console') openConsole()
  else if (command === 'logout') logout()
}

function openConsole() {
  drawer.value = false
  window.open('/console', '_blank', 'noopener')
}

function logout() {
  user.logout()
  drawer.value = false
  ElMessage.success('已退出登录')
  if (route.meta.user) router.push('/')
}

const onScroll = () => {
  scrolled.value = window.scrollY > 8
}

onMounted(() => {
  user.bootstrap()
  window.addEventListener('scroll', onScroll, { passive: true })
})
onUnmounted(() => window.removeEventListener('scroll', onScroll))
</script>

<style scoped>
.site-header {
  position: sticky;
  top: 0;
  z-index: 40;
  background: var(--glass-bg);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  border-bottom: 1px solid transparent;
  transition:
    border-color 0.2s ease,
    background 0.2s ease,
    box-shadow 0.2s ease;
}

html.dark .site-header {
  background: var(--glass-bg);
}

.site-header.scrolled {
  border-bottom-color: var(--glass-border);
  box-shadow: 0 18px 40px -32px rgba(10, 80, 74, 0.55);
}

.head {
  height: 70px;
  display: flex;
  align-items: center;
  gap: 26px;
}

.nav {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: 18px;
}

.nav-link {
  position: relative;
  padding: 8px 14px;
  font-family:
    'MiniSpeed Nav', 'Source Han Sans SC', 'Noto Sans SC', 'Source Han Sans CN', 'Noto Sans CJK SC',
    'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 14.5px;
  color: var(--ink-700);
  border-radius: 8px;
  transition:
    color 0.2s ease,
    background 0.2s ease;
}

.nav-link:hover {
  color: var(--brand-700);
  background: rgb(var(--brand-rgb) / 0.08);
}

.nav-link.is-current {
  color: var(--brand-700);
  font-weight: 600;
}

.nav-link.is-current::after {
  content: '';
  position: absolute;
  left: 50%;
  bottom: 1px;
  width: 18px;
  height: 3px;
  border-radius: 3px;
  background: var(--grad-brand);
  transform: translateX(-50%);
}

.actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 10px;
}

.icon-btn,
.gh,
.user-btn {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.36);
  color: var(--ink-600);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.22s ease;
  backdrop-filter: blur(14px);
}

html.dark .icon-btn,
html.dark .gh,
html.dark .user-btn {
  background: rgba(255, 255, 255, 0.06);
}

.icon-btn:hover,
.gh:hover,
.user-btn:hover {
  color: var(--brand-700);
  border-color: var(--brand-300);
  transform: translateY(-1px);
  box-shadow: 0 10px 24px -14px rgb(var(--brand-rgb) / 0.55);
}

.gh {
  color: var(--ink-700);
}

.user-btn {
  position: relative;
  padding: 0;
}

.user-btn.active {
  color: var(--brand-700);
  border-color: rgb(var(--brand-rgb) / 0.42);
  background: var(--brand-50);
  box-shadow: 0 0 0 3px rgb(var(--brand-rgb) / 0.08);
}

.avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  overflow: hidden;
  display: inline-grid;
  place-items: center;
  font-size: 12.5px;
  font-weight: 800;
  color: #fff;
  background: var(--grad-brand);
}

.avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.active-dot {
  position: absolute;
  right: 1px;
  top: 1px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #22c55e;
  border: 2px solid var(--card);
}

.mobile-menu {
  display: none;
  margin-left: auto;
  border: 1px solid var(--line);
  background: var(--card);
  border-radius: 10px;
  width: 38px;
  height: 38px;
  color: var(--ink-700);
}

.menu-bars {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 18px;
  height: 16px;
}

.menu-bars i {
  display: block;
  width: 17px;
  height: 1.8px;
  border-radius: 999px;
  background: currentColor;
}

.menu-bars i:nth-child(2) {
  width: 13px;
  align-self: flex-start;
  margin-left: 1px;
}

.drawer-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 4px;
}

.drawer-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.drawer-close {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid var(--glass-border);
  background: var(--glass-bg);
  color: var(--ink-500);
  display: inline-grid;
  place-items: center;
  cursor: pointer;
}

.drawer-user {
  margin: 16px 0 8px;
  padding: 12px;
  border-radius: 16px;
  border: 1px solid var(--glass-border);
  background: var(--glass-bg);
}

.drawer-identity {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 4px 10px;
}

.drawer-identity strong {
  display: block;
  font-size: 13.5px;
  color: var(--ink-800);
}

.drawer-identity small {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  color: var(--ink-400);
  word-break: break-all;
}

.drawer-user-link {
  display: block;
  width: 100%;
  border: 0;
  background: transparent;
  text-align: left;
  padding: 10px 8px;
  border-radius: 9px;
  font-family:
    'MiniSpeed Nav', 'Source Han Sans SC', 'Noto Sans SC', 'Source Han Sans CN', 'Noto Sans CJK SC',
    'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 13.5px;
  color: var(--ink-700);
  cursor: pointer;
}

.drawer-user-link:hover {
  background: var(--brand-50);
  color: var(--brand-700);
}

.drawer-link {
  padding: 12px 14px;
  border-radius: 10px;
  font-family:
    'MiniSpeed Nav', 'Source Han Sans SC', 'Noto Sans SC', 'Source Han Sans CN', 'Noto Sans CJK SC',
    'PingFang SC', 'Microsoft YaHei', sans-serif;
  color: var(--ink-700);
  font-size: 15px;
}

.drawer-link:hover {
  background: var(--brand-50);
  color: var(--brand-700);
}

.drawer-link.is-current {
  background: var(--brand-50);
  color: var(--brand-700);
  font-weight: 600;
}

.drawer-theme {
  margin-top: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  border: 1px solid var(--line);
  background: var(--card);
  border-radius: 12px;
  padding: 9px 13px;
  font-family:
    'MiniSpeed Nav', 'Source Han Sans SC', 'Noto Sans SC', 'Source Han Sans CN', 'Noto Sans CJK SC',
    'PingFang SC', 'Microsoft YaHei', sans-serif;
  color: var(--ink-600);
  font-size: 13px;
}

.drawer-themes {
  margin-top: 8px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--card);
}

.drawer-themes-label {
  font-size: 12px;
  color: var(--ink-500);
}

.theme-chips {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-top: 9px;
}

.theme-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 10px;
  border-radius: 9px;
  border: 1px solid var(--line);
  background: var(--bg-soft);
  color: var(--ink-600);
  font-size: 12.5px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.theme-chip i {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  box-shadow: 0 0 0 2px rgb(255 255 255 / 0.7);
}

.theme-chip.active {
  border-color: var(--brand-400);
  background: var(--brand-50);
  color: var(--brand-700);
  font-weight: 600;
}

:global(.theme-dropdown) {
  padding: 6px;
  border-radius: 14px;
  border: 1px solid var(--glass-border);
  background: var(--glass-strong);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  box-shadow: 0 24px 60px -28px var(--glass-shadow);
}

:global(.theme-dropdown .el-dropdown-menu__item) {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 12px;
  border-radius: 9px;
}

:global(.theme-dropdown .theme-dot) {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  box-shadow: 0 0 0 2px rgb(255 255 255 / 0.85);
}

:global(.theme-dropdown .theme-name) {
  flex: 1;
}

:global(.theme-dropdown .theme-check) {
  color: var(--brand-500);
  margin-left: auto;
}

:global(.user-dropdown) {
  padding: 6px;
  border-radius: 14px;
  border: 1px solid var(--glass-border);
  background: var(--glass-strong);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  box-shadow: 0 24px 60px -28px rgba(8, 62, 58, 0.5);
}

:global(.user-dropdown .el-dropdown-menu) {
  padding: 0;
}

:global(.user-dropdown .el-dropdown-menu__item) {
  border-radius: 8px;
  font-size: 13px;
  padding: 9px 12px;
}

:global(.user-dropdown .dropdown-identity) {
  padding: 10px 12px 8px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 5px;
}

:global(.user-dropdown .dropdown-identity strong) {
  display: block;
  font-size: 13px;
  color: var(--ink-800);
}

:global(.user-dropdown .dropdown-identity span) {
  display: block;
  margin-top: 3px;
  font-size: 11px;
  color: var(--ink-400);
  word-break: break-all;
}

@media (max-width: 980px) {
  .nav,
  .actions {
    display: none;
  }
  .mobile-menu {
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
}
</style>
