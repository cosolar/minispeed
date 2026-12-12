<template>
  <el-dialog
    :model-value="modelValue"
    width="470px"
    :close-on-click-modal="false"
    align-center
    class="result-dialog"
    @update:model-value="(value) => emit('update:modelValue', value)"
  >
    <div class="result">
      <div class="success-ring">
        <el-icon><Select /></el-icon>
      </div>
      <h3>{{ share?.kind === 'text' ? '文本已存入快递柜' : '文件已存入快递柜' }}</h3>
      <p class="hint">把提取码发给对方，即可在首页取件</p>

      <div class="code-box">
        <span class="code">{{ share?.code }}</span>
        <button class="copy-btn" type="button" @click="copy(share?.code)">
          <el-icon><CopyDocument /></el-icon>
          复制
        </button>
      </div>

      <div class="meta">
        <span>{{ share?.kind === 'text' ? '文本分享' : share?.filename }}</span>
        <span class="dot">·</span>
        <span>{{ formatBytes(share?.size) }}</span>
        <span class="dot">·</span>
        <span>{{ expiryText }}</span>
        <span class="dot">·</span>
        <span>{{ accessText }}</span>
      </div>

      <div class="qr-wrap">
        <qrcode-vue :value="link" :size="132" level="M" :margin="1" />
        <div class="qr-side">
          <strong>扫码取件</strong>
          <p>也可以复制下方链接，在浏览器中打开。</p>
          <div class="link-row">
            <input :value="link" readonly />
            <button type="button" @click="copy(link)">复制</button>
          </div>
        </div>
      </div>

      <div class="footer-actions">
        <el-button text type="danger" size="small" @click="destroy">立即销毁</el-button>
        <div class="right">
          <el-button @click="emit('update:modelValue', false)">完成</el-button>
          <el-button type="primary" @click="again">继续分享</el-button>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script setup>
import { computed } from 'vue'
import QrcodeVue from 'qrcode.vue'
import { deleteShare } from '@/api'
import { formatBytes, remaining } from '@/utils/format'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  share: { type: Object, default: null }
})
const emit = defineEmits(['update:modelValue', 'again', 'destroyed'])

const link = computed(() => {
  const share = props.share
  if (!share?.code) return ''
  const base = `${window.location.origin}/p/${share.code}`
  return share.access_level === 'link' && share.link_key
    ? `${base}?k=${encodeURIComponent(share.link_key)}`
    : base
})
const accessText = computed(() => {
  const level = props.share?.access_level
  if (level === 'link') return '仅链接可访问'
  if (level === 'password') return '需要访问密码'
  return '提取码取件'
})
const expiryText = computed(() => {
  if (!props.share) return ''
  return props.share.expire_at ? remaining(props.share.expire_at) : '永久有效'
})

async function copy(text) {
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制')
  } catch {
    const input = document.createElement('textarea')
    input.value = text
    document.body.appendChild(input)
    input.select()
    document.execCommand('copy')
    document.body.removeChild(input)
    ElMessage.success('已复制')
  }
}

async function destroy() {
  try {
    await ElMessageBox.confirm('销毁后提取码立即失效，且无法恢复。', '确认销毁这次分享？', {
      confirmButtonText: '销毁',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await deleteShare(props.share.code, props.share.manage_token)
    ElMessage.success('已销毁')
    emit('update:modelValue', false)
    emit('destroyed')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function again() {
  emit('update:modelValue', false)
  emit('again')
}
</script>

<style scoped>
.result {
  text-align: center;
  padding: 4px 10px 6px;
}

.success-ring {
  width: 58px;
  height: 58px;
  margin: 0 auto 12px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 26px;
  background: var(--grad-brand);
  box-shadow: 0 16px 30px -16px rgba(19, 107, 105, 0.8);
}

h3 {
  font-size: 19px;
  color: var(--ink-900);
}

.hint {
  margin-top: 6px;
  font-size: 13px;
  color: var(--ink-500);
}

.code-box {
  margin: 18px auto 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  padding: 14px 18px;
  border-radius: 16px;
  background: var(--grad-brand-soft);
  border: 1px dashed rgb(var(--brand-rgb) / 0.45);
}

.code {
  font-family: 'DIN Alternate', 'SFMono-Regular', Consolas, monospace;
  font-size: 34px;
  font-weight: 800;
  letter-spacing: 8px;
  color: var(--brand-700);
  padding-left: 8px;
}

.copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: none;
  background: var(--card);
  border-radius: 9px;
  padding: 8px 12px;
  font-size: 12.5px;
  color: var(--brand-700);
  cursor: pointer;
  box-shadow: var(--shadow-soft);
}

.meta {
  display: flex;
  justify-content: center;
  gap: 6px;
  flex-wrap: wrap;
  font-size: 12.5px;
  color: var(--ink-500);
  margin-bottom: 18px;
}

.qr-wrap {
  display: flex;
  gap: 16px;
  align-items: center;
  text-align: left;
  padding: 14px;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: var(--card);
}

.qr-side {
  flex: 1;
  min-width: 0;
}

.qr-side strong {
  font-size: 13.5px;
  color: var(--ink-800);
}

.qr-side p {
  font-size: 12px;
  color: var(--ink-400);
  margin: 4px 0 10px;
  line-height: 1.6;
}

.link-row {
  display: flex;
  align-items: center;
  border: 1px solid var(--line);
  border-radius: 9px;
  overflow: hidden;
  background: var(--bg-soft);
}

.link-row input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  padding: 7px 9px;
  font-size: 11.5px;
  color: var(--ink-500);
  outline: none;
}

.link-row button {
  border: 0;
  background: transparent;
  color: var(--brand-600);
  font-size: 12px;
  padding: 0 10px;
  cursor: pointer;
  height: 30px;
}

.footer-actions {
  margin-top: 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.footer-actions .right {
  display: flex;
  gap: 8px;
}
</style>
