# 架构与核心机制

本文说明一次上传 / 取件在代码里到底发生了什么，以及加密、去重、清理、限流这几个关键机制的实现方式。

---

## 整体结构

```text
浏览器 (Vue 3 SPA)
   │  /api/v1/*
   ▼
FastAPI 应用
   ├── 中间件：CORS、GZip、安全响应头
   ├── public 路由  → 上传会话 / 取件 / 下载 / 站点信息
   ├── auth 路由    → 注册、登录、令牌
   ├── user 路由    → 个人中心（需登录）
   └── admin 路由   → 管理后台（需管理员）
          │
          ├── services/share.py     分享生命周期
          ├── services/storage.py   密文落盘、引用计数
          ├── services/uploads.py   分片会话
          ├── services/cleanup.py   过期与孤儿清理
          ├── services/scheduler.py APScheduler 定时任务
          ├── services/audit.py     审计日志
          └── services/mailer.py    SMTP
          │
          ├── SQLite / MySQL      记录与设置
          └── data/blobs/         加密密文
```

启动流程（`app/main.py` lifespan）：

1. `ensure_dirs()` 创建 `data/`、`data/blobs/`、`data/tmp/`、`data/avatars/`；
2. `init_db()` 建表，并给已有表补齐新增列（轻量迁移）；
3. 若无管理员账号，则按环境变量创建（或把同名门户账号标记为管理员）；
4. 启动 APScheduler，按「清理间隔」周期执行清理任务。

## 加密与存储模型

### 分块加密

- 算法：**AES-256-GCM**，每块 **1 MB**；
- 每个块使用独立 nonce，并把它与块序号拼成 AAD，防止块被重排或拼接；
- 解密时校验 GCM tag，任何篡改都会抛 `DecryptError`，下载直接中断。

### 密钥层级

```text
MINISPEED_SECRET_KEY
   │ HKDF
   ├── JWT 签名密钥
   ├── 提取码 HMAC 索引密钥
   └── 文件密钥包裹密钥（Fernet）
             │ 包裹
             ▼
        每个文件独立随机密钥（file_key + file_nonce）
```

数据库里保存的是**被包裹后的文件密钥**，没有主密钥无法解包。因此：

- 主密钥泄露 = 全部文件泄露；
- 主密钥丢失 = 全部文件不可解密（备份时务必一起备份）。

### 内容寻址与引用计数

- 上传完成后计算明文 SHA-256，密文落盘路径为 `data/blobs/<sha[:2]>/<sha[2:4]>/<sha>.mspd`；
- 相同内容只存一份，新的分享只是新增一条记录并 `ref_count + 1`；
- 分享被销毁 / 过期 / 删除时 `ref_count - 1`，归零后由清理任务删除密文文件；
- 秒传就是在 `upload/init` 阶段命中已有 SHA-256，直接创建分享并返回提取码。

### 提取码

- 6 位，默认字母数字（去掉易混淆字符），可切换纯数字；
- 数据库只存两样东西：**HMAC 索引**（用于查询）与**加密后的提取码密文**（用于后台查看）；
- 因此拖库无法批量还原有效提取码。

## 上传链路

```text
POST /api/v1/upload/init     校验口令 / 扩展名 / 大小 / 频率 / 配额 / 磁盘
    ├── 命中 SHA-256 → 直接创建分享（秒传），返回 code
    └── 未命中 → 返回 upload_id、chunk_size、total_chunks
PUT  /api/v1/upload/{id}/chunk/{index}   原始字节写入 data/tmp/<upload_id>/
POST /api/v1/upload/{id}/complete        合并 → 加密落盘 → 建 Blob → 建 Share
```

要点：

- 分片按 `MINISPEED_CHUNK_MB`（默认 4 MB）；
- 上传会话默认 24 小时过期，超时由清理任务回收；
- 重复分片可幂等重传，便于断点续传；
- `complete` 阶段计算 SHA-256 并写入密文，事务失败不会留下半成品引用。

## 取件与下载链路

```text
POST /api/v1/pickup
    ├── HMAC 索引查分享 → 校验状态 / 有效期 / 剩余次数
    ├── 扣减次数（用尽则置为已取完并触发销毁）
    └── 签发 5 分钟下载票据（JWT），返回文件元数据或文本内容

GET /api/v1/download/{ticket}
    └── 校验票据 → 流式解密（StreamingResponse）→ 下载
```

- 下载不暴露真实路径，票据过期需重新取件；
- 文本分享取件直接返回解密后的正文，不产生下载票据；
- 访问轨迹（取件次数、IP、时间）写入记录，供后台查看。

## 清理机制

定时任务（默认 30 分钟）处理：

| 对象 | 条件 |
| --- | --- |
| 分享 | 超过有效期 / 次数用尽 / 回收站到期 |
| 密文 | `ref_count = 0` 的孤儿 blob |
| 上传会话 | 超过 `UPLOAD_SESSION_TTL_HOURS` 的分片目录 |
| 记录 | 超过「记录保留天数」的历史 |
| 审计 | 超过「审计保留天数」的日志 |

后台「存储空间 → 手动清理」与 `/api/v1/admin/cleanup/run` 可立即触发一次。

## 限流与防护

| 防护 | 实现 |
| --- | --- |
| 上传频率 | 内存计数器，按 `upload:{ip}` 每小时计数 |
| 取件爆破 | 按 IP 统计连续失败，超阈值锁定若干分钟 |
| 注册 / 验证码 | 邮箱 + IP 双重频率限制 |
| 上传口令 | 数据库存 bcrypt 哈希，校验通过才允许初始化 |
| 磁盘保护 | 配额与磁盘余量检查，不足直接 507 |
| 上传会话 | 目录隔离 + 过期回收，避免临时文件堆积 |

> 限流计数在进程内存中，因此当前架构**不支持多副本**。横向扩展需要改造为 Redis + 对象存储。

## 前端渲染与主题

- 站点配置由 `/api/v1/site` 下发，Pinia `site` store 统一维护；后台保存后通过 `localStorage` 事件通知其他标签页刷新；
- 主题以 CSS 变量实现（`--brand-*`、`--ink-*`、`--glass-*`、`--hero-image` 等），挂在 `html[data-theme]` 上；
- 深浅模式通过 `html.dark` 覆盖同一批变量；
- 字体使用本地子集，断网环境也能正常显示。

下一步：[后端开发](backend.md) · [前端开发](frontend.md)
