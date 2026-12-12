# 极简快传 · 文档中心

> 像取快递一样取文件。极简快传（MiniSpeed）是一款可自托管的文件与文本分享服务，不登录也能上传，拿到 6 位提取码，对方输入即可取件。

本文档按照「概览 → 部署 → 使用 → 开发」的顺序组织，分为 **使用指南** 与 **开发指南** 两大部分。第一次接触建议从 [认识极简快传](guide/README.md) 开始读；只想尽快跑起来，直接看 [安装部署](guide/install.md)。

<p align="center">
  <img src="assets/minispeed-cover.webp" alt="极简快传首页" width="860" />
  <br />
  <sub>前台门户：上传、文本分享与提取码取件，一屏完成</sub>
</p>

---

## 使用指南

面向部署者与普通用户，讲清楚“怎么装、怎么用、后台怎么配”。

| 章节 | 内容 | 适合谁 |
| --- | --- | --- |
| [认识极简快传](guide/README.md) | 核心概念、角色与权限、页面地图 | 所有人 |
| [安装部署](guide/install.md) | Docker Compose、MySQL、手动部署、Nginx 反代、备份升级 | 运维 / 部署者 |
| [上传与取件](guide/upload.md) | 上传、秒传、断点续传、提取码、预览与下载、文本分享 | 普通用户 |
| [账号与个人中心](guide/account.md) | 注册登录、个人记录、回收站、头像、改密与换绑邮箱 | 注册用户 |
| [管理后台](guide/admin.md) | 仪表盘、传输记录、文件、用户、存储、统计、审计 | 管理员 |
| [系统设置](guide/settings.md) | 站点、门户外观、上传、分享、邮件、安全、清理逐项说明 | 管理员 |
| [常见问题](guide/faq.md) | 上传失败、取件异常、邮件发不出、忘记密码等排查 | 所有人 |

## 开发指南

面向二次开发与贡献者，讲清楚“代码怎么组织、机制怎么运作、接口怎么调”。

| 章节 | 内容 | 适合谁 |
| --- | --- | --- |
| [开发指南总览](develop/README.md) | 本地环境、目录职责、测试与调试 | 开发者 |
| [架构与核心机制](develop/architecture.md) | 请求链路、加密落盘、内容寻址、清理与限流 | 开发者 |
| [后端开发](develop/backend.md) | FastAPI 分层、模型、设置项、如何新增接口 | 后端开发者 |
| [前端开发](develop/frontend.md) | Vue 结构、主题系统、毛玻璃与响应式约定 | 前端开发者 |
| [API 参考](develop/api.md) | 公开接口、用户接口、管理端接口 | 集成方 |
| [参与贡献](develop/contributing.md) | 分支、提交信息、版本号与自测清单 | 贡献者 |

---

## 文档约定

- 命令示例默认在项目根目录执行，Windows 使用 PowerShell 写法时会额外标注。
- 路径中的 `data/` 指运行数据目录（数据库、密文、密钥），容器内为 `/app/data`。
- 带 ⚠️ 的段落涉及数据安全或不可逆操作，请先读完再动手。
- 文档与代码不一致时，以代码为准，并欢迎提 Issue 指出。

## 相关链接

- 项目主页：[github.com/cosolar/minispeed](https://github.com/cosolar/minispeed)
- 问题反馈：[Issues](https://github.com/cosolar/minispeed/issues)
- 开源协议：[AGPL-3.0](../LICENSE)
