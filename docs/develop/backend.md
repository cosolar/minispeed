# 后端开发

后端是一个按“路由 → 服务 → 模型”分层的 FastAPI 应用。本页讲清楚代码约定，以及新增一个接口需要动哪些文件。

---

## 分层约定

| 层 | 位置 | 职责 |
| --- | --- | --- |
| 路由 | `app/api/*.py` | 参数校验、权限校验、组织响应；尽量不写复杂业务 |
| 服务 | `app/services/*.py` | 分享生命周期、存储、分片、清理、审计、邮件等可复用逻辑 |
| 核心 | `app/core/*.py` | 配置、数据库会话、加密、JWT、限流、运行时状态 |
| 模型 | `app/models.py` | SQLAlchemy 2.0 `Mapped` 声明式模型 |
| 协议 | `app/schemas.py` | Pydantic 请求体 / 响应体 |

约定：

- 所有路由函数使用类型标注，返回 dict 或 Pydantic 模型；
- 数据库会话统一用 `Depends(get_db)`，不要在路由里自己 `SessionLocal()`（后台线程 / 定时任务除外）；
- 敏感字段（口令哈希、SMTP 密码、提取码密文）绝不出现在响应里，参考 `admin_view()` 与 `SENSITIVE_KEYS`；
- 面向用户的错误信息用中文，并通过 `HTTPException(status_code, "……")` 抛出。

## 路由与鉴权

| 前缀 | 文件 | 鉴权 |
| --- | --- | --- |
| `/api/v1` | `public.py` | 无（上传 / 取件按策略校验口令与限流） |
| `/api/v1/auth` | `user.py` | 注册登录相关，部分无需登录 |
| `/api/v1/user` | `user.py` | `Depends(current_user)` |
| `/api/v1/admin/auth` | `admin.py` | 管理员登录 |
| `/api/v1/admin` | `admin.py` | `Depends(current_admin)` |

管理员与普通用户是同一张 `portal_user` 表，用 `is_admin` 区分；因此管理员也能正常使用前台全部功能。

## 新增一个接口

以“置顶某条分享”为例：

1. **定义协议**（`schemas.py`）：

```python
class SharePinRequest(BaseModel):
    pinned: bool = True
```

2. **写服务逻辑**（`services/share.py` 或新模块），把可复用部分放这里，保持路由轻薄。

3. **加路由**：

```python
@user_router.post("/shares/{share_id}/pin")
def pin_share(
    share_id: int,
    payload: SharePinRequest,
    request: Request,
    user: PortalUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = db.get(Share, share_id)
    if share is None or share.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "分享不存在")
    share.pinned = payload.pinned
    db.commit()
    audit.log_action(db, "share_pin", target=str(share_id), detail="置顶变更", ip=client_ip(request))
    return {"ok": True}
```

4. **前端调用**：在 `frontend/src/api/index.js` 增加封装，页面里使用。
5. **补测试**：在 `backend/tests/` 里覆盖成功与越权两种情况。

## 设置项（热更新配置）

站点配置集中在 `app/services/settings.py`：

- `DEFAULTS` 是唯一的字段清单与默认值来源，新增配置先加在这里；
- `_coerce()` 负责类型与取值收敛（布尔、整数范围、枚举）；
- `get_settings(db)` 带进程内缓存，`settings_store.update()` 保存后自动失效；
- 需要下发给前台的字段，加到 `public_settings()`；
- 后台读取用 `admin_view()`，它会剔除 `SENSITIVE_KEYS` 并把敏感项转成“是否已设置”。

新增一个设置项的完整改动：`DEFAULTS` → `_coerce`（如需）→ `public_settings`（如需）→ 前端设置页表单 → 文档 `docs/guide/settings.md`。

## 数据库

- 默认 SQLite，路径 `data/minispeed.db`；生产可切 MySQL（`mysql+pymysql://`）。
- 模型使用 SQLAlchemy 2.0 声明式写法（`Mapped[...]` + `mapped_column`）。
- 没有引入 Alembic：`init_db()` 会建表，并对已有表**补齐缺失列**。新增可空字段是安全的；改类型、删列、加唯一约束需要手写迁移或重建表。
- 时间统一用 `utcnow()` 生成 UTC 时间，展示层再转本地时区。

## 加密与存储

| 模块 | 用途 |
| --- | --- |
| `core/crypto.py` | `encrypt_file`、`decrypt_iter`（1 MB 分块 AES-256-GCM）、`new_file_key`、`wrapped_size` |
| `services/storage.py` | 密文路径、`register_blob`、`release_blob`、`storage_usage` |
| `services/uploads.py` | 分片会话目录与合并 |

改动这部分必须同时更新测试，尤其是“磁盘上不存在明文”的断言。

## 审计与日志

- 关键动作调用 `audit.log_action(db, action, target=..., detail=..., ip=...)`；
- 应用日志用 `logging.getLogger("minispeed")`，`MINISPEED_DEBUG=true` 时输出 DEBUG；
- 不要在日志里打印密钥、口令、提取码明文。

## 测试

```bash
cd backend
pytest -q                      # 全部
pytest -q tests/test_flow.py   # 单文件
pytest -q -k pickup            # 关键字
```

`tests/conftest.py` 会准备临时数据目录与数据库、创建测试客户端。写新测试时：

- 复用 fixture，不要直连生产数据库；
- 覆盖“正常路径 + 越权 + 边界值”；
- 涉及文件的用例断言磁盘状态，而不只看接口返回。

## 常见坑

| 现象 | 原因 |
| --- | --- |
| 新增字段后查询报 `no such column` | 进程没重启，`init_db()` 没跑 |
| 修改设置不生效 | 直接改了数据库，没走 `settings_store.update()`，缓存未失效 |
| 时间差 8 小时 | 存的是 UTC，展示未做时区转换 |
| 上传接口 413 | 反代 `client_max_body_size` 太小 |
| 限流误伤所有用户 | 反代后没开 `MINISPEED_TRUST_PROXY`，IP 全是代理地址 |

下一步：[前端开发](frontend.md) · [API 参考](api.md)
