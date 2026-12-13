<template>
  <el-config-provider :locale="zhCn">
    <router-view />
  </el-config-provider>
</template>

<script setup>
import { computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import { useAppStore } from '@/stores/app'

const app = useAppStore()
const route = useRoute()
const siteName = computed(() => app.siteName)

/** 浏览器标题与描述跟随后台站点配置，避免换站点名后仍显示默认名称 */
function syncDocumentMeta() {
  document.title = route.meta.title ? `${route.meta.title} · ${siteName.value}` : siteName.value
  const description = app.site?.settings?.site_description
  const meta = document.querySelector('meta[name="description"]')
  if (description && meta) meta.setAttribute('content', description)
}

watch([() => route.meta.title, siteName], syncDocumentMeta, { immediate: true })
onMounted(() => app.bootstrap())
</script>
