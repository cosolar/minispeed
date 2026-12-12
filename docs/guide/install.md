# 安装部署

推荐直接使用官方镜像 **`minimscn/minispeed:latest`** + Docker Compose 部署，单容器同时提供 API 与前端静态资源，无需在服务器上构建。也支持从源码构建、手动部署到已有 Python 环境。无论哪种方式，**请先准备好密钥与备份目录**。

---

## 部署前准备

| 项目 | 要求 |
| --- | --- |
| 系统 | Linux（推荐）/ macOS / Windows，x86_64 或 arm64 |
| Docker | 20.10+，含 Compose v2（`docker compose` 子命令） |
| 端口 | 默认 `12306`，可自行改映射 |
| 磁盘 | 按预期传输量预留；容器内数据目录 `/app/data` |
| 域名 / HTTPS | 生产环境强烈建议配置，管理端令牌保存在浏览器 |

> ⚠️ 首次启动会自动创建管理员账号，用户名与密码来自 `MINISPEED_ADMIN_USERNAME` / `MINISPEED_ADMIN_PASSWORD`。上线前请改成强密码，登录后立刻修改。

---

## 方式一：Docker Compose（推荐）

### 1. 获取代码并配置

```bash
git clone https://github.com/cosolar/minispeed.git
cd minispeed
cp .env.example .env
```

打开 `.env`，**至少修改这两项**：

```dotenv
MINISPEED_SECRET_KEY=<随机长字符串，生成后备份>
MINISPEED_ADMIN_PASSWORD=<强密码>
```

生成随机密钥：

```bash
# Linux / macOS
openssl rand -hex 32

# Windows PowerShell
-join ((1..64) | ForEach-Object { '{0:x}' -f (Get-Random -Max 16) })
```

> ⚠️ `MINISPEED_SECRET_KEY` 用于派生 JWT、提取码 HMAC 与文件主密钥。**更换后旧文件将无法解密**，务必与 `data/` 一起备份。

### 2. 启动（推荐：官方镜像）

镜像地址为 `minimscn/minispeed:latest`，`latest` 始终指向最新发布版本（同时也会发布 `x.y.z` 与 `x.y` 版本标签，想固定版本可用具体版本号）。仓库里的 `docker-compose.yml` 已经配置好，直接拉取启动即可：

```bash
docker compose pull
docker compose up -d
```

> 💡 生产环境建议记录当前镜像摘要，升级出问题时可以回滚：
> `docker inspect --format='{{index .RepoDigests 0}}' minimscn/minispeed:latest`

#### 不使用 Compose（纯 docker run）

```bash
docker pull minimscn/minispeed:latest

docker run -d --name minispeed --restart unless-stopped \
  -p 12306:12306 \
  -v "$(pwd)/data:/app/data" \
  --env-file .env \
  minimscn/minispeed:latest
```

#### 从源码构建（可选）

改过代码、或想跟随最新提交时，用构建代替拉取：

```bash
docker compose up -d --build
```

首次构建会编译前端并安装 Python 依赖，耗时较长，完成后同样得到 `minimscn/minispeed:latest` 镜像与 `minispeed` 容器。

### 3. 验证

```bash
docker compose ps                 # 状态应为 healthy
curl http://127.0.0.1:12306/api/v1/health
```

浏览器打开：

| 地址 | 用途 |
| --- | --- |
| `http://服务器IP:12306` | 前台门户 |
| `http://服务器IP:12306/login` | 登录（管理员也从这里登录） |
| `http://服务器IP:12306/console/dashboard` | 管理后台（需管理员身份） |

登录后顶部导航出现「后台管理」入口，说明管理员账号创建成功。

<p align="center">
  <img src="../screenshots/login.webp" alt="登录页" width="780" />
  <br />
  <sub>登录页：普通用户与管理员共用，登录后管理员多出「后台管理」入口</sub>
</p>

### 4. 数据目录权限

容器以非 root 用户（uid `10001`）运行。Linux 主机首次挂载 `./data` 若出现 `Permission denied`：

```bash
sudo chown -R 10001:10001 data
docker compose restart minispeed
```

### 5. 使用 MySQL 8

默认 SQLite 开箱即用；数据量大或需要独立备份时切到 MySQL。

在 `.env` 中设置：

```dotenv
MINISPEED_DATABASE_URL=mysql+pymysql://minispeed:你的密码@mysql:3306/minispeed?charset=utf8mb4
MYSQL_ROOT_PASSWORD=你的root密码
MYSQL_DATABASE=minispeed
MYSQL_USER=minispeed
MYSQL_PASSWORD=你的密码
```

启动时带上 `mysql` profile（镜像已在上一步拉取过，这里直接启动）：

```bash
docker compose --profile mysql up -d
```

MySQL 首次初始化需要几十秒。若应用先于数据库就绪而启动失败，重启一次应用容器：

```bash
docker compose restart minispeed
```

> 表结构会在启动时自动创建，并对已有库做轻量字段补齐（例如新增列），不需要手动执行 SQL。

---

## 方式二：手动部署

适合已有 Python 3.12 环境、希望用 systemd 托管、或者不想引入容器的场景。

### 1. 安装依赖

```bash
git clone https://github.com/cosolar/minispeed.git
cd minispeed

python3.12 -m venv .venv
source .venv/bin/activate           # Windows: .\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

### 2. 构建前端

```bash
cd frontend
npm ci
npm run build                       # 产物在 frontend/dist
cd ..
```

### 3. 配置环境变量

```bash
sudo mkdir -p /opt/minispeed-data
sudo tee /etc/minispeed.env > /dev/null <<'EOF'
MINISPEED_SECRET_KEY=请替换为随机长字符串
MINISPEED_ADMIN_USERNAME=admin
MINISPEED_ADMIN_PASSWORD=请替换为强密码
MINISPEED_DATA_DIR=/opt/minispeed-data
MINISPEED_FRONTEND_DIST=/opt/minispeed/frontend/dist
MINISPEED_TRUST_PROXY=true
TZ=Asia/Shanghai
EOF
```

### 4. systemd 托管

```ini
# /etc/systemd/system/minispeed.service
[Unit]
Description=MiniSpeed
After=network.target

[Service]
User=minispeed
WorkingDirectory=/opt/minispeed/backend
EnvironmentFile=/etc/minispeed.env
ExecStart=/opt/minispeed/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 12306
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now minispeed
sudo systemctl status minispeed
```

> `MINISPEED_FRONTEND_DIST` 必须指向 `frontend/dist`，否则后端只提供 API，访问首页会 404。

---

## 反向代理与 HTTPS

放在 Nginx 后面时，关键是**放开请求体限制**并保留真实 IP。示例配置见仓库 [deploy/nginx.conf.example](../../deploy/nginx.conf.example)。

```nginx
server {
    listen 80;
    server_name speed.example.com;

    client_max_body_size 0;          # 大文件分片上传，不限制单请求体
    client_body_timeout 3600s;
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;

    location / {
        proxy_pass http://127.0.0.1:12306;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_request_buffering off;
    }
}
```

同时：

1. 设置 `MINISPEED_TRUST_PROXY=true`，否则取到的都是代理 IP，限流会误伤。
2. **不要**把 `12306` 直接暴露到公网，否则客户端可伪造 `X-Forwarded-For` 绕过限流。
3. 用 certbot 或云厂商证书配置 HTTPS，管理端令牌与提取码都通过浏览器传输。

---

## 备份、升级与迁移

### 备份

需要备份的内容：

| 路径 | 内容 |
| --- | --- |
| `data/minispeed.db`（或 MySQL 数据库） | 分享记录、用户、设置、审计日志 |
| `data/blobs/` | 加密后的文件密文 |
| `data/.secret_key` 或 `MINISPEED_SECRET_KEY` | 解密所需主密钥 |
| `data/avatars/` | 用户上传的头像（WebP） |

```bash
docker compose stop minispeed
tar czf minispeed-backup-$(date +%F).tar.gz data/ .env
docker compose start minispeed
```

### 升级

镜像部署（推荐）——只拉新镜像并重建容器，不改数据：

```bash
docker compose pull
docker compose up -d
```

源码构建部署：

```bash
git pull
docker compose up -d --build
```

`data/` 与 `.env` 不需要改动；启动时会自动补齐新增字段。回滚时把 `image` 固定为上一个版本号或镜像摘要再 `docker compose up -d` 即可。

### 迁移到新服务器

1. 旧机备份 `data/` 与 `.env`；
2. 新机拉取 `docker-compose.yml` 与 `.env`，把 `data/` 放回原位置；
3. `sudo chown -R 10001:10001 data`；
4. `docker compose pull && docker compose up -d`。

> ⚠️ 迁移时如果只带走数据库和 `blobs/` 而丢了主密钥，所有密文都无法恢复。

---

## 部署检查清单

- [ ] `MINISPEED_SECRET_KEY` 已改并单独备份
- [ ] 管理员密码已改，登录后确认可进 `/console/dashboard`
- [ ] 已记录当前镜像 `minimscn/minispeed:latest` 的版本 / 摘要，便于回滚
- [ ] `data/` 已纳入定时备份
- [ ] HTTPS 已开启，`12306` 未直接暴露公网
- [ ] 反代场景已设置 `MINISPEED_TRUST_PROXY=true`
- [ ] 后台调好站点名称、单文件上限、有效期与清理策略

下一步：[上传与取件](upload.md) · [系统设置](settings.md) · [常见问题](faq.md)
