<template>
  <div class="home">
    <!-- 主视觉 -->
    <section class="hero">
      <div class="hero-bg"></div>
      <div class="hero-veil"></div>
      <div class="container hero-inner">
        <div class="copy fade-up">
          <span class="eyebrow"
            ><el-icon><Lightning /></el-icon>开源免费 · 极速传输</span
          >
          <h1 :class="{ 'is-long': heroName.length > 6 }">
            {{ heroHead }}<span class="text-gradient">{{ heroTail }}</span>
          </h1>
          <p class="subtitle">简单 · 快速 · 安全的文件 / 文本传输工具</p>
          <ul class="badges">
            <li>
              <el-icon><Lightning /></el-icon>极速传输
            </li>
            <li>
              <el-icon><Lock /></el-icon>文件加密
            </li>
            <li>
              <el-icon><Delete /></el-icon>自动销毁
            </li>
            <li>
              <el-icon><User /></el-icon>无需注册
            </li>
          </ul>
          <div class="hero-actions">
            <a class="hero-primary" href="#transfer">
              <el-icon><Promotion /></el-icon>
              立即使用
              <el-icon class="arrow"><Right /></el-icon>
            </a>
            <router-link class="hero-secondary" to="/features">
              <el-icon><Reading /></el-icon>
              了解更多
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- 传输卡片 -->
    <div id="transfer" class="container card-wrap">
      <div
        v-tilt="{ max: 3, scale: 1.004 }"
        class="transfer-card surface"
        :class="{ dragging }"
        @dragover.prevent="onDragOver"
        @dragleave.prevent="onDragLeave"
        @drop.prevent="onDrop"
      >
        <div class="pane upload">
          <div class="pane-icon upload-icon">
            <el-icon :size="40"><UploadFilled /></el-icon>
          </div>
          <div class="pane-body">
            <h2>上传文件</h2>
            <p>支持各种格式的文件，最大支持 {{ maxSizeText }}</p>
            <div class="upload-actions">
              <button class="btn-grad upload-btn" type="button" @click="pickFile">
                <el-icon><Upload /></el-icon>
                选择文件上传
                <el-icon class="arrow"><Right /></el-icon>
              </button>
              <button class="upload-secondary" type="button" @click="pickFolder">
                <el-icon><FolderOpened /></el-icon>
                上传文件夹
              </button>
              <button class="upload-secondary" type="button" @click="openTextDialog">
                <el-icon><Link /></el-icon>
                文本分享
              </button>
            </div>
            <p class="drag-hint">
              支持多文件与文件夹，目录结构会完整保留
              <template v-if="!user.token">
                <span class="hint-dot">·</span>
                <router-link to="/login">登录后保存记录 →</router-link>
              </template>
            </p>
          </div>
          <div
            class="file-showcase"
            role="button"
            tabindex="0"
            @click="pickFile"
            @keyup.enter="pickFile"
          >
            <div class="file-icons">
              <span class="file-chip image"
                ><el-icon><Picture /></el-icon
              ></span>
              <span class="file-chip doc"
                ><el-icon><Document /></el-icon
              ></span>
              <span class="file-chip pdf">PDF</span>
              <span class="file-chip video"
                ><el-icon><VideoCamera /></el-icon
              ></span>
              <span class="file-chip more"
                ><el-icon><MoreFilled /></el-icon
              ></span>
            </div>
            <span class="showcase-note">一键分享，轻松传递</span>
            <span class="showcase-line"></span>
          </div>
        </div>

        <div class="pane-divider"></div>

        <div class="pane pickup">
          <div class="pane-icon pickup-icon">
            <el-icon :size="34"><Download /></el-icon>
          </div>
          <div class="pane-body">
            <h2>提取文件</h2>
            <p>输入提取码，即可下载文件</p>
          </div>
          <div class="pickup-form">
            <div class="code-field" :class="{ error: codeError }">
              <el-icon><Lock /></el-icon>
              <input
                v-model="code"
                maxlength="6"
                inputmode="text"
                autocomplete="off"
                spellcheck="false"
                placeholder="请输入 6 位提取码"
                @input="onCodeInput"
                @keyup.enter="submitPickup"
              />
            </div>
            <button
              class="btn-grad pickup-btn"
              type="button"
              :disabled="pickupLoading"
              @click="submitPickup"
            >
              <span v-if="!pickupLoading"
                >立即提取 <el-icon><Right /></el-icon
              ></span>
              <span v-else>提取中…</span>
            </button>
          </div>
        </div>

        <div v-if="dragging" class="drop-mask">
          <el-icon :size="42"><UploadFilled /></el-icon>
          <strong>松开鼠标，开始上传</strong>
          <span>{{ maxSizeText }} 以内的文件</span>
        </div>
      </div>

      <input ref="fileInput" type="file" class="hidden-input" multiple @change="onFileChange" />
      <input
        ref="folderInput"
        type="file"
        class="hidden-input"
        webkitdirectory
        directory
        multiple
        @change="onFileChange"
      />

      <div v-if="settings.announcement" class="announce">
        <el-icon><Bell /></el-icon>
        <span>{{ settings.announcement }}</span>
      </div>

      <!-- 特性条 -->
      <div class="strip">
        <div v-for="item in strip" :key="item.title" v-tilt="{ max: 4 }" class="strip-item">
          <span class="strip-icon"
            ><el-icon :size="22"><component :is="item.icon" /></el-icon
          ></span>
          <div>
            <strong>{{ item.title }}</strong>
            <span>{{ item.desc }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 能力介绍 -->
    <section class="container band">
      <div class="band-head">
        <span class="band-tag">安全与容量</span>
        <h2>传得出去，也守得住</h2>
        <p>在「输入提取码取件」的简单外壳下，是一套认真处理安全与容量的存储模型。</p>
      </div>
      <div class="band-grid">
        <article
          v-for="item in capabilities"
          :key="item.title"
          v-tilt="{ max: 6 }"
          class="cap surface"
        >
          <div class="cap-icon" :class="item.tone">
            <el-icon :size="22"><component :is="item.icon" /></el-icon>
          </div>
          <h3>{{ item.title }}</h3>
          <p>{{ item.desc }}</p>
          <span class="cap-meta">{{ item.meta }}</span>
        </article>
      </div>
    </section>

    <!-- 流程 -->
    <section class="container flow">
      <div class="flow-copy">
        <span class="band-tag">三步完成</span>
        <h2>像取快递一样取文件</h2>
        <p>不需要账号，不需要加好友。对方只需要一个 6 位提取码，或者直接打开你分享的链接。</p>
        <router-link to="/help" class="ghost-link"
          >查看完整使用帮助 <el-icon><Right /></el-icon
        ></router-link>
      </div>
      <ol class="flow-steps">
        <li v-for="(step, index) in flow" :key="step.title">
          <span class="index">{{ String(index + 1).padStart(2, '0') }}</span>
          <div>
            <strong>{{ step.title }}</strong>
            <p>{{ step.desc }}</p>
          </div>
        </li>
      </ol>
    </section>

    <!-- CTA -->
    <section class="container cta">
      <div class="cta-inner">
        <div class="plane">
          <el-icon :size="46"><Promotion /></el-icon>
        </div>
        <div>
          <h2>把文件交给对方，只需要一个提取码</h2>
          <p>免登录、加密存储，到期自动销毁；大文件也能断点续传。</p>
        </div>
        <div class="cta-actions">
          <button class="btn-grad" type="button" @click="pickFile">
            <el-icon><Upload /></el-icon> 立即传文件
          </button>
          <router-link to="/help" class="cta-ghost">使用帮助</router-link>
        </div>
      </div>
    </section>

    <div class="container signature">
      <span class="signature-line"></span>
      <el-icon><Star /></el-icon>
      <span>开源免费 · 极简高效 · 让文件传输更简单</span>
      <span class="signature-line"></span>
    </div>

    <!-- 上传设置 -->
    <el-dialog
      v-model="uploadDialog"
      title="分享设置"
      width="520px"
      align-center
      :close-on-click-modal="false"
      :before-close="beforeUploadDialogClose"
    >
      <div v-if="pendingFiles.length" class="file-row">
        <FileTypeIcon :kind="bundleMode ? 'archive' : fileKind(selectedFile?.name)" :size="44" />
        <div class="file-meta">
          <strong>{{ bundleTitle }}</strong>
          <span>
            {{ pendingFiles.length > 1 ? `${pendingFiles.length} 个文件 · ` : ''
            }}{{ formatBytes(totalPendingSize) }}
            <template v-if="bundleMode"> · 将打包为 ZIP 保留目录结构</template>
          </span>
        </div>
        <el-tag v-if="packaging" size="small" type="warning">打包中 {{ packageProgress }}%</el-tag>
        <el-tag v-else-if="hashing" size="small" type="info">校验中</el-tag>
        <el-tag v-else-if="fileSha" size="small" type="success">已校验</el-tag>
      </div>
      <div v-if="pendingFiles.length > 1" class="file-chips">
        <span v-for="item in pendingFiles.slice(0, 6)" :key="item.path" class="file-chip-name">
          {{ item.path.split('/').pop() }}
        </span>
        <span v-if="pendingFiles.length > 6" class="file-chip-more"
          >+{{ pendingFiles.length - 6 }}</span
        >
      </div>

      <el-form label-position="top" class="settings-form">
        <section class="form-section">
          <div class="form-section__head">
            <span>基础设置</span><em>决定分享何时失效、能取几次</em>
          </div>
          <el-form-item label="有效期">
            <el-radio-group
              v-model="options.expire_hours"
              class="seg-group"
              :style="{ '--seg-cols': expireOptions.length }"
            >
              <el-radio-button v-for="item in expireOptions" :key="item.value" :value="item.value">
                {{ item.label }}
              </el-radio-button>
            </el-radio-group>
          </el-form-item>
          <div class="two-cols">
            <el-form-item label="取件次数">
              <el-select v-model="options.max_downloads" size="default" style="width: 100%">
                <el-option
                  v-for="item in downloadOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="备注">
              <el-input
                v-model="options.note"
                maxlength="60"
                placeholder="仅自己可见，如：交付设计稿"
              />
            </el-form-item>
          </div>
        </section>

        <section class="form-section">
          <div class="form-section__head"><span>访问方式</span><em>决定对方如何取走文件</em></div>
          <div class="access-cards access-cards--row">
            <label
              v-for="item in accessOptions"
              :key="item.value"
              class="access-card"
              :class="{ 'is-active': options.access_level === item.value }"
            >
              <input v-model="options.access_level" type="radio" :value="item.value" />
              <span class="access-card__icon"
                ><el-icon><component :is="item.icon" /></el-icon
              ></span>
              <span class="access-card__body">
                <strong>{{ item.title }}</strong>
                <small>{{ item.desc }}</small>
              </span>
              <span class="access-card__check"
                ><el-icon><Check /></el-icon
              ></span>
            </label>
          </div>
          <p class="access-hint">{{ uploadAccessHint }}</p>
          <div v-if="options.access_level === 'password'" class="access-extra">
            <el-input
              v-model="options.access_password"
              type="password"
              show-password
              maxlength="64"
              placeholder="设置访问密码，取件时需额外输入"
            />
          </div>
        </section>

        <section v-if="settings.upload_need_password" class="form-section">
          <div class="form-section__head"><span>上传口令</span><em>本站限制了匿名上传</em></div>
          <el-input
            v-model="options.password"
            type="password"
            show-password
            placeholder="请输入本站上传口令"
          />
        </section>
      </el-form>

      <div v-if="uploading || resume || packaging" class="progress-box">
        <div class="progress-head">
          <span>{{
            packaging
              ? '正在打包文件（保留目录结构）…'
              : uploading
                ? '正在加密上传…'
                : '上次上传未完成'
          }}</span>
          <strong>{{ packaging ? packageProgress : progress }}%</strong>
        </div>
        <div class="progress-track">
          <i :style="{ width: (packaging ? packageProgress : progress) + '%' }"></i>
        </div>
        <p v-if="resume && !uploading" class="progress-tip">
          已保留 {{ resume.uploaded.size }} / {{ resume.total }} 个分片，可继续上传。
        </p>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button :disabled="uploading" @click="uploadDialog = false">取消</el-button>
          <el-button type="primary" :loading="uploading" @click="startUpload">
            {{ resume && !uploading ? '继续上传' : '开始上传' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 文本分享 -->
    <el-dialog
      v-model="textDialog"
      title="文本分享"
      width="520px"
      align-center
      :close-on-click-modal="false"
    >
      <el-form label-position="top">
        <section class="form-section">
          <div class="form-section__head">
            <span>文本内容</span><em>支持 Markdown、配置、SQL 等纯文本</em>
          </div>
          <el-input
            v-model="textForm.content"
            type="textarea"
            :rows="8"
            maxlength="20000"
            show-word-limit
            placeholder="粘贴需要分享的文本…"
          />
        </section>

        <section class="form-section">
          <div class="form-section__head"><span>分享设置</span><em>有效期与访问方式</em></div>
          <el-form-item label="有效期">
            <el-radio-group
              v-model="textForm.expire_hours"
              class="seg-group"
              :style="{ '--seg-cols': expireOptions.length }"
            >
              <el-radio-button v-for="item in expireOptions" :key="item.value" :value="item.value">
                {{ item.label }}
              </el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="访问方式">
            <div class="access-cards access-cards--row">
              <label
                v-for="item in accessOptions"
                :key="item.value"
                class="access-card"
                :class="{ 'is-active': textForm.access_level === item.value }"
              >
                <input v-model="textForm.access_level" type="radio" :value="item.value" />
                <span class="access-card__icon"
                  ><el-icon><component :is="item.icon" /></el-icon
                ></span>
                <span class="access-card__body">
                  <strong>{{ item.title }}</strong>
                  <small>{{ item.desc }}</small>
                </span>
                <span class="access-card__check"
                  ><el-icon><Check /></el-icon
                ></span>
              </label>
            </div>
          </el-form-item>
          <p class="access-hint">{{ textAccessHint }}</p>
          <div v-if="textForm.access_level === 'password'" class="access-extra">
            <el-input
              v-model="textForm.access_password"
              type="password"
              show-password
              maxlength="64"
              placeholder="设置访问密码，取件时需额外输入"
            />
          </div>
        </section>

        <section v-if="settings.upload_need_password" class="form-section">
          <div class="form-section__head"><span>上传口令</span><em>本站限制了匿名上传</em></div>
          <el-input
            v-model="textForm.password"
            type="password"
            show-password
            placeholder="请输入本站上传口令"
          />
        </section>
      </el-form>
      <template #footer>
        <el-button @click="textDialog = false">取消</el-button>
        <el-button type="primary" :loading="textSubmitting" @click="submitText"
          >生成提取码</el-button
        >
      </template>
    </el-dialog>

    <!-- 取件结果 -->
    <el-dialog v-model="pickupDialog" width="500px" align-center class="pickup-dialog">
      <div v-if="pickupData" class="pickup-result">
        <div class="result-head">
          <FileTypeIcon
            :kind="pickupData.share.kind === 'text' ? 'doc' : fileKind(pickupData.share.filename)"
            :size="50"
          />
          <div>
            <h3>{{ pickupData.share.kind === 'text' ? '文本分享' : pickupData.share.filename }}</h3>
            <p>
              {{ formatBytes(pickupData.share.size) }}
              <span>·</span>
              {{ pickupData.share.expire_at ? remaining(pickupData.share.expire_at) : '永久有效' }}
              <span v-if="pickupData.share.remaining !== null"
                >· 剩余 {{ pickupData.share.remaining }} 次</span
              >
            </p>
          </div>
        </div>

        <pre v-if="pickupData.share.kind === 'text'" class="text-content">{{
          pickupData.text
        }}</pre>

        <div v-if="previewKind === 'image'" class="preview-box">
          <img :src="previewUrl" :alt="pickupData.share.filename" />
        </div>

        <div v-if="pickupData.share.kind === 'file'" class="download-box">
          <button class="btn-grad download-btn" type="button" @click="download">
            <el-icon><Download /></el-icon> 下载文件
          </button>
          <a
            v-if="previewKind === 'pdf'"
            class="preview-link"
            :href="previewUrl"
            target="_blank"
            rel="noopener"
          >
            <el-icon><Document /></el-icon> 在线预览 PDF
          </a>
          <p>下载凭证 5 分钟内有效，过期后重新提取即可</p>
        </div>
        <div v-else class="download-box">
          <button class="btn-grad download-btn" type="button" @click="copyText">
            <el-icon><CopyDocument /></el-icon> 复制文本
          </button>
        </div>
      </div>
    </el-dialog>

    <el-dialog v-model="passwordDialog" title="该分享需要访问密码" width="400px" align-center>
      <p class="password-tip">提取码已验证，请输入发送者设置的访问密码。</p>
      <el-input
        v-model="accessPassword"
        type="password"
        show-password
        size="large"
        placeholder="请输入访问密码"
        @keyup.enter="retryPickup"
      />
      <template #footer>
        <el-button @click="passwordDialog = false">取消</el-button>
        <el-button type="primary" :loading="pickupLoading" @click="retryPickup">确认取件</el-button>
      </template>
    </el-dialog>

    <ShareResult v-model="resultVisible" :share="createdShare" @again="pickFile" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

// 首屏标题用的站酷快乐体（OFL），按 unicode-range 分片，只在首页加载
import '../styles/zcool-kuaile.css'
import {
  Bell,
  CircleCheck,
  Clock,
  CopyDocument,
  Delete,
  Document,
  Download,
  FolderOpened,
  Key,
  Lightning,
  Link,
  Lock,
  MoreFilled,
  Picture,
  Promotion,
  Reading,
  Right,
  Star,
  Upload,
  UploadFilled,
  User,
  VideoCamera
} from '@element-plus/icons-vue'
import {
  pickup as pickupApi,
  uploadChunk,
  uploadComplete,
  uploadInit,
  uploadText,
  downloadUrl
} from '@/api'
import { useAppStore } from '@/stores/app'
import { useUserStore } from '@/stores/user'
import { fileKind, formatBytes, remaining } from '@/utils/format'
import tilt from '@/utils/tilt'
import { buildZip, zipFileName } from '@/utils/zip'
import FileTypeIcon from '@/components/FileTypeIcon.vue'
import ShareResult from '@/components/ShareResult.vue'

const vTilt = tilt

const app = useAppStore()
const user = useUserStore()
const route = useRoute()
const router = useRouter()

const settings = computed(() => app.settings)
/** 首屏标题：跟随后台站点名，末两字保留渐变强调 */
const heroName = computed(() => app.siteName || '极简快传')
const heroHead = computed(() => (heroName.value.length > 2 ? heroName.value.slice(0, -2) : ''))
const heroTail = computed(() =>
  heroName.value.length > 2 ? heroName.value.slice(-2) : heroName.value
)

const maxSizeText = computed(() => {
  const mb = Number(app.maxFileMb || 0)
  if (mb >= 1024) {
    const gb = mb / 1024
    return `${Number.isInteger(gb) ? gb : gb.toFixed(1)} GB`
  }
  return `${mb} MB`
})

const strip = [
  { title: '极速传输', desc: '秒传大文件', icon: Promotion },
  { title: '安全可靠', desc: '文件加密保护', icon: Lock },
  { title: '自动销毁', desc: '到期后自动删除', icon: Clock },
  { title: '开源免费', desc: '完全开源，永久免费', icon: Star }
]

const capabilities = [
  {
    icon: Lock,
    tone: 'mint',
    title: '分块加密落盘',
    desc: 'AES-256-GCM 加密后再写入磁盘，每个文件独立随机密钥，数据库只保存被主密钥包裹的密钥密文。',
    meta: '零明文存储'
  },
  {
    icon: Key,
    tone: 'violet',
    title: '提取码不可反查',
    desc: '库中只保存 HMAC 索引与加密密文，即使数据库被拖走，也无法批量还原有效提取码。',
    meta: '防撞库'
  },
  {
    icon: CircleCheck,
    tone: 'amber',
    title: '到期即销毁',
    desc: '按有效期与取件次数自动清理，次数用尽时下载结束即释放密文，并写入清理日志。',
    meta: '阅后即焚'
  }
]

const flow = [
  { title: '选择文件或粘贴文本', desc: '设置有效期与取件次数，需要时可加访问口令。' },
  { title: '获得 6 位提取码', desc: '同时生成取件链接与二维码，任选一种发给对方。' },
  { title: '对方输入提取码取件', desc: '文本直接展示，文件通过短时效票据下载。' }
]

/* ----------------------------- 上传 ----------------------------- */
const fileInput = ref(null)
const folderInput = ref(null)
const dragging = ref(false)
const pendingFiles = ref([])
const selectedFile = ref(null)
const uploadDialog = ref(false)
const uploading = ref(false)
const packaging = ref(false)
const packageProgress = ref(0)
const progress = ref(0)
const hashing = ref(false)
const fileSha = ref(null)
const resume = ref(null)
const resultVisible = ref(false)
const createdShare = ref(null)

const options = reactive({
  expire_hours: 24,
  max_downloads: 0,
  note: '',
  password: '',
  access_level: 'code',
  access_password: ''
})

const bundleMode = computed(() => pendingFiles.value.length > 1)
const totalPendingSize = computed(() =>
  pendingFiles.value.reduce((sum, item) => sum + (item.file.size || 0), 0)
)
const folderName = computed(() => {
  const first = pendingFiles.value[0]?.path || ''
  return first.includes('/') ? first.split('/')[0] : ''
})
const bundleTitle = computed(() => {
  if (!bundleMode.value) return selectedFile.value?.name || ''
  return `${folderName.value || '文件包'} · ${pendingFiles.value.length} 个文件`
})
const folderFileLimit = computed(() => Number(settings.value.folder_max_files || 0))

const expireOptions = computed(() => {
  const max = Number(settings.value.max_expire_hours || 720)
  const configured = Array.isArray(settings.value.expire_options)
    ? settings.value.expire_options
    : []
  const values = (configured.length ? configured : [1, 24, 72, 168, 720, 0])
    .map(Number)
    .filter((value) => Number.isFinite(value))
    .filter((value) => (value === 0 ? settings.value.allow_permanent : value > 0 && value <= max))
  const unique = [...new Set(values)]
  if (settings.value.allow_permanent && !unique.includes(0)) unique.push(0)
  return unique.map((value) => ({
    value,
    label: value === 0 ? '永久' : value % 24 === 0 ? `${value / 24} 天` : `${value} 小时`
  }))
})

const downloadOptions = computed(() => {
  const limit = Number(settings.value.max_downloads_limit || 0)
  const list = [
    { label: '不限次数', value: 0 },
    { label: '仅 1 次', value: 1 },
    { label: '5 次', value: 5 },
    { label: '10 次', value: 10 }
  ]
  if (!limit) return list
  return list.filter((item) => item.value === 0 || item.value <= limit)
})

const accessOptions = [
  { value: 'code', title: '提取码', desc: '对方可只凭 6 位码取件，也可直接打开链接', icon: Key },
  { value: 'link', title: '仅链接', desc: '只能通过完整链接取件，单独输入提取码无效', icon: Link },
  { value: 'password', title: '提取码 + 密码', desc: '对方需同时输入 6 位码与访问密码', icon: Lock }
]

const uploadAccessHint = computed(
  () => accessOptions.find((item) => item.value === options.access_level)?.desc || ''
)

const textAccessHint = computed(
  () => accessOptions.find((item) => item.value === textForm.access_level)?.desc || ''
)

function pickFile() {
  resultVisible.value = false
  fileInput.value?.click()
}

function pickFolder() {
  resultVisible.value = false
  folderInput.value?.click()
}

function onFileChange(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (files.length) {
    acceptFiles(files.map((file) => ({ file, path: file.webkitRelativePath || file.name })))
  }
}

function onDragOver() {
  dragging.value = true
}

function onDragLeave(event) {
  if (!event.currentTarget.contains(event.relatedTarget)) dragging.value = false
}

async function onDrop(event) {
  dragging.value = false
  const items = event.dataTransfer?.items
  if (items && items.length && items[0].webkitGetAsEntry) {
    const entries = []
    const walkers = []
    for (const item of items) {
      const entry = item.webkitGetAsEntry?.()
      if (entry) walkers.push(walkEntry(entry, '', entries))
    }
    await Promise.all(walkers)
    if (entries.length) {
      acceptFiles(entries)
      return
    }
  }
  const files = Array.from(event.dataTransfer?.files || [])
  if (files.length) {
    acceptFiles(files.map((file) => ({ file, path: file.name })))
  }
}

function walkEntry(entry, prefix, out) {
  return new Promise((resolve) => {
    if (entry.isFile) {
      entry.file(
        (file) => {
          out.push({ file, path: `${prefix}${file.name}` })
          resolve()
        },
        () => resolve()
      )
      return
    }
    if (entry.isDirectory) {
      const reader = entry.createReader()
      const readBatch = () => {
        reader.readEntries(
          async (batch) => {
            if (!batch.length) {
              resolve()
              return
            }
            await Promise.all(
              batch.map((child) => walkEntry(child, `${prefix}${entry.name}/`, out))
            )
            readBatch()
          },
          () => resolve()
        )
      }
      readBatch()
      return
    }
    resolve()
  })
}

function blockedExtension(name) {
  const raw = String(settings.value.blocked_extensions || '')
  const list = raw
    .split(',')
    .map((item) => item.trim().toLowerCase().replace(/^\./, ''))
    .filter(Boolean)
  const ext = (name.split('.').pop() || '').toLowerCase()
  return list.includes(ext)
}

function resetUploadOptions() {
  options.expire_hours = nearestExpire(settings.value.default_expire_hours || 24)
  options.max_downloads = Number(settings.value.default_max_downloads || 0)
  options.note = ''
  options.password = ''
  options.access_level = 'code'
  options.access_password = ''
}

function acceptFiles(entries) {
  const valid = []
  for (const entry of entries) {
    const file = entry.file
    if (!file.size) {
      ElMessage.error(`“${file.name}”是空文件，已跳过`)
      continue
    }
    if (file.size > app.maxFileMb * 1024 * 1024) {
      ElMessage.error(`“${file.name}”超过单文件上限 ${maxSizeText.value}`)
      continue
    }
    if (blockedExtension(file.name)) {
      ElMessage.error(`“${file.name}”属于站点禁止上传的类型`)
      continue
    }
    valid.push({ file, path: entry.path || file.name })
  }
  if (!valid.length) return
  if (folderFileLimit.value > 0 && valid.length > folderFileLimit.value) {
    ElMessage.error(`一次最多上传 ${folderFileLimit.value} 个文件，本次选择了 ${valid.length} 个`)
    return
  }
  const total = valid.reduce((sum, item) => sum + item.file.size, 0)
  if (total > app.maxFileMb * 1024 * 1024) {
    ElMessage.error(`本次合计 ${formatBytes(total)}，超过单次上限 ${maxSizeText.value}`)
    return
  }
  pendingFiles.value = valid
  resume.value = null
  fileSha.value = null
  progress.value = 0
  packageProgress.value = 0
  selectedFile.value = valid.length === 1 ? valid[0].file : null
  resetUploadOptions()
  uploadDialog.value = true
  if (selectedFile.value) hashFile(selectedFile.value)
}

function nearestExpire(hours) {
  if (!hours) return settings.value.allow_permanent ? 0 : expireOptions.value[0]?.value || 24
  const candidates = expireOptions.value.filter((item) => item.value > 0)
  return (
    candidates.reduce(
      (best, item) => (Math.abs(item.value - hours) < Math.abs(best.value - hours) ? item : best),
      candidates[0]
    )?.value || 24
  )
}

async function hashFile(file) {
  if (file.size > 48 * 1024 * 1024 || !window.crypto?.subtle) return
  hashing.value = true
  try {
    const buffer = await file.arrayBuffer()
    const digest = await window.crypto.subtle.digest('SHA-256', buffer)
    fileSha.value = Array.from(new Uint8Array(digest))
      .map((byte) => byte.toString(16).padStart(2, '0'))
      .join('')
  } catch {
    fileSha.value = null
  } finally {
    hashing.value = false
  }
}

function beforeUploadDialogClose(done) {
  if (uploading.value) {
    ElMessage.warning('正在上传，请稍候')
    return
  }
  done()
}

async function startUpload() {
  if (options.access_level === 'password' && !options.access_password.trim()) {
    ElMessage.warning('请设置访问密码')
    return
  }
  let file = selectedFile.value
  if (!file && !bundleMode.value) return
  uploading.value = true
  progress.value = 0
  try {
    if (resume.value && resume.value.file && !bundleMode.value) {
      file = resume.value.file
    }
    if (bundleMode.value && !resume.value) {
      packaging.value = true
      packageProgress.value = 0
      const { blob } = await buildZip(pendingFiles.value, (done, total) => {
        packageProgress.value = Math.round((done / total) * 100)
      })
      file = new File([blob], zipFileName(folderName.value || '极简快传'), {
        type: 'application/zip'
      })
      selectedFile.value = file
      packaging.value = false
      await hashFile(file)
    } else {
      packaging.value = false
    }
    let uploadId = resume.value?.uploadId
    let chunkSize = 4 * 1024 * 1024
    let total = Math.max(1, Math.ceil(file.size / chunkSize))
    let uploaded = new Set()

    if (uploadId) {
      chunkSize = resume.value.chunkSize
      total = resume.value.total
      uploaded = new Set(resume.value.uploaded)
    } else {
      const init = await uploadInit({
        filename: file.name,
        size: file.size,
        sha256: fileSha.value,
        expire_hours: options.expire_hours,
        max_downloads: options.max_downloads,
        note: options.note || null,
        password: options.password || null,
        access_level: options.access_level,
        access_password: options.access_password || null
      })
      if (init.instant) {
        createdShare.value = init.share
        resultVisible.value = true
        uploadDialog.value = false
        ElMessage.success('命中已有内容，秒传完成')
        app.refreshSite()
        uploading.value = false
        return
      }
      uploadId = init.upload_id
      chunkSize = init.chunk_size
      total = init.total_chunks
      resume.value = { uploadId, chunkSize, total, uploaded, file }
    }

    const pending = []
    for (let index = 0; index < total; index += 1) {
      if (!uploaded.has(index)) pending.push(index)
    }

    let cursor = 0
    let done = uploaded.size
    progress.value = Math.round((done / total) * 100)

    const worker = async () => {
      while (cursor < pending.length) {
        const index = pending[cursor]
        cursor += 1
        const start = index * chunkSize
        const blob = file.slice(start, Math.min(start + chunkSize, file.size))
        await uploadChunk(uploadId, index, blob)
        uploaded.add(index)
        done += 1
        progress.value = Math.min(99, Math.round((done / total) * 100))
      }
    }

    await Promise.all([worker(), worker()])
    const result = await uploadComplete(uploadId, { sha256: fileSha.value })
    createdShare.value = result.share
    progress.value = 100
    resume.value = null
    uploadDialog.value = false
    resultVisible.value = true
    app.refreshSite()
  } catch (error) {
    if (selectedFile.value) {
      if (!resume.value) {
        resume.value = {
          uploadId: null,
          chunkSize: 4 * 1024 * 1024,
          total: 0,
          uploaded: new Set(),
          file
        }
      }
    }
    ElMessage.error(error.message || '上传失败')
    if (resume.value && !resume.value.uploadId) resume.value = null
  } finally {
    uploading.value = false
  }
}

/* ----------------------------- 文本 ----------------------------- */
const textDialog = ref(false)
const textSubmitting = ref(false)
const textForm = reactive({
  content: '',
  expire_hours: 24,
  password: '',
  access_level: 'code',
  access_password: ''
})

function openTextDialog() {
  if (!settings.value.allow_text) {
    ElMessage.warning('本站暂未开启文本分享')
    return
  }
  textForm.content = ''
  textForm.expire_hours = nearestExpire(settings.value.default_expire_hours || 24)
  textForm.password = ''
  textForm.access_level = 'code'
  textForm.access_password = ''
  textDialog.value = true
}

async function submitText() {
  if (!textForm.content.trim()) {
    ElMessage.warning('请先输入文本内容')
    return
  }
  if (textForm.access_level === 'password' && !textForm.access_password.trim()) {
    ElMessage.warning('请设置访问密码')
    return
  }
  textSubmitting.value = true
  try {
    const data = await uploadText({
      content: textForm.content,
      expire_hours: textForm.expire_hours,
      password: textForm.password || null,
      access_level: textForm.access_level,
      access_password: textForm.access_password || null
    })
    createdShare.value = data.share
    textDialog.value = false
    resultVisible.value = true
    app.refreshSite()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    textSubmitting.value = false
  }
}

/* ----------------------------- 取件 ----------------------------- */
const code = ref('')
const codeError = ref(false)
const pickupLoading = ref(false)
const pickupDialog = ref(false)
const pickupData = ref(null)
const passwordDialog = ref(false)
const accessPassword = ref('')

const IMAGE_EXT = ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp', 'avif']
const previewKind = computed(() => {
  const share = pickupData.value?.share
  if (!share || share.kind !== 'file' || !share.filename) return ''
  const ext = share.filename.split('.').pop()?.toLowerCase() || ''
  if (IMAGE_EXT.includes(ext)) return 'image'
  if (ext === 'pdf') return 'pdf'
  return ''
})
const previewUrl = computed(() =>
  pickupData.value?.ticket ? downloadUrl(pickupData.value.ticket, true) : ''
)

function onCodeInput() {
  code.value = code.value
    .toUpperCase()
    .replace(/[^0-9A-HJ-NP-Z]/g, '')
    .slice(0, 6)
  codeError.value = false
}

async function submitPickup() {
  if (code.value.length !== 6) {
    codeError.value = true
    ElMessage.warning('请输入 6 位提取码')
    return
  }
  pickupLoading.value = true
  try {
    pickupData.value = await pickupApi({
      code: code.value,
      password: accessPassword.value || undefined,
      link_key: route.query.k ? String(route.query.k) : undefined
    })
    pickupDialog.value = true
    passwordDialog.value = false
    accessPassword.value = ''
    codeError.value = false
    // 取件成功后清掉地址栏里的提取码与链接密钥：刷新页面回到首页，不会重复触发取件
    if (route.params.code) {
      router.replace({ path: '/', query: {} })
    }
  } catch (error) {
    if (error.status === 403 && String(error.message).includes('密码')) {
      passwordDialog.value = true
      ElMessage.warning(error.message || '该分享需要访问密码')
    } else {
      codeError.value = true
      ElMessage.error(error.message)
    }
  } finally {
    pickupLoading.value = false
  }
}

function retryPickup() {
  if (!accessPassword.value.trim()) {
    ElMessage.warning('请输入访问密码')
    return
  }
  submitPickup()
}

function download() {
  if (!pickupData.value?.ticket) return
  window.location.href = downloadUrl(pickupData.value.ticket)
}

async function copyText() {
  try {
    await navigator.clipboard.writeText(pickupData.value?.text || '')
    ElMessage.success('已复制')
  } catch {
    ElMessage.warning('复制失败，请手动选择文本')
  }
}

onMounted(async () => {
  await app.bootstrap()
  const preset = route.params.code
  if (preset) {
    code.value = String(preset).toUpperCase().slice(0, 6)
    submitPickup()
  }
})
</script>

<style scoped>
.home {
  overflow: hidden;
}

/* ---------------- Hero ---------------- */
.hero {
  position: relative;
  min-height: 620px;
  display: flex;
  align-items: flex-start;
}

.hero-bg {
  position: absolute;
  inset: 0 0 -180px;
  background: var(--hero-image) center 44% / cover no-repeat;
  transform: scale(1.02);
  animation: heroDrift 18s ease-in-out infinite alternate;
  -webkit-mask-image: linear-gradient(180deg, #000 68%, transparent 98%);
  mask-image: linear-gradient(180deg, #000 68%, transparent 98%);
}

.hero-veil {
  position: absolute;
  inset: 0 0 -180px;
  -webkit-mask-image: linear-gradient(180deg, #000 58%, transparent 96%);
  mask-image: linear-gradient(180deg, #000 58%, transparent 96%);
  background:
    linear-gradient(
      90deg,
      rgb(var(--hero-veil-rgb) / 0.92) 0%,
      rgb(var(--hero-veil-rgb) / 0.8) 36%,
      rgb(var(--hero-veil-rgb) / 0.16) 64%,
      rgb(var(--hero-veil-rgb) / 0) 82%
    ),
    linear-gradient(
      180deg,
      rgb(var(--hero-veil-rgb) / 0.16) 0%,
      rgb(var(--hero-veil-rgb) / 0) 26%,
      rgb(var(--hero-veil-rgb) / 0) 62%,
      var(--bg) 100%
    );
}

html.dark .hero-veil {
  background:
    linear-gradient(
      90deg,
      rgb(var(--hero-veil-rgb) / 0.94) 0%,
      rgb(var(--hero-veil-rgb) / 0.78) 38%,
      rgb(var(--hero-veil-rgb) / 0.14) 66%,
      rgb(var(--hero-veil-rgb) / 0) 84%
    ),
    linear-gradient(
      180deg,
      rgb(var(--hero-veil-rgb) / 0.2) 0%,
      rgb(var(--hero-veil-rgb) / 0) 26%,
      rgb(var(--hero-veil-rgb) / 0) 62%,
      var(--bg) 100%
    );
}

.hero-inner {
  position: relative;
  padding-top: 74px;
  padding-bottom: 130px;
}

.copy h1 {
  position: relative;
  display: block;
  width: fit-content;
  margin-top: 20px;
  font-family: 'ZCOOL KuaiLe', 'Moon Stars Kai', 'STKaiti', 'KaiTi', cursive;
  font-size: clamp(56px, 7vw, 94px);
  font-weight: 400;
  letter-spacing: 0.5px;
  line-height: 1.1;
  color: var(--ink-900);
}

.copy h1.is-long {
  font-size: clamp(34px, 5vw, 62px);
}

.copy h1::after {
  content: '';
  position: absolute;
  left: 1%;
  bottom: -11px;
  width: 94%;
  height: 13px;
  /* 用蒙版保留手绘弧线，颜色取主题品牌色，换肤时同步变化 */
  background: rgb(var(--brand-rgb) / 0.46);
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 14' preserveAspectRatio='none'%3E%3Cpath d='M3 9 C 72 3, 188 2, 297 8' fill='none' stroke='%23000' stroke-width='3.2' stroke-linecap='round'/%3E%3C/svg%3E")
    center / 100% 100% no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 14' preserveAspectRatio='none'%3E%3Cpath d='M3 9 C 72 3, 188 2, 297 8' fill='none' stroke='%23000' stroke-width='3.2' stroke-linecap='round'/%3E%3C/svg%3E")
    center / 100% 100% no-repeat;
  pointer-events: none;
}

.subtitle {
  margin-top: 18px;
  font-size: clamp(16px, 1.6vw, 21px);
  color: var(--ink-700);
  letter-spacing: 0.9px;
}

.badges {
  display: flex;
  gap: 10px;
  list-style: none;
  padding: 0;
  margin: 28px 0 0;
  flex-wrap: wrap;
  font-size: 13.5px;
  font-weight: 500;
  color: var(--ink-700);
}

.badges li {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 14px 7px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.62);
  border: 1px solid rgb(var(--brand-rgb) / 0.14);
  box-shadow: 0 8px 18px -16px rgb(var(--brand-deep-rgb) / 0.6);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  transition:
    transform 0.2s ease,
    border-color 0.2s ease,
    background 0.2s ease;
}

.badges li:hover {
  transform: translateY(-1px);
  border-color: rgb(var(--brand-rgb) / 0.32);
  background: rgba(255, 255, 255, 0.82);
}

html.dark .badges li {
  background: rgba(16, 36, 34, 0.55);
  border-color: rgba(116, 201, 197, 0.18);
}

html.dark .badges li:hover {
  background: rgba(22, 48, 46, 0.72);
  border-color: rgba(116, 201, 197, 0.36);
}

.badges .el-icon {
  color: var(--brand-600);
  font-size: 16px;
}

.eyebrow .el-icon {
  color: var(--brand-600);
  font-size: 14px;
}

.copy .eyebrow {
  background: rgba(255, 255, 255, 0.72);
  box-shadow:
    0 12px 24px -20px rgb(var(--brand-deep-rgb) / 0.8),
    0 1px 0 rgba(255, 255, 255, 0.7) inset;
  letter-spacing: 0.3px;
}

html.dark .copy .eyebrow {
  background: rgba(18, 48, 46, 0.72);
  box-shadow: 0 1px 0 rgba(255, 255, 255, 0.06) inset;
}

.hero-actions {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 32px;
  flex-wrap: wrap;
}

.hero-primary,
.hero-secondary {
  height: 50px;
  padding: 0 25px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 14.5px;
  font-weight: 600;
  transition:
    transform 0.22s ease,
    box-shadow 0.22s ease,
    background 0.22s ease;
}

.hero-primary {
  color: #fff;
  background: var(--grad-brand);
  box-shadow:
    0 18px 34px -18px rgb(var(--brand-deep-rgb) / 0.62),
    0 1px 0 rgba(255, 255, 255, 0.35) inset;
}

.hero-primary:hover {
  transform: translateY(-2px);
  box-shadow:
    0 24px 40px -18px rgb(var(--brand-deep-rgb) / 0.7),
    0 1px 0 rgba(255, 255, 255, 0.35) inset;
}

/* 深色主题下品牌色阶会变浅，白字对比不足，这里单独用深青渐变 */
html.dark .hero-primary {
  background: linear-gradient(120deg, #1f8f8a 0%, #15716e 55%, #105b59 100%);
}

.hero-primary .arrow {
  opacity: 0.8;
  transition: transform 0.22s ease;
}

.hero-primary:hover .arrow {
  transform: translateX(3px);
}

.hero-secondary .el-icon {
  color: var(--brand-600);
}

.hero-secondary {
  color: var(--ink-700);
  border: 1px solid rgb(var(--brand-rgb) / 0.18);
  background: rgba(255, 255, 255, 0.56);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
}

.hero-secondary:hover {
  transform: translateY(-2px);
  background: rgba(255, 255, 255, 0.78);
  border-color: rgb(var(--brand-rgb) / 0.35);
}

html.dark .hero-secondary,
html.dark .upload-secondary {
  color: var(--ink-800);
  background: rgba(16, 36, 34, 0.58);
  border-color: var(--glass-border);
}

html.dark .hero-secondary:hover,
html.dark .upload-secondary:hover {
  color: var(--ink-900);
  background: rgba(24, 52, 49, 0.82);
  border-color: rgba(116, 201, 197, 0.4);
}

/* ---------------- 卡片 ---------------- */
.card-wrap {
  position: relative;
  margin-top: -128px;
  scroll-margin-top: 92px;
  z-index: 5;
}

.card-wrap::before {
  content: '';
  position: absolute;
  z-index: -1;
  inset: 8% -2% -12%;
  pointer-events: none;
  background:
    radial-gradient(46% 62% at 24% 50%, rgb(var(--brand-rgb) / 0.32), transparent 72%),
    radial-gradient(40% 54% at 78% 46%, rgb(var(--brand-rgb) / 0.3), transparent 70%);
  filter: blur(42px);
}

html.dark .card-wrap::before {
  opacity: 0.55;
}

.transfer-card {
  position: relative;
  border-radius: 26px;
  border: 1px solid var(--glass-border);
  background: linear-gradient(
    135deg,
    rgb(var(--glass-tint) / var(--glass-alpha)),
    rgb(var(--glass-tint) / calc(var(--glass-alpha) * 0.2))
  );
  backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(var(--glass-blur)) saturate(var(--glass-saturate));
  box-shadow:
    0 1px 0 rgba(255, 255, 255, 0.98) inset,
    0 0 0 1px rgb(var(--brand-rgb) / 0.12),
    0 44px 100px -52px rgba(10, 75, 70, 0.62);
  overflow: hidden;
  transform-style: preserve-3d;
  will-change: transform;
  transition:
    transform 0.4s cubic-bezier(0.22, 1, 0.36, 1),
    box-shadow 0.3s ease;
}

.transfer-card::before {
  content: '';
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background: linear-gradient(
    118deg,
    rgba(255, 255, 255, 0.3) 0%,
    rgba(255, 255, 255, 0.05) 26%,
    transparent 45%,
    rgba(255, 255, 255, 0.14) 72%,
    transparent 100%
  );
  opacity: 0.8;
}

/* 跟随指针的反光只铺在玻璃表面，压到内容层下面，避免按钮被光晕冲白 */
.transfer-card::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  opacity: 0;
  background: radial-gradient(
    520px circle at var(--tilt-x, 50%) var(--tilt-y, 0%),
    rgba(255, 255, 255, 0.34),
    rgba(255, 255, 255, 0.05) 42%,
    transparent 68%
  );
  transition: opacity 0.25s ease;
}

.transfer-card:hover::after {
  opacity: 0.7;
}

html.dark .transfer-card::after {
  background: radial-gradient(
    520px circle at var(--tilt-x, 50%) var(--tilt-y, 0%),
    rgba(255, 255, 255, 0.16),
    rgba(255, 255, 255, 0.03) 42%,
    transparent 68%
  );
}

.transfer-card:hover {
  box-shadow:
    0 1px 0 rgba(255, 255, 255, 0.98) inset,
    0 0 0 1px rgb(var(--brand-rgb) / 0.1),
    0 54px 110px -48px rgba(10, 75, 70, 0.58);
}

html.dark .transfer-card {
  border-color: var(--line);
}

.transfer-card.dragging {
  box-shadow:
    0 0 0 3px rgb(var(--brand-rgb) / 0.22),
    var(--shadow-card);
}

.pane {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  gap: 26px;
  padding: 28px 34px;
}

.pane-icon {
  width: 84px;
  height: 84px;
  border-radius: 26px;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
}

.upload-icon {
  color: var(--brand-600);
  background: radial-gradient(
    circle at 30% 25%,
    rgb(var(--brand-rgb) / 0.42),
    rgb(var(--brand-rgb) / 0.1)
  );
}

.pickup-icon {
  color: #3b82f6;
  background: radial-gradient(
    circle at 30% 25%,
    rgba(147, 197, 253, 0.55),
    rgba(59, 130, 246, 0.1)
  );
}

.pane-body {
  flex: 1;
  min-width: 0;
}

.pane-body h2 {
  font-size: 20px;
  font-weight: 700;
  color: var(--ink-900);
}

.pane-body p {
  margin-top: 7px;
  font-size: 13.5px;
  color: var(--ink-500);
}

.upload-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 16px;
  flex-wrap: wrap;
}

.upload-btn {
  height: 46px;
  padding: 0 24px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 600;
}

.upload-btn .arrow {
  opacity: 0.75;
  margin-left: 2px;
}

.upload-secondary {
  height: 46px;
  padding: 0 20px;
  border-radius: 999px;
  border: 1px solid rgb(var(--brand-rgb) / 0.2);
  background: rgba(255, 255, 255, 0.58);
  color: var(--ink-700);
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 13.5px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.upload-secondary:hover {
  color: var(--brand-700);
  border-color: rgb(var(--brand-rgb) / 0.4);
  background: rgba(255, 255, 255, 0.8);
}

.drag-hint {
  margin-top: 12px !important;
  font-size: 12.5px !important;
  color: var(--ink-500) !important;
}

.drag-hint a {
  color: var(--brand-700);
  font-weight: 500;
}

.hint-dot {
  margin: 0 5px;
  color: var(--ink-300);
}

.file-showcase {
  position: relative;
  width: 314px;
  min-height: 156px;
  flex: 0 0 auto;
  border-radius: 20px;
  border: 1px solid var(--glass-border);
  background:
    radial-gradient(120% 90% at 50% 110%, rgb(var(--brand-rgb) / 0.2), transparent 62%),
    linear-gradient(
      135deg,
      rgb(var(--glass-tint) / var(--glass-alpha)),
      rgb(var(--glass-tint) / calc(var(--glass-alpha) * 0.22))
    );
  box-shadow:
    0 16px 40px -28px rgba(10, 75, 70, 0.5),
    0 1px 0 rgba(255, 255, 255, 0.92) inset;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  overflow: hidden;
  cursor: pointer;
  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease;
}

.file-showcase::before {
  content: '';
  position: absolute;
  width: 62%;
  height: 46px;
  left: 19%;
  bottom: 18px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.65);
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.42), rgb(var(--brand-rgb) / 0.08));
  transform: rotate(-5deg) skewX(-7deg);
  box-shadow: 0 14px 24px -18px rgba(10, 75, 70, 0.55);
}

.file-showcase:hover {
  transform: translateY(-3px);
  box-shadow:
    0 22px 44px -26px rgba(10, 75, 70, 0.55),
    0 1px 0 rgba(255, 255, 255, 0.96) inset;
}

html.dark .file-showcase {
  background:
    radial-gradient(120% 90% at 50% 110%, rgba(67, 176, 172, 0.18), transparent 62%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.08), rgba(255, 255, 255, 0.02));
  border-color: var(--line);
}

html.dark .file-showcase::before {
  border-color: rgba(116, 201, 197, 0.16);
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.08), rgb(var(--brand-rgb) / 0.1));
}

.file-icons {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 9px;
}

.file-chip {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 20px;
  box-shadow: 0 8px 16px -10px rgba(13, 48, 45, 0.55);
}

.file-chip.image {
  background: linear-gradient(145deg, #65a4ff, #3478e5);
}
.file-chip.doc {
  background: linear-gradient(145deg, #64b2ff, #2f7de0);
}
.file-chip.pdf {
  background: linear-gradient(145deg, #ffb35c, #ee8a2c);
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.2px;
}
.file-chip.video {
  background: linear-gradient(145deg, #39d4b2, #0f9f86);
}
.file-chip.more {
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgb(var(--brand-rgb) / 0.14);
  color: var(--ink-400);
  box-shadow: none;
}

.showcase-note {
  position: relative;
  z-index: 1;
  margin-top: 4px;
  font-family: 'Segoe Script', 'STKaiti', 'KaiTi', cursive;
  font-size: 15px;
  color: var(--brand-700);
  transform: rotate(-3deg);
}

.showcase-line {
  position: relative;
  z-index: 1;
  width: 116px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgb(var(--brand-rgb) / 0.4), transparent);
  transform: rotate(-3deg);
}

.pane-divider {
  height: 1px;
  margin: 0 34px;
  background: var(--line);
}

.pickup-form {
  display: flex;
  gap: 12px;
  flex: 0 0 auto;
  align-items: center;
}

.code-field {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 290px;
  height: 50px;
  padding: 0 16px;
  border-radius: 12px;
  border: 1px solid var(--line-strong);
  background: var(--card);
  color: var(--ink-300);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

.code-field:focus-within {
  border-color: var(--brand-400);
  box-shadow: 0 0 0 3px rgb(var(--brand-rgb) / 0.14);
}

.code-field.error {
  border-color: #f87171;
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.12);
}

.code-field input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 15px;
  letter-spacing: 3px;
  color: var(--ink-900);
  font-family: 'DIN Alternate', 'SFMono-Regular', Consolas, monospace;
}

.code-field input::placeholder {
  letter-spacing: 0;
  font-size: 13.5px;
  color: var(--ink-300);
  font-family: var(--el-font-family);
}

.pickup-btn {
  height: 50px;
  padding: 0 24px;
  border-radius: 12px;
  font-size: 14px;
  white-space: nowrap;
}

.hidden-input {
  display: none;
}

.drop-mask {
  position: absolute;
  inset: 0;
  z-index: 8;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--brand-700);
  background: rgba(236, 253, 248, 0.92);
  border: 2px dashed var(--brand-400);
  border-radius: 26px;
  backdrop-filter: blur(2px);
}

html.dark .drop-mask {
  background: rgba(12, 40, 36, 0.92);
  color: var(--brand-300);
}

.drop-mask span {
  font-size: 12.5px;
  color: var(--ink-500);
}

.announce {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 11px 16px;
  border-radius: 12px;
  font-size: 13px;
  color: var(--brand-800);
  background: rgb(var(--brand-rgb) / 0.08);
  border: 1px solid rgb(var(--brand-rgb) / 0.18);
}

/* ---------------- 特性条 ---------------- */
.strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  margin-top: 30px;
  padding: 6px 0;
}

.strip-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 24px;
  position: relative;
  border-radius: 14px;
  transition:
    transform 0.35s cubic-bezier(0.22, 1, 0.36, 1),
    background 0.2s ease,
    box-shadow 0.2s ease;
  will-change: transform;
}

.strip-item:hover {
  background: rgba(255, 255, 255, 0.34);
  box-shadow: 0 16px 34px -26px rgba(10, 75, 70, 0.4);
}

.strip-item + .strip-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 18%;
  height: 64%;
  width: 1px;
  background: var(--line);
}

.strip-icon {
  color: var(--brand-500);
  display: inline-flex;
  transform: translateY(1px);
}

.strip-item strong {
  display: block;
  font-size: 14px;
  color: var(--ink-800);
}

.strip-item span {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: var(--ink-400);
}

/* ---------------- 能力 ---------------- */
.band {
  padding-top: 86px;
}

.band-head {
  text-align: center;
  max-width: 620px;
  margin: 0 auto 34px;
}

.band-tag {
  display: inline-block;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 11.5px;
  letter-spacing: 1.5px;
  color: var(--brand-700);
  background: var(--brand-50);
  border: 1px solid var(--line);
}

.band-head h2,
.flow-copy h2,
.cta h2 {
  margin-top: 16px;
  font-size: clamp(24px, 3vw, 32px);
  letter-spacing: -0.5px;
  color: var(--ink-900);
}

.band-head p {
  margin-top: 12px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--ink-500);
}

.band-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}

.cap {
  padding: 26px 26px 24px;
  transform-style: preserve-3d;
  will-change: transform;
  transition:
    transform 0.4s cubic-bezier(0.22, 1, 0.36, 1),
    box-shadow 0.25s ease;
}

.cap:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-card);
}

.cap-icon {
  width: 44px;
  height: 44px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  margin-bottom: 16px;
}

.cap-icon.mint {
  background: var(--brand-50);
  color: var(--brand-600);
}
.cap-icon.violet {
  background: rgba(139, 92, 246, 0.12);
  color: #7c3aed;
}
.cap-icon.amber {
  background: rgba(245, 158, 11, 0.14);
  color: #d97706;
}

.cap h3 {
  font-size: 16px;
}

.cap p {
  margin-top: 9px;
  font-size: 13px;
  line-height: 1.85;
  color: var(--ink-500);
}

.cap-meta {
  display: inline-block;
  margin-top: 14px;
  font-size: 11.5px;
  color: var(--brand-600);
}

/* ---------------- 流程 ---------------- */
.flow {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 40px;
  align-items: center;
  padding-top: 92px;
}

.flow-copy p {
  margin-top: 14px;
  font-size: 14px;
  line-height: 1.9;
  color: var(--ink-500);
  max-width: 420px;
}

.ghost-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 20px;
  font-size: 13.5px;
  color: var(--brand-700);
}

.flow-steps {
  list-style: none;
  margin: 0;
  padding: 8px 0;
  position: relative;
}

.flow-steps::before {
  content: '';
  position: absolute;
  left: 23px;
  top: 30px;
  bottom: 30px;
  width: 2px;
  background: linear-gradient(180deg, var(--brand-300), var(--line));
}

.flow-steps li {
  position: relative;
  display: flex;
  gap: 20px;
  padding: 16px 0;
}

.flow-steps .index {
  width: 48px;
  height: 48px;
  flex: 0 0 auto;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 13px;
  font-weight: 700;
  color: var(--brand-700);
  background: var(--card);
  border: 1px solid var(--brand-200);
  box-shadow: var(--shadow-soft);
}

.flow-steps strong {
  display: block;
  font-size: 15px;
  color: var(--ink-800);
  padding-top: 6px;
}

.flow-steps p {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.75;
  color: var(--ink-500);
}

/* ---------------- CTA ---------------- */
.cta {
  padding-top: 84px;
}

.cta-inner {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  gap: 22px;
  padding: 34px 38px;
  border-radius: 24px;
  background:
    radial-gradient(500px 240px at 92% 10%, rgba(116, 201, 197, 0.3), transparent 70%),
    linear-gradient(120deg, var(--brand-600) 0%, var(--brand-500) 55%, #2fa39e 100%);
  color: #f0fffc;
  box-shadow: 0 30px 60px -34px rgb(var(--brand-deep-rgb) / 0.55);
}

.plane {
  width: 72px;
  height: 72px;
  border-radius: 22px;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.25);
  flex: 0 0 auto;
}

.cta h2 {
  color: #fff;
  font-size: 22px;
  margin-top: 0;
}

.cta p {
  margin-top: 8px;
  font-size: 13.5px;
  color: rgba(236, 255, 251, 0.82);
}

.cta-actions {
  margin-left: auto;
  display: flex;
  gap: 10px;
  align-items: center;
  flex: 0 0 auto;
}

.cta-actions .btn-grad {
  height: 44px;
  padding: 0 20px;
  border-radius: 12px;
  background: #fff;
  color: #114b49;
  box-shadow: none;
  font-weight: 600;
}

.cta-ghost {
  height: 44px;
  padding: 0 18px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.4);
  color: #f0fffc;
  display: inline-flex;
  align-items: center;
  font-size: 13.5px;
}

/* ---------------- 弹窗 ---------------- */
.file-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 14px;
  background: var(--bg-soft);
  margin-bottom: 18px;
}

.file-meta {
  flex: 1;
  min-width: 0;
}

.file-meta strong {
  display: block;
  font-size: 13.5px;
  color: var(--ink-800);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-meta span {
  font-size: 12px;
  color: var(--ink-400);
}

.file-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: -6px 0 16px;
}

.file-chip-name,
.file-chip-more {
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
  color: var(--ink-500);
  background: var(--bg-soft);
  border: 1px solid var(--line);
}

.file-chip-more {
  color: var(--brand-700);
  border-color: var(--brand-200);
  background: var(--brand-50);
}

.password-tip {
  margin-bottom: 12px;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--ink-500);
}

.preview-box {
  margin-top: 16px;
  padding: 8px;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: var(--bg-soft);
  max-height: 320px;
  overflow: auto;
  text-align: center;
}

.preview-box img {
  max-width: 100%;
  max-height: 300px;
  border-radius: 9px;
  object-fit: contain;
}

.preview-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 10px;
  font-size: 12.5px;
  color: var(--brand-700);
}

.settings-form :deep(.el-form-item) {
  margin-bottom: 14px;
}

.settings-form :deep(.el-form-item:last-child) {
  margin-bottom: 0;
}

.two-cols {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.progress-box {
  margin-top: 4px;
  padding: 14px;
  border-radius: 12px;
  background: var(--bg-soft);
}

.progress-head {
  display: flex;
  justify-content: space-between;
  font-size: 12.5px;
  color: var(--ink-500);
  margin-bottom: 8px;
}

.progress-head strong {
  color: var(--brand-700);
}

.progress-track {
  height: 6px;
  border-radius: 999px;
  background: rgb(var(--brand-rgb) / 0.14);
  overflow: hidden;
}

.progress-track i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: var(--grad-brand);
  transition: width 0.25s ease;
}

.progress-tip {
  margin-top: 8px;
  font-size: 11.5px;
  color: var(--ink-400);
}

.dialog-footer {
  display: flex;
  justify-content: center;
  gap: 10px;
}

.pickup-result .result-head {
  display: flex;
  gap: 14px;
  align-items: center;
}

.pickup-result h3 {
  font-size: 16px;
  word-break: break-all;
  color: var(--ink-900);
}

.pickup-result .result-head p {
  margin-top: 6px;
  font-size: 12.5px;
  color: var(--ink-500);
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.text-content {
  margin: 16px 0 0;
  padding: 16px;
  max-height: 320px;
  overflow: auto;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: var(--bg-soft);
  font-family: var(--el-font-family);
  font-size: 13px;
  line-height: 1.85;
  color: var(--ink-800);
  white-space: pre-wrap;
  word-break: break-word;
}

.download-box {
  margin-top: 20px;
  text-align: center;
}

.download-btn {
  width: 100%;
  height: 46px;
  border-radius: 12px;
  font-size: 14.5px;
}

.download-box p {
  margin-top: 10px;
  font-size: 11.5px;
  color: var(--ink-400);
}

.signature {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-top: 54px;
  color: var(--ink-400);
  font-size: 12.5px;
  letter-spacing: 0.4px;
}

.signature .el-icon {
  color: var(--brand-500);
  font-size: 14px;
}

.signature-line {
  width: min(150px, 16vw);
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--line-strong));
}

.signature-line:last-child {
  background: linear-gradient(90deg, var(--line-strong), transparent);
}

/* ---------------- 响应式 ---------------- */
@media (max-width: 1080px) {
  .file-showcase {
    width: 260px;
  }
  .pickup-form {
    flex-wrap: wrap;
  }
  .code-field {
    width: 240px;
  }
}

@media (max-width: 900px) {
  .hero {
    min-height: 420px;
  }
  .hero-inner {
    padding-top: 52px;
    padding-bottom: 110px;
  }
  .hero-bg {
    background-position: 70% 40%;
  }
  .card-wrap {
    margin-top: -80px;
  }
  .pane {
    flex-wrap: wrap;
    padding: 24px;
    gap: 18px;
  }
  .pane-icon {
    width: 62px;
    height: 62px;
    border-radius: 20px;
  }
  .file-showcase {
    width: 100%;
    min-height: 128px;
    order: 3;
  }
  .pickup-form {
    width: 100%;
  }
  .code-field {
    flex: 1;
    width: auto;
  }
  .strip {
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
  }
  .strip-item + .strip-item::before {
    display: none;
  }
  .band-grid {
    grid-template-columns: 1fr;
  }
  .flow {
    grid-template-columns: 1fr;
    gap: 22px;
  }
  .cta-inner {
    flex-direction: column;
    align-items: flex-start;
  }
  .cta-actions {
    margin-left: 0;
  }
}

@media (max-width: 560px) {
  .upload-actions {
    width: 100%;
    gap: 8px;
  }
  .upload-actions .upload-btn,
  .upload-actions .upload-secondary {
    flex: 1 1 40%;
    justify-content: center;
    padding: 0 12px;
    font-size: 13px;
  }
  .pane.upload {
    flex-direction: column;
    align-items: flex-start;
  }
  .pane.upload .pane-icon {
    width: 58px;
    height: 58px;
    border-radius: 18px;
  }
  .pane.upload .pane-body {
    width: 100%;
  }
  .drag-hint a {
    white-space: nowrap;
  }
  .badges {
    gap: 12px 16px;
    font-size: 13px;
  }
  .hero-actions {
    gap: 10px;
    margin-top: 24px;
  }
  .hero-primary,
  .hero-secondary {
    flex: 1;
    justify-content: center;
    padding: 0 16px;
  }
  .file-icons {
    gap: 7px;
  }
  .file-chip {
    width: 38px;
    height: 38px;
    font-size: 18px;
  }
  .two-cols {
    grid-template-columns: 1fr;
  }
  .strip-item {
    padding: 10px 6px;
  }
  .cta-inner {
    padding: 26px 22px;
  }
}

@keyframes heroDrift {
  from {
    transform: scale(1.02) translate3d(0, 0, 0);
  }
  to {
    transform: scale(1.06) translate3d(-10px, -6px, 0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .hero-bg,
  .auth-aurora {
    animation: none;
  }
  .transfer-card,
  .cap,
  .strip-item {
    transition: none;
  }
}
</style>
