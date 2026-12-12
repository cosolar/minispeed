import { defineStore } from 'pinia'
import {
  userChangePassword,
  userLogin,
  userLoginByEmail,
  userMe,
  userRegister,
  userResetPassword
} from '@/api'

const TOKEN_KEY = 'minispeed_user_token'
const ADMIN_KEY = 'minispeed_is_admin'
let bootstrapPromise = null

function persistAdminFlag(isAdmin) {
  localStorage.setItem(ADMIN_KEY, isAdmin ? '1' : '0')
}

export const useUserStore = defineStore('portalUser', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: null,
    loading: false
  }),
  getters: {
    loggedIn: (state) => Boolean(state.token && state.user),
    isAdmin: (state) => Boolean(state.user?.is_admin),
    displayName: (state) =>
      state.user?.nickname || state.user?.username || state.user?.email || '未登录',
    avatarUrl: (state) => state.user?.avatar_url || '',
    initial: (state) =>
      (state.user?.nickname || state.user?.username || state.user?.email || 'U')
        .slice(0, 1)
        .toUpperCase()
  },
  actions: {
    persist(data) {
      this.token = data.access_token
      this.user = data.user
      localStorage.setItem(TOKEN_KEY, data.access_token)
      persistAdminFlag(Boolean(data.user?.is_admin))
    },
    async login(payload) {
      const data = await userLogin(payload)
      this.persist(data)
      return data
    },
    async loginByEmail(payload) {
      const data = await userLoginByEmail(payload)
      this.persist(data)
      return data
    },
    async resetPassword(payload) {
      return userResetPassword(payload)
    },
    async register(payload) {
      const data = await userRegister(payload)
      this.persist(data)
      return data
    },
    async bootstrap() {
      if (!this.token) return null
      if (this.user) return this.user
      if (bootstrapPromise) return bootstrapPromise
      this.loading = true
      bootstrapPromise = (async () => {
        try {
          this.user = await userMe()
          persistAdminFlag(Boolean(this.user?.is_admin))
          return this.user
        } catch {
          this.logout()
          return null
        } finally {
          this.loading = false
        }
      })()
      try {
        return await bootstrapPromise
      } finally {
        bootstrapPromise = null
      }
    },
    async changePassword(payload) {
      return userChangePassword(payload)
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(ADMIN_KEY)
    }
  }
})
