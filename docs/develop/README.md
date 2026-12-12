# 开发指南总览

面向想改代码、加功能、提 PR 的人。文档假定你熟悉 Python 3.12 与 Vue 3，不假定你读过全部源码。

阅读顺序建议：[架构与核心机制](architecture.md) → [后端开发](backend.md) → [前端开发](frontend.md) → [API 参考](api.md) → [参与贡献](contributing.md)。

---

## 技术栈

| 层 | 选型 |
| --- | --- |
| 后端 | FastAPI · SQLAlchemy 2（Mapped 声明式）· APScheduler · PyJWT · Pillow |
| 数据库 | SQLite（默认）/ MySQL 8 |
| 前端 | Vue 3（`<script setup>`）· Vite · Element Plus · Pinia · ECharts |
| 加密 | AES-256-GCM 分块 · HKDF 派生 · Fernet 包裹文件密钥 |
| 部署 | Docker 多阶段构建，单容器同时提供 API 与静态资源 |

## 本地环境

### 后端

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:MINISPEED_SECRET_KEY="dev-secret-change-me"
$env:MINISPEED_DEBUG="true"
uvicorn app.main:app --reload --port 8000
```

```bash
# macOS / Linux
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
MINISPEED_SECRET_KEY=dev-secret-change-me MINISPEED_DEBUG=true uvicorn app.main:app --reload --port 8000
```

开发模式（`MINISPEED_DEBUG=true`）下接口文档位于 `http://127.0.0.1:8000/api/docs`。

### 前端

```bash
cd frontend
npm install
npm run dev
```

Vite 已配置把 `/api` 代理到 `http://127.0.0.1:8000`，因此前端只需要开一个端口（默认 5173）。

### 构建与测试

```bash
cd frontend && npm run build     # 产物 frontend/dist，后端会自动托管
cd backend && pytest -q          # 后端测试
```

## 目录职责

```text
backend/app/
├── main.py          # 应用入口：中间件、路由挂载、启动初始化、静态资源托管
├── api/
│   ├── public.py    # 门户接口：站点信息、上传、取件、下载、头像文件
│   ├── user.py      # 前台账号：注册登录、个人资料、分享 / 取件记录、回收站
│   ├── admin.py     # 管理端：仪表盘、记录、文件、用户、存储、统计、审计、设置
│   └── deps.py      # 数据库会话、当前用户、管理员校验
├── core/            # 配置、数据库、加密、JWT、限流、运行时状态
├── services/        # 分享、存储、分片、清理、调度、审计、邮件
├── models.py        # ORM 模型
└── schemas.py       # Pydantic 请求 / 响应模型

frontend/src/
├── views/           # 门户页面：首页、登录、注册、个人中心、帮助、FAQ、关于
├── admin/           # 管理后台：布局、仪表盘、记录、文件、存储、统计、审计、设置
├── components/      # 通用组件：导航、Logo、文件类型图标等
├── layouts/         # 门户布局
├── api/             # axios 实例与接口封装
├── stores/          # Pinia：站点配置、用户、主题
├── styles/          # 全局样式与主题变量
└── utils/           # 格式化、上传编排等工具
```

## 调试技巧

- **接口 401 / 403**：前台与管理端令牌都存在 `localStorage`（`minispeed_user_token`、`minispeed_is_admin`）；管理端接口要求账号带 `is_admin`。
- **改了后端没生效**：本地 uvicorn 若没有 `--reload`，改代码后必须重启。
- **看加密后的目录**：`backend/data/blobs/xx/yy/<sha256>.mspd`，可以直接确认“磁盘上没有明文”。
- **跑单个测试**：`pytest -q tests/test_flow.py -k pickup`。
- **接口文档**：调试模式下的 `/api/docs` 可以直接试用接口。

## 测试覆盖

`backend/tests/` 主要覆盖：

| 文件 | 覆盖内容 |
| --- | --- |
| `test_flow.py` | 分片上传、秒传、取件、下载、次数用尽销毁、文本分享、管理员接口与权限校验、磁盘无明文 |
| `test_auth.py` | 邮箱验证码、注册、登录、改密、令牌校验 |
| `test_account.py` | 个人历史、回收站、账号设置、头像上传与移除 |

改动核心链路（加密、存储、取件、权限）时请补对应测试。

下一步：[架构与核心机制](architecture.md)
