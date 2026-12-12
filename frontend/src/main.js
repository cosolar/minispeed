import { createApp } from 'vue'
import { createPinia } from 'pinia'
import {
  ArrowDown, ArrowRight, Bell, Bottom, Box, Brush, Camera, Check, CircleCheck, CircleClose,
  Clock, Close, Coin, CopyDocument, Cpu, Delete, Document, Download, EditPen, Expand, Files,
  Fold, FolderOpened, Lightning, Link, Location, Lock, Medal, Menu, Message, Monitor, Moon,
  MoreFilled, Picture, Promotion, Reading, RefreshRight, Right, Select, Setting, Star, Sunny,
  SwitchButton, Timer, Top, TrendCharts, Upload, UploadFilled, User, UserFilled, VideoCamera,
  Warning
} from '@element-plus/icons-vue'
import 'element-plus/theme-chalk/dark/css-vars.css'
import './styles/main.css'
import App from './App.vue'
import router from './router'

const icons = {
  ArrowDown, ArrowRight, Bell, Bottom, Box, Brush, Camera, Check, CircleCheck, CircleClose,
  Clock, Close, Coin, CopyDocument, Cpu, Delete, Document, Download, EditPen, Expand, Files,
  Fold, FolderOpened, Lightning, Link, Location, Lock, Medal, Menu, Message, Monitor, Moon,
  MoreFilled, Picture, Promotion, Reading, RefreshRight, Right, Select, Setting, Star, Sunny,
  SwitchButton, Timer, Top, TrendCharts, Upload, UploadFilled, User, UserFilled, VideoCamera,
  Warning
}

const app = createApp(App)
// 模板里直接用到的图标需在此注册（或在使用处显式 import）
for (const [name, icon] of Object.entries(icons)) {
  app.component(name, icon)
}
app.use(createPinia())
app.use(router)
app.mount('#app')
