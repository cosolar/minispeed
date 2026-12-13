<p align="center">
  <img src="docs/assets/docs-logo.png" alt="MiniSpeed" width="340" />
</p>

<h1 align="center">极简快传 · MiniSpeed</h1>

<p align="center">
  <b>像取快递一样取文件。</b><br/>
  可自托管的文件与文本分享服务：不登录也能上传，拿到 6 位提取码，对方输入即可取件。
</p>

<p align="center">
  在线体验（国内访问）：<a href="https://speed.minims.cn/"><b>https://speed.minims.cn</b></a>
</p>

<p align="center">
  <a href="https://github.com/cosolar/minispeed"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-cosolar%2Fminispeed-181717?logo=github" /></a>
  <img alt="License" src="https://img.shields.io/badge/license-AGPL--3.0-1a8683" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" />
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-42b883?logo=vue.js&logoColor=white" />
  <img alt="Docker" src="https://img.shields.io/badge/docker-minimscn%2Fminispeed%3Alast-2496ED?logo=docker&logoColor=white" />
  <img alt="Docs" src="https://img.shields.io/badge/docs-%E4%B8%AD%E6%96%87-43b0ac" />
</p>

<p align="center">
  <img src="docs/assets/minispeed-cover.webp" alt="极简快传首页" width="100%" />
</p>

---

## ✨ 为什么是它

聊天工具会压缩画质，邮箱限制附件大小，网盘要求对方注册登录。极简快传只保留一个最直接的动作：**把文件放进柜子，把提取码交给对方**。

在存储与安全模型上，它比“能传就行”多走了几步：

| | |
| --- | --- |
| 🔐 **不存明文** | 文件写入磁盘前用 AES-256-GCM 分块加密，每个文件独立随机密钥，数据库只保存被主密钥包裹的密钥密文。 |
| ♻️ **不重复存** | 按 SHA-256 内容寻址，同内容只保留一份密文；再次上传直接秒传，生成新的提取码。 |
| 🕵️ **提取码不可反查** | 库里只有 HMAC 索引与加密密文，拖库也无法批量还原有效提取码。 |
| 💥 **取件即焚** | 到期或次数用尽后销毁密文；下载链接是 5 分钟短时效票据，不暴露真实路径。 |
| 🎨 **颜值在线** | 五套配色主题、深浅模式、毛玻璃质感、移动端适配，前后台都不像“内部工具”。 |

## 🚀 快速开始

准备 Docker 与 Docker Compose：

```bash
git clone https://github.com/cosolar/minispeed.git
cd minispeed

cp .env.example .env
# ⚠️ 必须修改 .env 中的 MINISPEED_SECRET_KEY 与 MINISPEED_ADMIN_PASSWORD

# 推荐：直接使用官方镜像，无需本地构建
docker compose pull
docker compose up -d
```

官方镜像：**`minimscn/minispeed:latest`**（始终指向最新发布版本，也可改用具体版本号固定升级节奏）。想从源码构建（改过代码或跟随最新提交）时改用 `docker compose up -d --build`。

| 入口 | 地址 |
| --- | --- |
| 🏠 前台门户 | <http://localhost:12306> |
| 🔑 登录（管理员也从这里进） | <http://localhost:12306/login> |
| 🛠️ 管理后台 | <http://localhost:12306/console/dashboard> |

> 💡 首次启动会自动创建管理员账号（`MINISPEED_ADMIN_USERNAME` / `MINISPEED_ADMIN_PASSWORD`），登录后请立即修改密码。
> 📦 `data/` 目录保存数据库、密文文件与自动生成的密钥，请务必纳入备份。
> 🐧 容器以非 root 用户（uid 10001）运行，Linux 首次挂载 `./data` 如提示权限错误：`sudo chown -R 10001:10001 data`。

需要 MySQL、Nginx 反代、手动部署或升级迁移，请看 **[安装部署](docs/guide/install.md)**。

## 🖼️ 界面预览

| 提取文件 | 管理后台 |
| --- | --- |
| ![取件弹窗](docs/screenshots/pickup.webp) | ![仪表盘](docs/screenshots/admin-dashboard.webp) |

| 传输记录 | 登录 |
| --- | --- |
| ![传输记录](docs/screenshots/admin-shares.webp) | ![登录](docs/screenshots/login.webp) |

| 个人中心 | 用户管理 |
| --- | --- |
| ![个人中心](docs/screenshots/account.webp) | ![用户管理](docs/screenshots/admin-users.webp) |

| 系统设置 | 分享详情 |
| --- | --- |
| ![系统设置](docs/screenshots/admin-settings.webp) | ![分享详情](docs/screenshots/admin-share-detail.webp) |

## 🧩 功能一览

### 👤 用户端

- 🗂️ 拖拽 / 点击上传，单文件默认上限 10 GB，按 4 MB 分片上传
- ⚡ 相同内容秒传，断点续传（24 小时内可续传同一文件）
- 🔢 6 位提取码（默认去掉易混淆字符）+ 取件链接 + 二维码
- ⏱️ 有效期与取件次数可配置，支持仅链接、密码保护等取件方式
- 📝 文本分享，取件后直接展示、一键复制
- 💥 发送者可在结果弹窗中「立即销毁」这次分享
- 📧 可选邮箱验证码注册 / 登录，个人中心可回看、复制、删除、恢复
- 🙍 自定义头像（自动压缩为 512px WebP）、五套主题、深浅模式、移动端适配

### 🛠️ 管理端

| 模块 | 能力 |
| --- | --- |
| 📊 仪表盘 | 总传输次数、总传输大小、服务可用性、活跃用户、流量趋势、最近记录、系统状态 |
| 📦 传输记录 | 提取码查看与复制、状态筛选、有效期延长、次数重置、删除、访问轨迹、批量操作 |
| 📝 文本管理 | 文本分享的检索、查看与清理 |
| 👥 用户管理 | 注册用户检索、启用 / 禁用、配额、重置密码、删除 |
| 🗃️ 文件管理 | 按文件名 / SHA-256 检索，引用数、明文与密文体积，强制删除 |
| 💾 存储空间 | 磁盘占用、配额、最大文件、待清理项、手动清理与清理日志 |
| 📈 访问统计 | 上传下载趋势、文件类型分布、热门分享 |
| 🛡️ 安全审计 | 上传、下载、取件、登录、账号操作、配置变更、清理的完整记录 |
| ⚙️ 系统设置 | 站点信息、门户外观、上传限制、分享策略、注册与 SMTP、爆破防护、存储配额、清理策略 |

### 🧱 工程能力

- 🧹 定时清理：过期分享、孤儿密文、超时上传分片、历史记录与审计日志
- 🚦 提取码爆破防护：按 IP 统计失败次数，超限锁定
- ⏳ 上传限流、全局上传口令、磁盘配额与使用率监控
- 🧬 内容去重与引用计数，删除记录不会误删仍在使用的密文
- 🧪 后端测试覆盖上传、秒传、取件、销毁、权限与加密落盘校验

## 🏗️ 技术栈

| 层 | 选型 |
| --- | --- |
| 🐍 后端 | FastAPI · SQLAlchemy 2 · APScheduler · PyJWT · Pillow |
| 🗄️ 数据库 | SQLite（默认，开箱即用）/ MySQL 8 |
| 🖥️ 前端 | Vue 3 · Vite · Element Plus · ECharts · Pinia |
| 🔏 加密 | AES-256-GCM 分块加密 · HKDF 密钥派生 · Fernet 密钥包裹 |
| 🐳 部署 | Docker 多阶段构建，官方镜像 `minimscn/minispeed:latest`，单容器同时提供 API 与前端静态资源 |

## 📚 文档

| 使用指南 | 开发指南 |
| --- | --- |
| [认识极简快传](docs/guide/README.md) | [开发指南总览](docs/develop/README.md) |
| [安装部署](docs/guide/install.md) | [架构与核心机制](docs/develop/architecture.md) |
| [上传与取件](docs/guide/upload.md) | [后端开发](docs/develop/backend.md) |
| [账号与个人中心](docs/guide/account.md) | [前端开发](docs/develop/frontend.md) |
| [管理后台](docs/guide/admin.md) | [API 参考](docs/develop/api.md) |
| [系统设置](docs/guide/settings.md) | [参与贡献](docs/develop/contributing.md) |
| [常见问题](docs/guide/faq.md) | [文档中心](docs/README.md) |

## ⚙️ 配置

常用环境变量（完整说明见 [系统设置](docs/guide/settings.md) 与 [.env.example](.env.example)）：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MINISPEED_SECRET_KEY` | 自动生成到 `data/.secret_key` | 派生 JWT、提取码 HMAC 与文件密钥的主密钥，**务必显式设置并备份** |
| `MINISPEED_ADMIN_USERNAME` | `admin` | 初始管理员用户名 |
| `MINISPEED_ADMIN_PASSWORD` | `ChangeMe123!` | 初始管理员密码 |
| `MINISPEED_DATABASE_URL` | `sqlite:///<数据目录>/minispeed.db` | SQLAlchemy 连接串，可指向 MySQL |
| `MINISPEED_DATA_DIR` | `backend/data` | 数据库、密文、头像与临时分片目录 |
| `MINISPEED_MAX_UPLOAD_MB` | `10240` | 单文件上限初始值（之后以后台设置为准） |
| `MINISPEED_CHUNK_MB` | `4` | 上传分片大小 |
| `MINISPEED_TOKEN_TTL_MINUTES` | `720` | 登录令牌有效期 |
| `MINISPEED_TICKET_TTL_SECONDS` | `300` | 下载票据有效期 |
| `MINISPEED_TRUST_PROXY` | `false` | 是否信任 `X-Forwarded-For`；仅在可信反向代理后开启 |
| `MINISPEED_FRONTEND_DIST` | `frontend/dist` | 由后端托管的前端构建目录 |
| `MINISPEED_GEOIP_DB` | `backend/app/assets/ip2region_v4.xdb` | 登录地解析用的 ip2region 离线库，缺失时登录记录只显示 IP |

站点级配置（站点信息、上传限制、分享策略、SMTP、主题、清理策略等）全部在后台「系统设置」中修改，保存即生效，无需重启。

## 🔐 安全模型

需要坦诚说明边界：**这是服务端加密，不是端到端加密**。

- 上传时分块加密，磁盘中只有密文；提取码、文本正文以密文形式入库。
- 前台密码只保存哈希；验证码只保存 HMAC 摘要，发送与登录都有频率限制。
- SMTP 密码使用服务端密钥加密后存储，接口只返回“是否已设置”，不回显明文。
- 文件名、大小、备注等元数据为明文，用于后台检索；敏感文件名请自行处理。
- 主密钥由 `MINISPEED_SECRET_KEY` 经 HKDF 派生。**拥有服务器权限与密钥的人理论上可以读取内容**。
- 数据库泄露不足以取件：提取码只有 HMAC 索引与密文，无法直接还原。
- 请务必使用 HTTPS；管理端令牌保存在浏览器 `localStorage`。
- 备份 `data/` 时请把密钥一起备份，丢失后密文无法恢复。

详见 [架构与核心机制](docs/develop/architecture.md)。

## 🗂️ 目录结构

```text
minispeed/
├── backend/
│   ├── app/
│   │   ├── api/            # public / user / admin 路由
│   │   ├── core/           # 配置、数据库、加密、JWT、限流
│   │   ├── services/       # 分享、存储、分片、清理、审计、调度、邮件
│   │   ├── main.py         # 应用入口与静态资源托管
│   │   ├── models.py
│   │   └── schemas.py
│   ├── tests/              # pytest：上传、鉴权、账号链路
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── views/          # 首页、帮助、特性、FAQ、登录、注册、个人中心
│   │   ├── admin/          # 布局、仪表盘、记录、文件、存储、统计、审计、设置
│   │   ├── components/     # 导航、Logo、结果卡、文件图标
│   │   ├── api/ stores/ utils/ styles/
│   └── public/             # 首屏背景与主题图片
├── docs/                   # 使用指南与开发指南
├── deploy/nginx.conf.example
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## 🗺️ Roadmap

- [ ] S3 / WebDAV 等对象存储后端
- [ ] 端到端加密（浏览器加密，服务端只存密文）
- [ ] 多管理员与只读审计角色
- [ ] HTTP Range 断点下载
- [ ] 英文界面与更多语言
- [ ] Webhook / 邮件通知

## 🤝 参与贡献

欢迎 Issue、文档修正与 PR。提交信息使用英文、一个提交只做一件事、不要擅自递增版本号，详见 [参与贡献](CONTRIBUTING.md) 与 [开发贡献指南](docs/develop/contributing.md)。

- 版本变更：[CHANGELOG.md](CHANGELOG.md)
- 安全问题：请按 [SECURITY.md](SECURITY.md) 私密报告，不要公开 Issue

本地开发速查：

```bash
# 后端
cd backend && python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
MINISPEED_SECRET_KEY=dev-secret MINISPEED_DEBUG=true uvicorn app.main:app --reload --port 8000

# 前端
cd frontend && npm install && npm run dev     # /api 已代理到 8000

# 测试
cd backend && pytest -q
```

## 💬 致谢

感谢这些开源项目，让 Minispeed 能保持简单与可靠：[FastAPI](https://fastapi.tiangolo.com/)、[Vue 3](https://vuejs.org/)、[Element Plus](https://element-plus.org/)、[ECharts](https://echarts.apache.org/)、[ip2region](https://github.com/lionsoul2014/ip2region)。

首页标题使用[站酷快乐体 ZCOOL KuaiLe](https://fonts.google.com/specimen/ZCOOL+KuaiLe)（SIL OFL 1.1），已按 unicode-range 切分为 93 个分片自托管于 `frontend/src/assets/fonts/zcool-kuaile/`，浏览器只会下载页面实际用到的分片。

如果这个项目对你有帮助，欢迎点一个 ⭐ Star。

## 📄 License

[AGPL-3.0](LICENSE)
