<template>
  <div class="admin-page">
    <div class="page-head">
      <div>
        <h2>系统设置</h2>
        <p>站点名称、上传限制、分享策略、安全防护与存储清理，修改后立即生效。</p>
      </div>
      <div class="head-actions">
        <el-button :icon="RefreshLeft" @click="reset">重置</el-button>
        <el-button type="primary" :icon="Check" :loading="saving" @click="save">保存设置</el-button>
      </div>
    </div>

    <el-form v-loading="loading" label-position="top" class="settings">
      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>站点信息</div>
          <span class="hint">展示在前台首页与页脚</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="站点名称">
            <el-input v-model="form.site_name" maxlength="64" />
          </el-form-item>
          <el-form-item label="站点副标题">
            <el-input v-model="form.site_subtitle" maxlength="128" />
          </el-form-item>
          <el-form-item label="站点描述" class="span-2">
            <el-input
              v-model="form.site_description"
              type="textarea"
              :rows="2"
              maxlength="500"
              show-word-limit
            />
          </el-form-item>
          <el-form-item label="公告（留空则不显示）" class="span-2">
            <el-input
              v-model="form.announcement"
              maxlength="500"
              show-word-limit
              placeholder="例如：本服务仅用于内部文件流转，请勿上传敏感数据。"
            />
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>门户外观与分享选项</div>
          <span class="hint">前台内容宽度、有效期快捷选项</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="内容宽度模式">
            <el-radio-group v-model="form.portal_width_mode">
              <el-radio-button value="fixed">固定宽度</el-radio-button>
              <el-radio-button value="full">全宽 100%</el-radio-button>
            </el-radio-group>
            <span class="field-tip">固定宽度适合大屏阅读；全宽让内容铺满浏览器。</span>
          </el-form-item>
          <el-form-item label="固定宽度（px）">
            <div class="slider-row" :class="{ disabled: form.portal_width_mode === 'full' }">
              <el-slider
                v-model="form.portal_width_px"
                :min="960"
                :max="1920"
                :step="20"
                :disabled="form.portal_width_mode === 'full'"
                :show-tooltip="false"
              />
              <el-input-number
                v-model="form.portal_width_px"
                :min="960"
                :max="1920"
                :step="20"
                :disabled="form.portal_width_mode === 'full'"
                controls-position="right"
              />
            </div>
          </el-form-item>
          <el-form-item label="毛玻璃模糊程度" class="span-2">
            <div class="slider-row">
              <el-slider
                v-model="form.glass_blur"
                :min="0"
                :max="60"
                :step="1"
                :show-tooltip="false"
              />
              <el-input-number
                v-model="form.glass_blur"
                :min="0"
                :max="60"
                controls-position="right"
              />
              <span class="unit">px</span>
            </div>
          </el-form-item>
          <el-form-item label="玻璃背景不透明度" class="span-2">
            <div class="slider-row">
              <el-slider
                v-model="form.glass_opacity"
                :min="10"
                :max="100"
                :step="1"
                :show-tooltip="false"
              />
              <el-input-number
                v-model="form.glass_opacity"
                :min="10"
                :max="100"
                controls-position="right"
              />
              <span class="unit">%</span>
            </div>
          </el-form-item>
          <el-form-item label="背景饱和度" class="span-2">
            <div class="slider-row">
              <el-slider
                v-model="form.glass_saturation"
                :min="80"
                :max="240"
                :step="5"
                :show-tooltip="false"
              />
              <el-input-number
                v-model="form.glass_saturation"
                :min="80"
                :max="240"
                :step="5"
                controls-position="right"
              />
              <span class="unit">%</span>
            </div>
            <span class="field-tip">数值越高，玻璃后的色彩越鲜艳；模糊为 0 时接近纯色半透明。</span>
          </el-form-item>
          <div class="glass-preview span-2">
            <div class="preview-glass" :style="previewStyle">
              <div>
                <strong>实时预览</strong>
                <p>保存后应用到前台与后台的所有玻璃面板</p>
              </div>
              <span class="preview-chip">极简快传</span>
            </div>
          </div>
          <div class="theme-picker span-2">
            <div class="theme-picker-head">
              <strong>门户配色主题</strong>
              <span>默认主题用于未手动切换的用户；用户也可在门户右上角自行切换。</span>
            </div>
            <div class="theme-grid">
              <button
                v-for="item in themeOptions"
                :key="item.key"
                type="button"
                class="theme-card"
                :class="{ active: form.portal_theme === item.key }"
                @click="form.portal_theme = item.key"
              >
                <span class="theme-swatch" :style="{ background: item.dot }"></span>
                <span class="theme-copy">
                  <strong>{{ item.label }}</strong>
                  <small>{{ item.desc }}</small>
                </span>
                <el-icon v-if="form.portal_theme === item.key" class="theme-selected"
                  ><Check
                /></el-icon>
              </button>
            </div>
          </div>
          <div class="theme-bg-grid span-2">
            <el-form-item
              v-for="item in themeOptions"
              :key="item.key"
              :label="`${item.label}背景图`"
            >
              <el-input v-model="form['hero_bg_' + item.key]" placeholder="/themes/example.webp" />
              <div class="theme-bg-preview" :style="bgPreview(item.key)"></div>
            </el-form-item>
          </div>
          <el-form-item label="上传保存时间选项（小时，逗号分隔）" class="span-2">
            <el-input v-model="form.expire_presets" placeholder="1,24,72,168,720,0" />
            <span class="field-tip"
              >0 代表永久有效；超过最大有效期或站点未开放永久分享的选项，前台会自动隐藏。</span
            >
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>用户注册与邮件服务</div>
          <span class="hint">邮箱验证码注册 · SMTP 发信</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="开放前台注册">
            <div class="switch-row">
              <el-switch v-model="form.allow_registration" />
              <span>注册必须验证邮箱，登录后可查看个人传输历史</span>
            </div>
          </el-form-item>
          <el-form-item label="验证码有效期（分钟）">
            <el-input-number
              v-model="form.email_code_ttl_minutes"
              :min="1"
              :max="60"
              controls-position="right"
            />
          </el-form-item>

          <el-form-item label="启用 SMTP 邮件">
            <div class="switch-row">
              <el-switch v-model="form.smtp_enabled" />
              <span>关闭后无法发送验证码，注册入口会提示未配置</span>
            </div>
          </el-form-item>
          <el-form-item label="连接加密方式">
            <el-select v-model="form.smtp_security" style="width: 100%">
              <el-option label="SSL（常用 465）" value="ssl" />
              <el-option label="STARTTLS（常用 587）" value="starttls" />
              <el-option label="不加密（不推荐）" value="none" />
            </el-select>
          </el-form-item>
          <el-form-item label="SMTP 主机">
            <el-input v-model="form.smtp_host" placeholder="smtp.example.com" />
          </el-form-item>
          <el-form-item label="端口">
            <el-input-number
              v-model="form.smtp_port"
              :min="1"
              :max="65535"
              controls-position="right"
            />
          </el-form-item>
          <el-form-item label="登录账号">
            <el-input
              v-model="form.smtp_username"
              placeholder="通常为完整邮箱地址"
              autocomplete="off"
            />
          </el-form-item>
          <el-form-item label="登录密码 / 授权码">
            <el-input
              v-model="form.smtp_password"
              type="password"
              show-password
              autocomplete="new-password"
              :placeholder="
                form.smtp_password_set ? '已保存，留空保持不变' : '请输入 SMTP 密码或授权码'
              "
            />
            <span class="field-tip">密码使用 AES 加密后保存，后台不会回显明文。</span>
          </el-form-item>
          <el-form-item label="发件人名称">
            <el-input v-model="form.smtp_from_name" placeholder="极简快传" />
          </el-form-item>
          <el-form-item label="发件邮箱">
            <el-input v-model="form.smtp_from_email" placeholder="noreply@example.com" />
          </el-form-item>

          <el-form-item label="发送测试邮件" class="span-2">
            <div class="smtp-test">
              <el-input v-model="testTo" placeholder="接收测试邮件的邮箱" />
              <el-button type="primary" plain :loading="testing" @click="testSmtp"
                >发送测试</el-button
              >
            </div>
            <span class="field-tip">测试使用已保存的配置，请先保存设置再发送。</span>
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>上传与访问</div>
          <span class="hint">限制资源占用与滥用</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="允许访客上传">
            <div class="switch-row">
              <el-switch v-model="form.allow_guest_upload" />
              <span>关闭后仅管理员可在后台操作</span>
            </div>
          </el-form-item>
          <el-form-item label="单文件上限（MB）">
            <el-input-number
              v-model="form.max_file_size_mb"
              :min="1"
              :max="1048576"
              :step="1024"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="文件夹内文件数量上限（0 为不限制）">
            <el-input-number
              v-model="form.folder_max_files"
              :min="0"
              :max="2000"
              controls-position="right"
              style="width: 100%"
            />
            <span class="field-tip">上传整个文件夹时，其中的文件总数不能超过该值。</span>
          </el-form-item>
          <el-form-item label="单 IP 每小时上传次数（0 为不限制）">
            <el-input-number
              v-model="form.upload_rate_limit"
              :min="0"
              :max="10000"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="上传口令">
            <div class="pwd-row">
              <el-switch v-model="uploadPasswordEnabled" active-text="启用" inactive-text="关闭" />
              <el-input
                v-if="uploadPasswordEnabled"
                v-model="newPassword"
                type="password"
                show-password
                :placeholder="wasPasswordEnabled ? '留空则保持原口令' : '设置一个访问口令'"
              />
            </div>
            <span class="field-tip"
              >启用后，前台上传需要输入口令；已设置的值为 scrypt 哈希存储。</span
            >
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>分享策略</div>
          <span class="hint">有效期与取件次数</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="默认有效期（小时，0 为永久）">
            <el-input-number
              v-model="form.default_expire_hours"
              :min="0"
              :max="8760"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="最大有效期（小时）">
            <el-input-number
              v-model="form.max_expire_hours"
              :min="1"
              :max="8760"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="允许永久分享">
            <div class="switch-row">
              <el-switch v-model="form.allow_permanent" />
              <span>关闭后所有分享必须设置到期时间</span>
            </div>
          </el-form-item>
          <el-form-item label="默认取件次数（0 为不限）">
            <el-input-number
              v-model="form.default_max_downloads"
              :min="0"
              :max="1000"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="取件次数上限">
            <el-input-number
              v-model="form.max_downloads_limit"
              :min="0"
              :max="1000"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="开启文本分享">
            <div class="switch-row">
              <el-switch v-model="form.allow_text" />
              <span>允许直接分享一段文本</span>
            </div>
          </el-form-item>
          <el-form-item label="文本最大字符数">
            <el-input-number
              v-model="form.text_max_chars"
              :min="100"
              :max="2000000"
              :step="1000"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>安全防护</div>
          <span class="hint">针对提取码爆破</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="允许的连续提取失败次数（0 为不锁定）">
            <el-input-number
              v-model="form.pickup_max_attempts"
              :min="0"
              :max="1000"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="锁定时长（分钟）">
            <el-input-number
              v-model="form.pickup_lock_minutes"
              :min="1"
              :max="1440"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>提取码与文件安全</div>
          <span class="hint">提取码规则、回收站与上传类型管控</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="提取码类型">
            <el-select v-model="form.pickup_code_type" style="width: 100%">
              <el-option label="字母数字混合（推荐）" value="alnum" />
              <el-option label="纯数字" value="numeric" />
            </el-select>
            <span class="field-tip">纯数字更容易在电话中口述，混合字符更难被穷举。</span>
          </el-form-item>
          <el-form-item label="回收站保留（天）">
            <el-input-number
              v-model="form.recycle_retention_days"
              :min="1"
              :max="365"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="禁止上传的扩展名" class="span-2">
            <el-input
              v-model="form.blocked_extensions"
              placeholder="exe,bat,cmd,com,scr,msi,ps1,vbs,jar,dll,apk,sh"
            />
            <span class="field-tip"
              >逗号分隔。除后缀检查外，服务端还会按文件魔数拦截改名的可执行文件。</span
            >
          </el-form-item>
          <el-form-item label="仅允许的扩展名（留空表示不限制）" class="span-2">
            <el-input v-model="form.allowed_extensions" placeholder="jpg,png,pdf,docx,zip" />
            <span class="field-tip"
              >填写后进入白名单模式，列表之外的类型一律拒绝，适合内部受控场景。</span
            >
          </el-form-item>
        </div>
      </section>

      <section class="panel-card block">
        <div class="block-head">
          <div class="card-title"><span class="bar"></span>存储与清理</div>
          <span class="hint">容量配额与自动销毁</span>
        </div>
        <div class="block-body grid-2">
          <el-form-item label="站点存储配额（GB，0 为不限制）">
            <el-input-number
              v-model="form.storage_quota_gb"
              :min="0"
              :max="1048576"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="登录用户默认配额（MB，0 为不限制）">
            <el-input-number
              v-model="form.default_user_quota_mb"
              :min="0"
              :max="1048576"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="自动清理">
            <div class="switch-row">
              <el-switch v-model="form.cleanup_enabled" />
              <span>到期内容、孤儿密文与超时上传分片</span>
            </div>
          </el-form-item>
          <el-form-item label="清理间隔（分钟）">
            <el-input-number
              v-model="form.cleanup_interval_minutes"
              :min="1"
              :max="1440"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="传输记录保留（天）">
            <el-input-number
              v-model="form.record_retention_days"
              :min="1"
              :max="3650"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="审计日志保留（天）">
            <el-input-number
              v-model="form.audit_retention_days"
              :min="1"
              :max="3650"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
        </div>
      </section>

      <div class="save-bar">
        <span>修改会立即写入数据库并刷新缓存。</span>
        <div>
          <el-button @click="reset">放弃修改</el-button>
          <el-button type="primary" :loading="saving" @click="save">保存设置</el-button>
        </div>
      </div>
    </el-form>

    <transition name="save-slide">
      <div v-if="dirty" class="floating-save">
        <span class="save-state"><i></i>有未保存的修改</span>
        <div class="save-actions">
          <el-button size="small" text @click="reset">放弃</el-button>
          <el-button size="small" type="primary" :icon="Check" :loading="saving" @click="save">
            保存设置
          </el-button>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Check, RefreshLeft } from '@element-plus/icons-vue'
import { adminGetSettings, adminTestSmtp, adminUpdateSettings } from '@/api'
import { useAppStore } from '@/stores/app'

const app = useAppStore()
const loading = ref(false)
const saving = ref(false)
const uploadPasswordEnabled = ref(false)
const wasPasswordEnabled = ref(false)
const newPassword = ref('')
const testing = ref(false)
const testTo = ref('')
const baseline = ref('')

const dirty = computed(() => {
  if (!baseline.value) return false
  if (baseline.value !== JSON.stringify(form)) return true
  return Boolean(newPassword.value) || wasPasswordEnabled.value !== uploadPasswordEnabled.value
})

const previewStyle = computed(() => {
  const opacity = Math.min(1, Math.max(0.1, Number(form.glass_opacity || 56) / 100))
  return {
    background: `linear-gradient(135deg, rgb(255 255 255 / ${opacity}), rgb(255 255 255 / ${opacity * 0.4}))`,
    backdropFilter: `blur(${form.glass_blur}px) saturate(${form.glass_saturation}%)`,
    WebkitBackdropFilter: `blur(${form.glass_blur}px) saturate(${form.glass_saturation}%)`
  }
})

const themeOptions = [
  {
    key: 'teal',
    label: '清野绿',
    desc: '清爽自然 · 默认',
    dot: 'linear-gradient(135deg, #43b0ac, #1a8683)'
  },
  {
    key: 'ocean',
    label: '深海蓝',
    desc: '冷静专业 · 科技感',
    dot: 'linear-gradient(135deg, #5a94f2, #1f57bd)'
  },
  {
    key: 'sunset',
    label: '暖霞橙',
    desc: '温暖亲和 · 有活力',
    dot: 'linear-gradient(135deg, #fa8547, #c4531f)'
  },
  {
    key: 'violet',
    label: '夜幕紫',
    desc: '高级创意 · 氛围感',
    dot: 'linear-gradient(135deg, #987cfb, #6643d1)'
  },
  {
    key: 'sakura',
    label: '樱雾粉',
    desc: '柔美浪漫 · 轻盈感',
    dot: 'linear-gradient(135deg, #f97fa6, #cd4575)'
  }
]

function bgPreview(key) {
  const url = form['hero_bg_' + key] || ''
  return { backgroundImage: url ? `url("${url}")` : 'none' }
}

const defaults = {
  site_name: '',
  site_subtitle: '',
  site_description: '',
  announcement: '',
  max_file_size_mb: 10240,
  folder_max_files: 100,
  default_expire_hours: 24,
  max_expire_hours: 720,
  allow_permanent: true,
  default_max_downloads: 0,
  max_downloads_limit: 100,
  allow_text: true,
  text_max_chars: 20000,
  allow_guest_upload: true,
  upload_rate_limit: 30,
  pickup_max_attempts: 8,
  pickup_lock_minutes: 15,
  storage_quota_gb: 100,
  cleanup_enabled: true,
  cleanup_interval_minutes: 30,
  record_retention_days: 30,
  audit_retention_days: 90,
  allow_registration: false,
  email_code_ttl_minutes: 10,
  smtp_enabled: false,
  smtp_host: '',
  smtp_port: 465,
  smtp_username: '',
  smtp_password: '',
  smtp_password_set: false,
  smtp_from_name: '',
  smtp_from_email: '',
  smtp_security: 'ssl',
  expire_presets: '1,24,72,168,720,0',
  portal_width_mode: 'fixed',
  portal_width_px: 1200,
  glass_blur: 26,
  glass_opacity: 56,
  glass_saturation: 175,
  portal_theme: 'teal',
  hero_bg_teal: '/hero-bg.webp',
  hero_bg_ocean: '/themes/ocean.webp',
  hero_bg_sunset: '/themes/sunset.webp',
  hero_bg_violet: '/themes/violet.webp',
  hero_bg_sakura: '/themes/sakura.webp',
  pickup_code_type: 'alnum',
  blocked_extensions: 'exe,bat,cmd,com,scr,msi,ps1,vbs,jar,dll,apk,sh',
  allowed_extensions: '',
  default_user_quota_mb: 0,
  recycle_retention_days: 7
}

const form = reactive({ ...defaults })

async function load() {
  loading.value = true
  try {
    const data = await adminGetSettings()
    Object.keys(defaults).forEach((key) => {
      if (data[key] !== undefined) form[key] = data[key]
    })
    wasPasswordEnabled.value = Boolean(data.upload_need_password)
    uploadPasswordEnabled.value = wasPasswordEnabled.value
    newPassword.value = ''
    baseline.value = JSON.stringify(form)
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function save() {
  if (form.default_expire_hours > form.max_expire_hours) {
    ElMessage.warning('默认有效期不能大于最大有效期')
    return
  }
  if (form.default_max_downloads > (form.max_downloads_limit || 10 ** 9)) {
    ElMessage.warning('默认取件次数不能超过上限')
    return
  }
  if (uploadPasswordEnabled.value && !wasPasswordEnabled.value && !newPassword.value) {
    ElMessage.warning('请设置上传口令，或关闭口令开关')
    return
  }
  const payload = { ...form }
  if (!uploadPasswordEnabled.value) {
    payload.upload_password = ''
  } else if (newPassword.value) {
    payload.upload_password = newPassword.value
  }

  saving.value = true
  try {
    const updated = await adminUpdateSettings(payload)
    wasPasswordEnabled.value = Boolean(updated.upload_need_password)
    form.smtp_password_set = Boolean(updated.smtp_password_set)
    form.smtp_password = ''
    newPassword.value = ''
    baseline.value = JSON.stringify(form)
    ElMessage.success('设置已保存')
    await app.refreshSite()
    // 通知其他已打开的门户标签页同步新的外观配置
    localStorage.setItem('minispeed_settings_version', String(Date.now()))
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    saving.value = false
  }
}

async function testSmtp() {
  if (!testTo.value.trim()) {
    ElMessage.warning('请填写接收测试邮件的邮箱')
    return
  }
  testing.value = true
  try {
    await adminTestSmtp({ to: testTo.value.trim() })
    ElMessage.success('测试邮件已发送，请查收')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    testing.value = false
  }
}

async function reset() {
  await load()
  ElMessage.info('已恢复为已保存的配置')
}

onMounted(load)
</script>

<style scoped>
.settings {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-bottom: 68px;
}

.floating-save {
  position: fixed;
  right: 30px;
  bottom: 24px;
  z-index: 40;
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 10px 12px 10px 18px;
  border-radius: 14px;
  border: 1px solid var(--glass-border);
  background: var(--glass-strong);
  box-shadow:
    0 0 0 1px var(--glass-ring),
    0 22px 50px -24px rgba(8, 70, 65, 0.55);
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
}

.save-state {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-weight: 500;
  color: var(--ink-700);
  white-space: nowrap;
}

.save-state i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #e6a23c;
  box-shadow: 0 0 0 4px rgba(230, 162, 60, 0.14);
}

.save-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.save-slide-enter-active,
.save-slide-leave-active {
  transition:
    opacity 0.2s ease,
    transform 0.2s ease;
}

.save-slide-enter-from,
.save-slide-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

@media (max-width: 720px) {
  .floating-save {
    left: 12px;
    right: 12px;
    bottom: 12px;
    justify-content: space-between;
    gap: 10px;
  }
  .settings {
    padding-bottom: 76px;
  }
}

.block-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 15px 18px;
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, rgb(var(--brand-rgb) / 0.035), transparent);
}

.hint {
  font-size: 11px;
  color: var(--ink-400);
}

.block-body {
  padding: 18px 18px 4px;
}

.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 22px;
}

.grid-2 :deep(.el-form-item__label) {
  padding-bottom: 6px;
  font-size: 12px;
  color: var(--ink-600);
}

.grid-2 :deep(.el-input-number) {
  width: 100%;
  max-width: 240px;
}

.grid-2 :deep(.el-input-number .el-input__inner) {
  text-align: left;
  font-variant-numeric: tabular-nums;
}

.span-2 {
  grid-column: span 2;
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 32px;
}

.switch-row span {
  font-size: 11.5px;
  color: var(--ink-400);
}

.pwd-row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.slider-row {
  display: flex;
  align-items: center;
  gap: 16px;
  width: 100%;
  max-width: 520px;
}

.slider-row .el-slider {
  flex: 1;
}

.slider-row .el-input-number {
  width: 120px;
  flex: 0 0 120px;
}

.slider-row .unit {
  flex: 0 0 auto;
  font-size: 12px;
  color: var(--ink-400);
}

.glass-preview {
  position: relative;
  margin: 2px 0 16px;
  padding: 18px;
  border-radius: 16px;
  overflow: hidden;
  background:
    radial-gradient(220px 120px at 18% 20%, #8fe0d8, transparent 70%),
    radial-gradient(240px 140px at 82% 80%, #2a9d97, transparent 72%),
    linear-gradient(120deg, #d9f3f0, #9fdcd6);
}

.preview-glass {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 20px;
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  box-shadow: 0 18px 40px -26px rgba(8, 70, 65, 0.6);
}

.preview-glass strong {
  display: block;
  font-size: 13.5px;
  color: var(--ink-900);
}

.preview-glass p {
  margin-top: 4px;
  font-size: 11.5px;
  color: var(--ink-500);
}

.preview-chip {
  flex: 0 0 auto;
  padding: 6px 14px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  background: var(--grad-brand);
}

.slider-row :deep(.el-input__inner) {
  color: var(--ink-900);
  font-weight: 600;
}

.slider-row.disabled {
  opacity: 0.55;
}

.smtp-test {
  display: flex;
  gap: 10px;
  width: 100%;
  max-width: 540px;
}

.smtp-test .el-input {
  flex: 1;
}

.pwd-row .el-input {
  flex: 1;
}

.field-tip {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  color: var(--ink-400);
}

.save-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 12px 16px;
  border-radius: 14px;
  background: var(--card);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-soft);
  margin-top: 2px;
}

.save-bar span {
  font-size: 12px;
  color: var(--ink-500);
}

.theme-picker {
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--bg-soft);
}

.theme-picker-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}

.theme-picker-head strong {
  font-size: 13px;
  color: var(--ink-800);
}

.theme-picker-head span {
  font-size: 11.5px;
  color: var(--ink-400);
}

.theme-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-top: 12px;
}

.theme-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--card);
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.theme-card:hover {
  border-color: var(--brand-300);
  transform: translateY(-1px);
}

.theme-card.active {
  border-color: var(--brand-400);
  box-shadow: 0 0 0 3px var(--glass-ring);
}

.theme-swatch {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  flex: none;
  box-shadow: inset 0 0 0 1px rgb(255 255 255 / 0.4);
}

.theme-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  text-align: left;
}

.theme-copy strong {
  font-size: 13px;
  color: var(--ink-900);
}

.theme-copy small {
  font-size: 11px;
  color: var(--ink-400);
}

.theme-selected {
  margin-left: auto;
  color: var(--brand-500);
}

.theme-bg-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 18px;
}

.theme-bg-preview {
  margin-top: 8px;
  width: 100%;
  flex: 0 0 100%;
  height: 64px;
  border-radius: 10px;
  border: 1px solid var(--line);
  background-size: cover;
  background-position: center;
}

@media (max-width: 860px) {
  .grid-2 {
    grid-template-columns: 1fr;
  }
  .span-2 {
    grid-column: span 1;
  }
  .theme-grid {
    grid-template-columns: 1fr 1fr;
  }
  .theme-bg-grid {
    grid-template-columns: 1fr;
  }
  .save-bar {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
