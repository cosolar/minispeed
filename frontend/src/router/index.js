import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    component: () => import('@/layouts/SiteLayout.vue'),
    children: [
      { path: '', name: 'home', component: () => import('@/views/Home.vue'), meta: {} },
      {
        path: 'login',
        name: 'login',
        component: () => import('@/views/Login.vue'),
        meta: { title: '登录' }
      },
      {
        path: 'register',
        name: 'register',
        component: () => import('@/views/Register.vue'),
        meta: { title: '注册' }
      },
      {
        path: 'forgot-password',
        name: 'forgot',
        component: () => import('@/views/ForgotPassword.vue'),
        meta: { title: '找回密码' }
      },
      {
        path: 'account',
        name: 'account',
        component: () => import('@/views/Account.vue'),
        meta: { title: '个人中心', user: true }
      },
      {
        path: 'help',
        name: 'help',
        component: () => import('@/views/Help.vue'),
        meta: { title: '使用帮助' }
      },
      {
        path: 'features',
        name: 'features',
        component: () => import('@/views/Features.vue'),
        meta: { title: '功能特性' }
      },
      {
        path: 'faq',
        name: 'faq',
        component: () => import('@/views/Faq.vue'),
        meta: { title: '常见问题' }
      },
      {
        path: 'about',
        name: 'about',
        component: () => import('@/views/About.vue'),
        meta: { title: '关于我们' }
      },
      {
        path: 'p/:code',
        name: 'pickup',
        component: () => import('@/views/Home.vue'),
        meta: { title: '提取文件' }
      }
    ]
  },
  {
    path: '/console/login',
    redirect: { path: '/login', query: { redirect: '/console/dashboard' } }
  },
  {
    path: '/console',
    component: () => import('@/admin/AdminLayout.vue'),
    meta: { admin: true },
    children: [
      { path: '', redirect: '/console/dashboard' },
      {
        path: 'dashboard',
        name: 'admin-dashboard',
        component: () => import('@/admin/Dashboard.vue'),
        meta: { title: '仪表盘' }
      },
      {
        path: 'shares',
        name: 'admin-shares',
        component: () => import('@/admin/Shares.vue'),
        meta: { title: '传输记录' }
      },
      {
        path: 'texts',
        name: 'admin-texts',
        component: () => import('@/admin/Shares.vue'),
        meta: { title: '文本管理', kind: 'text' }
      },
      {
        path: 'users',
        name: 'admin-users',
        component: () => import('@/admin/Users.vue'),
        meta: { title: '用户管理' }
      },
      {
        path: 'files',
        name: 'admin-files',
        component: () => import('@/admin/Files.vue'),
        meta: { title: '文件管理' }
      },
      {
        path: 'storage',
        name: 'admin-storage',
        component: () => import('@/admin/Storage.vue'),
        meta: { title: '存储空间' }
      },
      {
        path: 'stats',
        name: 'admin-stats',
        component: () => import('@/admin/Stats.vue'),
        meta: { title: '访问统计' }
      },
      {
        path: 'audit',
        name: 'admin-audit',
        component: () => import('@/admin/Audit.vue'),
        meta: { title: '安全审计' }
      },
      {
        path: 'settings',
        name: 'admin-settings',
        component: () => import('@/admin/Settings.vue'),
        meta: { title: '系统设置' }
      },
      {
        path: 'about',
        name: 'admin-about',
        component: () => import('@/admin/About.vue'),
        meta: { title: '关于项目' }
      }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, saved) {
    if (saved) return saved
    if (to.hash) return { el: to.hash, behavior: 'smooth', top: 90 }
    return { top: 0 }
  }
})

router.beforeEach((to) => {
  const userToken = localStorage.getItem('minispeed_user_token')
  const isAdmin = localStorage.getItem('minispeed_is_admin') === '1'
  if (to.matched.some((r) => r.meta.admin) && (!userToken || !isAdmin)) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.matched.some((r) => r.meta.user) && !userToken) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (['login', 'register'].includes(to.name) && userToken) {
    return { name: 'account' }
  }
  return true
})

export default router
