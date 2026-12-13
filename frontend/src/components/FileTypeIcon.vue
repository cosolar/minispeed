<template>
  <span
    class="file-icon"
    :style="{ width: size + 'px', height: size + 'px', borderRadius: radius + 'px' }"
    :class="kind"
  >
    <el-icon :size="iconSize"><component :is="icon" /></el-icon>
  </span>
</template>

<script setup>
import { computed } from 'vue'
import { Document, Files, Headset, Picture, Tickets, VideoPlay } from '@element-plus/icons-vue'

const props = defineProps({
  kind: { type: String, default: 'file' },
  size: { type: Number, default: 38 }
})

const iconMap = {
  image: Picture,
  video: VideoPlay,
  audio: Headset,
  archive: Files,
  doc: Document,
  code: Tickets,
  file: Document
}

const icon = computed(() => iconMap[props.kind] || Document)
const radius = computed(() => Math.round(props.size * 0.28))
const iconSize = computed(() => Math.round(props.size * 0.5))
</script>

<style scoped>
.file-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  background: var(--brand-50);
  color: var(--brand-600);
}

.file-icon.image {
  background: rgba(56, 189, 248, 0.12);
  color: #0284c7;
}
.file-icon.video {
  background: rgba(139, 92, 246, 0.12);
  color: #7c3aed;
}
.file-icon.audio {
  background: rgba(244, 114, 182, 0.12);
  color: #db2777;
}
.file-icon.archive {
  background: rgba(249, 168, 37, 0.14);
  color: #d97706;
}
.file-icon.doc {
  background: rgba(59, 130, 246, 0.12);
  color: #2563eb;
}
.file-icon.code {
  background: rgba(34, 197, 94, 0.12);
  color: #16a34a;
}
</style>
