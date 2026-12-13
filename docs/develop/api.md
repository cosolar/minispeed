# API 参考

所有接口以 `/api/v1` 为前缀，请求与响应均为 JSON（上传分片与头像上传除外）。开发模式下可在 `/api/docs` 打开 Swagger UI 直接试用。

---

## 约定

| 项目 | 说明 |
| --- | --- |
| 鉴权 | `Authorization: Bearer <token>`；前台与管理端使用同一套 JWT，管理端接口要求账号 `is_admin` |
| 错误体 | `{"detail": "中文错误信息"}` |
| 状态码 | `400` 参数错误 · `401` 未登录 · `403` 无权限 · `404` 不存在 · `413` 超出限制 · `429` 频率限制 · `507` 存储不足 |
| 时间 | 服务端返回 UTC 时间，前端按本地时区展示 |

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:12306/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin","password":"你的密码"}' | jq -r .access_token)
```

---

## 公开接口

### `GET /site`

站点公开配置与统计：站点名称、公告、单文件上限、有效期选项、是否允许文本 / 访客上传 / 注册、毛玻璃参数、主题与背景图等。

### `GET /health`

健康检查，返回 `{"status":"ok","version":"x.y.z"}`，容器健康检查用的就是它。

### `GET /avatar/{name}`

用户头像文件（WebP）。文件名为随机串，响应带长缓存头，可直接用于 `<img src>`。

### `POST /upload/init`

创建上传会话，命中已有内容时直接秒传。

```json
{
  "filename": "design.zip",
  "size": 104857600,
  "sha256": "可选，已知内容指纹可直接秒传",
  "expire_hours": 24,
  "max_downloads": 0,
  "password": "上传口令，站点开启时需要",
  "access_level": "code",
  "access_password": null,
  "note": "备注"
}
```

响应（普通上传）：

```json
{ "mode": "chunked", "upload_id": "…", "chunk_size": 4194304, "total_chunks": 25 }
```

响应（秒传）：

```json
{ "mode": "instant", "code": "A7K2M9", "expire_at": "…", "manage_token": "…" }
```

### `PUT /upload/{upload_id}/chunk/{index}`

请求体为**原始字节**（`application/octet-stream`），索引从 `0` 开始。重复上传同一分片是幂等的，可安全重试。

### `GET /upload/{upload_id}`

查询会话状态：已上传分片列表与进度，用于断点续传。

### `POST /upload/{upload_id}/complete`

合并分片、加密落盘、生成分享。

```json
{ "sha256": "可选，用于完整性校验", "note": "备注" }
```

响应包含 `code`、`expire_at`、`manage_token`（发送者销毁凭证，前端需妥善保存）。

### `POST /upload/text`

```json
{ "content": "要分享的文本", "expire_hours": 24, "max_downloads": 0, "access_level": "code" }
```

### `POST /pickup`

```json
{ "code": "A7K2M9", "password": "取件密码（如设置）", "link_key": "链接取件时的 key" }
```

文件分享返回元数据与 `ticket`；文本分享直接返回解密后的 `content`。取件会扣减次数，次数用尽即销毁。

### `GET /download/{ticket}`

流式解密下载，票据默认 5 分钟有效。响应为文件流，不暴露存储路径。

### `DELETE /share/{code}`

发送者凭上传时下发的 `X-Manage-Token` 请求头提前销毁分享。

---

## 前台账号

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/auth/email/code` | 发送注册 / 换绑验证码 `{email}` |
| `POST` | `/auth/register` | 验证码注册 `{email, code, password, nickname?}`，返回令牌 |
| `POST` | `/auth/login` | 登录 `{email(邮箱或用户名), password}`；连续失败后 `detail` 会带 `email_login_required` |
| `POST` | `/auth/login/email/code` | 发送登录 / 找回密码验证码 `{account}` |
| `POST` | `/auth/login/email` | 邮箱验证码登录 `{account, code}`，返回令牌与一次性 `password_reset_ticket` |
| `GET` | `/auth/me` | 当前账号资料 |
| `POST` | `/auth/password` | 修改密码 `{old_password, new_password}` |
| `POST` | `/auth/password/reset` | 凭登录返回的 `ticket` 免原密码重置 `{ticket, new_password}` |
| `POST` | `/auth/password/forgot` | 忘记密码 `{account, code, new_password}`，验证码通过直接重设 |

### 个人中心

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/user/profile` | 资料与统计 |
| `PATCH` | `/user/profile` | `{nickname?, avatar_color?}`，配色取 `teal/ocean/sunset/violet/sakura` |
| `POST` | `/user/avatar` | `multipart/form-data`，字段名 `file`，≤8 MB，服务端转 512px WebP |
| `DELETE` | `/user/avatar` | 移除头像，恢复默认配色头像 |
| `GET` | `/user/shares` | 我的分享，支持 `page`、`size`、`state`（`active/deleted/…`） |
| `PATCH` | `/user/shares/{id}` | 修改 `expire_hours`、`max_downloads`、`access_level`、`note` |
| `POST` | `/user/shares/{id}/code` | 重新生成提取码 |
| `POST` | `/user/shares/{id}/destroy` | 立即销毁 |
| `DELETE` | `/user/shares/{id}` | 移入回收站 |
| `POST` | `/user/shares/{id}/restore` | 从回收站恢复 |
| `DELETE` | `/user/shares/{id}/purge` | 彻底删除 |
| `POST` | `/user/shares/batch` | `{ids, action}`，`action` 为 `delete/restore/purge/destroy` |
| `GET` | `/user/shares/{id}/pickups` | 某条分享的取件轨迹 |
| `GET` | `/user/pickups` | 我的取件记录；`DELETE /user/pickups/{id}` 删除记录 |
| `GET` | `/user/logins` | 最近登录记录 |
| `GET` | `/user/stats` | 个人中心四项统计 |
| `POST` | `/user/email/code` | 换绑邮箱验证码 |
| `PATCH` | `/user/email` | 换绑邮箱 `{email, code}` |

---

## 管理端

登录：`POST /admin/auth/login`，请求 `{username, password}`；`GET /admin/auth/me` 获取当前管理员。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/admin/dashboard` | 仪表盘聚合数据 |
| `GET` | `/admin/shares` | 全站分享，支持提取码 / 文件名 / 状态 / 时间筛选与分页 |
| `GET` | `/admin/shares/{id}` | 分享详情与访问轨迹 |
| `POST` | `/admin/shares/{id}/extend` | 延长有效期 `{hours}` |
| `POST` | `/admin/shares/{id}/reset-downloads` | 重置已用次数 |
| `DELETE` | `/admin/shares/{id}` | 删除分享 |
| `POST` | `/admin/shares/batch` | `{ids, action}`，`action` 为 `delete/destroy/expire` |
| `GET` | `/admin/files` | 密文列表，含 SHA-256、引用数、明文 / 密文体积 |
| `DELETE` | `/admin/files/{blob_id}` | 删除密文 `{force}` |
| `GET` `PUT` | `/admin/settings` | 读取 / 更新系统设置（敏感字段只返回“是否已设置”） |
| `POST` | `/admin/settings/smtp/test` | 发送测试邮件 `{to}` |
| `GET` | `/admin/users` | 用户列表与检索 |
| `POST` | `/admin/users/{id}/quota` | 设置配额 `{quota_mb}` |
| `POST` | `/admin/users/{id}/status` | 启用 / 禁用 `{status}` |
| `POST` | `/admin/users/{id}/password` | 重置密码 `{new_password}` |
| `DELETE` | `/admin/users/{id}` | 删除用户（历史分享转匿名） |
| `GET` | `/admin/stats/overview` | 上传 / 下载趋势 |
| `GET` | `/admin/stats/types` | 文件类型分布 |
| `GET` | `/admin/stats/top` | 热门分享 |
| `GET` | `/admin/audit` | 审计日志，支持事件类型与时间筛选 |
| `GET` | `/admin/storage` | 磁盘占用、配额、待清理项 |
| `POST` | `/admin/cleanup/run` | 立即执行清理 |
| `GET` | `/admin/cleanup/logs` | 清理日志 |
| `GET` | `/admin/system` | 版本、数据库、运行时状态 |
| `GET` | `/admin/upload-sessions/clean` | 清理超时上传会话 |

---

## 完整上传示例

```bash
# 1. 初始化
curl -s -X POST http://127.0.0.1:12306/api/v1/upload/init \
  -H 'Content-Type: application/json' \
  -d '{"filename":"a.bin","size":10485760,"expire_hours":24}'

# 2. 上传分片（index 从 0 开始）
curl -s -X PUT http://127.0.0.1:12306/api/v1/upload/$UPLOAD_ID/chunk/0 \
  -H 'Content-Type: application/octet-stream' \
  --data-binary @chunk0.bin

# 3. 完成
curl -s -X POST http://127.0.0.1:12306/api/v1/upload/$UPLOAD_ID/complete \
  -H 'Content-Type: application/json' -d '{}'

# 4. 取件
curl -s -X POST http://127.0.0.1:12306/api/v1/pickup \
  -H 'Content-Type: application/json' -d '{"code":"A7K2M9"}'

# 5. 下载
curl -OJ http://127.0.0.1:12306/api/v1/download/$TICKET
```

下一步：[参与贡献](contributing.md) · [架构与核心机制](architecture.md)
