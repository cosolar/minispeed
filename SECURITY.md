# 安全策略

## 支持的版本

| 版本 | 是否接收安全更新 |
| --- | --- |
| 1.x | ✅ |

## 报告漏洞

请**不要**通过公开 Issue 披露安全问题。优先使用 GitHub 的私密报告通道：

<https://github.com/cosolar/minispeed/security/advisories/new>

报告中请尽量包含：

- 受影响的版本或镜像标签
- 复现步骤或最小 PoC
- 影响范围（未授权访问、越权、信息泄露等）
- 你希望的披露时间

收到报告后会在 3 个工作日内确认，修复发布前不会公开细节。修复完成后会在 Release 说明与 CHANGELOG 中致谢（如你愿意署名）。

## 不在范围内

- 未修改默认 `MINISPEED_SECRET_KEY`、`MINISPEED_ADMIN_PASSWORD` 导致的弱口令问题
- 自行改造后引入的依赖漏洞
- 需要物理接触服务器或已获得管理员权限才能触发的问题
- 缺少反向代理配置（如未启用 HTTPS）带来的传输层风险

## 加固建议

- 部署时立即修改 `.env` 中的密钥与管理员密码，并单独备份密钥
- 仅在可信反向代理之后设置 `MINISPEED_TRUST_PROXY=true`
- 定期备份 `data/`（数据库、`blobs/` 与密钥缺一不可）
- 关注 [安装部署](docs/guide/install.md) 与 [常见问题](docs/guide/faq.md) 中的安全章节
