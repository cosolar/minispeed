# 前端开发

前端是 Vue 3 + Vite 的单页应用，同一套代码同时承载门户与管理后台。本页说明代码组织、主题系统与样式约定。

---

## 代码组织

| 目录 | 内容 |
| --- | --- |
| `views/` | 门户页面：`Home`、`Login`、`Register`、`Account`、`Help`、`Features`、`Faq`、`About` |
| `admin/` | 管理后台：`AdminLayout`、`Dashboard`、`Shares`、`Users`、`Files`、`Storage`、`Stats`、`Audit`、`Settings`、`About` |
| `components/` | `SiteHeader`、`SiteFooter`、`SiteLogo`、`AuthShell`、`PageHero`、`ShareResult`、`FileTypeIcon`、`Sparkline` |
| `layouts/` | `SiteLayout`（门户外壳） |
| `stores/` | `app.js`（主题 / 站点配置 / 深浅模式）、`user.js`（登录态与个人资料） |
| `api/index.js` | axios 实例 + 所有接口封装 |
| `utils/` | `format.js` 格式化、`zip.js` 本地打包下载、`tilt.js` 3D 倾斜交互 |
| `styles/main.css` | 全局样式、主题变量、深浅模式覆盖 |

约定：

- 统一使用 `<script setup>` + Composition API；
- 组件内样式写在 `<style scoped>`，颜色一律引用 CSS 变量，不写死色值；
- 接口调用只从 `@/api` 引入，不在组件里直接 `axios`；
- 交互提示统一用 `ElMessage`，确认类操作使用弹窗而非原生 `confirm`。

## 路由与权限

路由集中在 `router/index.js`：

- 门户路由挂在 `SiteLayout` 下；
- `/console/*` 挂在 `AdminLayout` 下，`meta.admin = true`；
- 全局守卫检查 `localStorage` 中的 `minispeed_user_token` 与 `minispeed_is_admin`，未满足时跳登录并带 `redirect`；
- 已登录访问 `/login`、`/register` 会直接进入个人中心。

> 前端守卫只是体验层，真正的权限校验在后端 `current_admin` 依赖里。

## 主题系统

### 两层主题

| 维度 | 存储键 | 作用 |
| --- | --- | --- |
| 深浅模式 | `minispeed_theme`（`light` / `dark`） | 给 `<html>` 加 `dark` 类 |
| 配色主题 | `minispeed_color_theme`（`teal` / `ocean` / `sunset` / `violet` / `sakura`） | 写入 `document.documentElement.dataset.theme` |

`stores/app.js` 负责应用与持久化；未手动选择时使用后台配置的默认主题。

### CSS 变量

主题变量定义在 `styles/main.css`：

```css
:root { --brand-500: …; --ink-900: …; --glass-bg: …; --hero-image: url('/hero-bg.webp'); }
html.dark { … }
html[data-theme="ocean"] { … }
html.dark[data-theme="ocean"] { … }
```

- 每套配色都有**浅色 + 深色两份变量**，新增主题时必须两套都写；
- 常用变量：`--brand-50/300/500/600/700`、`--brand-rgb`、`--grad-brand`、`--ink-*`、`--line`、`--card`、`--glass-*`、`--hero-image`；
- 毛玻璃参数（模糊 / 透明度 / 饱和度）由后台配置下发，运行时写入 CSS 变量，因此不要硬编码 `backdrop-filter` 数值。

## 站点配置

`/api/v1/site` 返回站点名称、上传限制、有效期选项、毛玻璃参数、主题与背景图等。`stores/app.js` 在应用启动时拉取并：

- 写入主题与背景图；
- 应用毛玻璃参数与内容宽度（固定宽度或 100%）；
- 监听 `storage` 事件，后台保存配置后其他标签页自动刷新。

## 页面结构约定

- 门户页面统一由 `SiteLayout` 提供头尾；页面内容包在内容宽度容器里，跟随后台「内容宽度」设置。
- 管理后台使用左侧分组导航 + 右侧内容区；侧边栏可收起（收起后仅图标），移动端切换为抽屉。
- 顶栏与身份卡的头像：有自定义头像时显示图片，否则用「默认配色」渐变 + 首字母。

## 依赖按需引入

- Element Plus 组件与 `ElMessage` / `ElMessageBox` 由 `unplugin-vue-components` + `unplugin-auto-import` 自动引入：模板直接写 `<el-xxx>`，脚本直接用 `ElMessage`，**不要**再写 `import { ElMessage } from 'element-plus'`，否则会绕过自动样式注入。
- 全局注册的图标在 `src/main.js` 的 `icons` 列表里；模板中新增图标要么加进该列表，要么在使用处显式 import。
- 图表统一从 `@/lib/echarts` 引入；需要新图表类型（如散点图）时，在 `src/lib/echarts.js` 里用 `echarts.use([...])` 注册，否则运行时会报 `Component series.xxx not exists`。
- 改动依赖或新增组件后先 `npm run build`，确认产物里没有缺失样式再提交。

## 样式细节

| 场景 | 约定 |
| --- | --- |
| 圆角 | 卡片 18–22px，按钮/胶囊 999px，图标块 12–14px |
| 阴影 | 使用低透明度、大范围柔和阴影，避免生硬黑边 |
| 图标按钮 | 统一尺寸（桌面 28–30px，移动端 26px），悬停有颜色与位移反馈 |
| 滚动条 | 细且透明，不干扰视觉 |
| 移动端 | 悬浮胶囊导航、紧凑间距；**不得影响桌面端样式** |
| 深浅模式 | 新增颜色必须同时验证两种模式 |

## 本地开发与联调

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173，/api 代理到 127.0.0.1:8000
# 后端在别的地址时：MINISPEED_API=http://127.0.0.1:8001 npm run dev
npm run build    # 产物 frontend/dist，由后端托管
```

- 后端未启动时页面会停留在加载态，先确认 8000 端口可用；
- 修改后端代码需要重启后端（本地未开 `--reload` 时）；
- 构建产物的资源名带 hash，更新后刷新页面即可，无需手动清缓存。

## 新增一个页面

1. 在 `views/`（或 `admin/`）新建 `.vue` 文件；
2. 在 `router/index.js` 注册路由并设置 `meta.title`；
3. 需要登录 / 管理员权限时加 `meta.user` 或 `meta.admin`；
4. 接口封装加到 `api/index.js`；
5. 页面样式使用主题变量，并检查深浅模式与移动端。

下一步：[API 参考](api.md) · [参与贡献](contributing.md)
