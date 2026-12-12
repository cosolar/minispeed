<template>
  <SiteHeader />
  <main class="site-main">
    <router-view v-slot="{ Component }">
      <component :is="Component" />
    </router-view>
  </main>
  <SiteFooter />
</template>

<script setup>
import SiteFooter from '@/components/SiteFooter.vue'
import SiteHeader from '@/components/SiteHeader.vue'
</script>

<style scoped>
.site-main {
  min-height: calc(100vh - 70px - 220px);
}
</style>
