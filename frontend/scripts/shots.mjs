/**
 * 生成文档截图：npm run shots
 *
 * 前置：本地后端已启动（默认 http://127.0.0.1:8000），并已执行 `npm run build` 或处于 dev 模式。
 * 可用环境变量：
 *   MINISPEED_BASE_URL        站点地址，默认 http://127.0.0.1:8000
 *   MINISPEED_ADMIN_USERNAME  管理员账号，默认 admin
 *   MINISPEED_ADMIN_PASSWORD  管理员密码，默认 AdminDemo123!
 *   BROWSER_PATH              Chrome / Edge 可执行文件路径（默认自动探测）
 *
 * 输出为 .shots/*.png（已在 .gitignore 中）。需要 WebP 时可用 Pillow 转换：
 *   python -c "from PIL import Image; Image.open('.shots/home.png').convert('RGB').save('docs/screenshots/home.webp', 'WEBP', quality=84, method=6)"
 */
import { chromium } from 'playwright-core'
import { existsSync, mkdirSync } from 'node:fs'
import path from 'node:path'

const BASE = (process.env.MINISPEED_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
const ADMIN_USERNAME = process.env.MINISPEED_ADMIN_USERNAME || 'admin'
const ADMIN_PASSWORD = process.env.MINISPEED_ADMIN_PASSWORD || 'AdminDemo123!'
const OUT = path.resolve(process.cwd(), '..', '.shots')
mkdirSync(OUT, { recursive: true })

const CANDIDATES = [
  process.env.BROWSER_PATH,
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
].filter(Boolean)
const executablePath = CANDIDATES.find((item) => existsSync(item))
if (!executablePath) {
  throw new Error('未找到 Chrome / Edge，请用 BROWSER_PATH 指定浏览器可执行文件')
}

async function api(pathname, options = {}, token) {
  const response = await fetch(`${BASE}/api/v1${pathname}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  })
  const text = await response.text()
  if (!response.ok) throw new Error(`${pathname} -> ${response.status} ${text}`)
  return text ? JSON.parse(text) : null
}

// 1. 造一些演示数据：文本分享 + 文件分享 + 取件记录
const login = await api('/auth/login', {
  method: 'POST',
  body: JSON.stringify({ email: ADMIN_USERNAME, password: ADMIN_PASSWORD })
})
const token = login.access_token

const texts = [
  'Nginx 反向代理关键配置：\nclient_max_body_size 0;\nproxy_request_buffering off;',
  '数据库备份命令：\ndocker compose exec -T minispeed python -c "import shutil; shutil.copy(\'/app/data/minispeed.db\', \'/app/data/backup.db\')"',
  '一键查看日志：docker compose logs -f --tail=200 minispeed'
]
for (const content of texts) {
  const result = await api('/upload/text', {
    method: 'POST',
    body: JSON.stringify({ content, expire_hours: 24 })
  }, token)
  await api('/pickup', { method: 'POST', body: JSON.stringify({ code: result.share.code }) }, token)
}

const payload = Buffer.alloc(3 * 1024 * 1024, 7)
const init = await api('/upload/init', {
  method: 'POST',
  body: JSON.stringify({ filename: '项目演示素材.zip', size: payload.length, expire_hours: 168, note: '设计稿与演示视频' })
}, token)
let fileCode = init.code
if (!init.instant) {
  await fetch(`${BASE}/api/v1/upload/${init.upload_id}/chunk/0`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: payload
  })
  const done = await api(`/upload/${init.upload_id}/complete`, { method: 'POST', body: '{}' }, token)
  fileCode = done.share.code
}
for (let index = 0; index < 2; index += 1) {
  await api('/pickup', { method: 'POST', body: JSON.stringify({ code: fileCode }) }, token)
}

// 2. 逐页截图
const browser = await chromium.launch({ executablePath, headless: true })
const page = await browser.newPage({ viewport: { width: 1360, height: 900 }, deviceScaleFactor: 1 })
const errors = []
page.on('pageerror', (error) => errors.push('PAGEERROR ' + error.message))

async function shot(name, route, wait = 1200) {
  await page.goto(BASE + route, { waitUntil: 'networkidle' })
  await page.waitForTimeout(wait)
  await page.screenshot({ path: path.join(OUT, `${name}.png`) })
  console.log('shot', name)
}

await shot('home', '/', 1500)
await shot('login', '/login', 800)
await shot('pickup', `/p/${fileCode}`, 1500)

// 登录态：前台与后台共用同一套令牌
await page.goto(BASE + '/login', { waitUntil: 'domcontentloaded' })
await page.evaluate((value) => {
  localStorage.setItem('minispeed_user_token', value)
  localStorage.setItem('minispeed_is_admin', '1')
}, token)

for (const [name, tab] of [
  ['account', 'shares'],
  ['account-pickups', 'pickups'],
  ['account-settings', 'settings'],
  ['account-recycle', 'recycle']
]) {
  await shot(name, `/account?tab=${tab}`, 1100)
}

for (const [name, route, wait] of [
  ['admin-dashboard', '/console/dashboard', 1600],
  ['admin-shares', '/console/shares', 1300],
  ['admin-texts', '/console/texts', 1300],
  ['admin-users', '/console/users', 1200],
  ['admin-files', '/console/files', 1200],
  ['admin-storage', '/console/storage', 1200],
  ['admin-stats', '/console/stats', 1500],
  ['admin-audit', '/console/audit', 1200],
  ['admin-settings', '/console/settings', 1500]
]) {
  await shot(name, route, wait)
}

await browser.close()
console.log('截图完成：', OUT)
console.log('页面报错：', errors.length ? errors : '无')
