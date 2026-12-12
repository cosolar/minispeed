import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
import { fileURLToPath, URL } from 'node:url'

const apiTarget = process.env.MINISPEED_API || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [
    vue(),
    // ElMessage / ElMessageBox 等函数式调用的自动引入与样式注入
    AutoImport({
      resolvers: [ElementPlusResolver()],
      dts: false
    }),
    // 模板里的 el-xxx 组件与 v-loading 指令按需引入
    Components({
      resolvers: [ElementPlusResolver({ importStyle: 'css', directives: true })],
      dirs: [],
      dts: false
    })
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: 'dist',
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['vue', 'vue-router', 'pinia', 'axios'],
          charts: ['echarts/core', 'echarts/charts', 'echarts/components', 'echarts/renderers']
        }
      }
    }
  }
})
