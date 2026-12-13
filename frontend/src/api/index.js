import axios from 'axios'

const http = axios.create({
  baseURL: '/api/v1',
  timeout: 120000
})

function validationMessage(detail) {
  const fields = detail.flatMap((item) => item.loc || [])
  if (fields.includes('email')) return '请输入正确的邮箱地址'
  if (detail.some((item) => item.type === 'missing')) return '请完整填写必填项'
  return '填写内容格式不正确，请检查后重试'
}

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('minispeed_user_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    if (status === 401) {
      localStorage.removeItem('minispeed_user_token')
      localStorage.removeItem('minispeed_is_admin')
      if (window.location.pathname.startsWith('/console')) {
        const redirect = encodeURIComponent(window.location.pathname + window.location.search)
        window.location.href = `/login?redirect=${redirect}`
      }
    }
    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? validationMessage(detail)
          : detail && typeof detail.message === 'string'
            ? detail.message
            : error.message || '请求失败，请稍后重试'
    const wrapped = new Error(message)
    wrapped.status = status
    wrapped.detail = detail
    wrapped.raw = error
    return Promise.reject(wrapped)
  }
)

export default http

/* ---------------- 前台 ---------------- */
export const getSite = () => http.get('/site')
export const pickup = (payload) => http.post('/pickup', payload)
export const uploadInit = (payload) => http.post('/upload/init', payload)
export const uploadChunk = (uploadId, index, blob, onProgress) =>
  http.put(`/upload/${uploadId}/chunk/${index}`, blob, {
    headers: { 'Content-Type': 'application/octet-stream' },
    timeout: 0,
    onUploadProgress: (event) => {
      if (onProgress) onProgress(event)
    }
  })
export const uploadStatus = (uploadId) => http.get(`/upload/${uploadId}`)
export const uploadComplete = (uploadId, payload = {}) =>
  http.post(`/upload/${uploadId}/complete`, payload)
export const uploadText = (payload) => http.post('/upload/text', payload)
export const deleteShare = (code, token) =>
  http.delete(`/share/${code}`, { headers: { 'X-Manage-Token': token } })
export const downloadUrl = (ticket, inline = false) =>
  `/api/v1/download/${encodeURIComponent(ticket)}${inline ? '?inline=1' : ''}`

/* ---------------- 前台用户 ---------------- */
export const sendEmailCode = (payload) => http.post('/auth/email/code', payload)
export const userRegister = (payload) => http.post('/auth/register', payload)
export const userLogin = (payload) => http.post('/auth/login', payload)
export const userLoginEmailCode = (payload) => http.post('/auth/login/email/code', payload)
export const userLoginByEmail = (payload) => http.post('/auth/login/email', payload)
export const userResetPassword = (payload) => http.post('/auth/password/reset', payload)
export const userForgotPassword = (payload) => http.post('/auth/password/forgot', payload)
export const userMe = () => http.get('/auth/me')
export const userChangePassword = (payload) => http.post('/auth/password', payload)
export const userShares = (params) => http.get('/user/shares', { params })
export const userStats = () => http.get('/user/stats')
export const userProfile = () => http.get('/user/profile')
export const userUpdateProfile = (payload) => http.patch('/user/profile', payload)
export const userUploadAvatar = (file) => {
  const form = new FormData()
  form.append('file', file, file.name || 'avatar.webp')
  return http.post('/user/avatar', form)
}
export const userDeleteAvatar = () => http.delete('/user/avatar')
export const userPickups = (params) => http.get('/user/pickups', { params })
export const userDeletePickup = (id) => http.delete(`/user/pickups/${id}`)
export const userLogins = (limit = 6) => http.get('/user/logins', { params: { limit } })
export const userSendEmailCode = (payload) => http.post('/user/email/code', payload)
export const userChangeEmail = (payload) => http.patch('/user/email', payload)
export const userSharePickups = (id) => http.get(`/user/shares/${id}/pickups`)
export const userUpdateShare = (id, payload) => http.patch(`/user/shares/${id}`, payload)
export const userResetShareCode = (id) => http.post(`/user/shares/${id}/code`)
export const userDestroyShare = (id) => http.post(`/user/shares/${id}/destroy`)
export const userDeleteShare = (id) => http.delete(`/user/shares/${id}`)
export const userRestoreShare = (id) => http.post(`/user/shares/${id}/restore`)
export const userPurgeShare = (id) => http.delete(`/user/shares/${id}/purge`)
export const userBatchShares = (ids, action) => http.post('/user/shares/batch', { ids, action })

/* ---------------- 后台（与前台共用登录令牌，仅管理员可用） ---------------- */
export const adminMe = () => http.get('/admin/auth/me')
export const adminDashboard = () => http.get('/admin/dashboard')

export const adminShares = (params) => http.get('/admin/shares', { params })
export const adminShareDetail = (id) => http.get(`/admin/shares/${id}`)
export const adminDeleteShare = (id) => http.delete(`/admin/shares/${id}`)
export const adminExtendShare = (id, hours) => http.post(`/admin/shares/${id}/extend`, { hours })
export const adminResetDownloads = (id) => http.post(`/admin/shares/${id}/reset-downloads`)
export const adminBatchShares = (ids, action) => http.post('/admin/shares/batch', { ids, action })

export const adminFiles = (params) => http.get('/admin/files', { params })
export const adminDeleteFile = (id, force = false) =>
  http.delete(`/admin/files/${id}`, { data: { force } })

export const adminGetSettings = () => http.get('/admin/settings')
export const adminUpdateSettings = (payload) => http.put('/admin/settings', payload)
export const adminTestSmtp = (payload) => http.post('/admin/settings/smtp/test', payload)

export const adminUsers = (params) => http.get('/admin/users', { params })
export const adminSetUserStatus = (id, status) => http.post(`/admin/users/${id}/status`, { status })
export const adminSetUserQuota = (id, quotaMb) =>
  http.post(`/admin/users/${id}/quota`, { quota_mb: quotaMb })
export const adminResetUserPassword = (id, newPassword) =>
  http.post(`/admin/users/${id}/password`, { new_password: newPassword })
export const adminDeleteUser = (id) => http.delete(`/admin/users/${id}`)

export const adminStatsOverview = (days) => http.get('/admin/stats/overview', { params: { days } })
export const adminStatsTypes = () => http.get('/admin/stats/types')
export const adminStatsTop = (limit = 8) => http.get('/admin/stats/top', { params: { limit } })

export const adminAudit = (params) => http.get('/admin/audit', { params })
export const adminStorage = () => http.get('/admin/storage')
export const adminCleanupRun = () => http.post('/admin/cleanup/run')
export const adminCleanupLogs = (limit = 10) =>
  http.get('/admin/cleanup/logs', { params: { limit } })
export const adminSystem = () => http.get('/admin/system')
