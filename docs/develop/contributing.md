# 参与贡献

欢迎提 Issue、补文档、修 Bug、加功能。为了让改动好审、好合并，请先读一下这篇约定。

---

## 开始之前

- 动手前先在 [Issues](https://github.com/cosolar/minispeed/issues) 里搜一下，避免重复；
- 较大的功能请先开 Issue 说明场景与方案，确认方向后再写代码；
- 不要在一个 PR 里混入无关的格式化、重命名与功能改动。

## 分支与提交

```bash
git checkout -b feat/share-pin
# 修改、测试
git add -A
git commit -m "feat(share): support pinning share to top"
git push origin feat/share-pin
```

提交信息规范（**英文**，Conventional Commits 风格）：

| 前缀 | 用途 |
| --- | --- |
| `feat` | 新功能 |
| `fix` | 修复缺陷 |
| `docs` | 文档 |
| `refactor` | 重构（不改变行为） |
| `style` | 样式 / 格式 |
| `perf` | 性能优化 |
| `test` | 测试 |
| `chore` | 构建、依赖、杂项 |

要求：

- 提交信息使用英文，**不要出现 AI 生成、模型名称、工具署名等信息**；
- 不要添加 `Co-Authored-By`；
- 一个提交只做一件事，说明“改了什么”而不是“改了文件”。

## 版本号

版本号出现在 `backend/app/core/config.py`、`theme.yaml` 类配置、README 徽章与发布说明中。

- **未经维护者明确要求，不要擅自递增版本号**；
- 日常改动归入当前版本，发布时由维护者统一调整。

## 代码规范

### 后端

- Python 3.12 语法，优先类型标注；行宽 100，由 Ruff 统一检查与格式化；
- 路由轻薄，业务写进 `services/`；
- 新增设置项必须同时更新 `DEFAULTS`、`_coerce`、前端设置页与文档；
- 敏感信息不得出现在响应与日志里。

```bash
cd backend
pip install -r requirements-dev.txt
ruff check .          # 静态检查
ruff format .         # 格式化（CI 会校验 ruff format --check）
pytest -q
```

### 前端

- Vue 3 `<script setup>`；组件样式 `scoped`；
- 颜色一律用 CSS 变量，禁止硬编码色值；
- 新增主题要同时提供浅色与深色两套变量；
- 保持桌面端原有布局，移动端改动不得反向影响桌面端；
- 使用 ESLint（正确性规则）与 Prettier（`semi: false`、单引号、行宽 100）统一风格。

```bash
cd frontend
npm run lint          # ESLint
npm run format        # Prettier 格式化
npm run format:check  # 仅检查（CI 会执行）
npm run build
```

### 文档

- 放在 `docs/`，与现有目录结构保持一致（使用指南 / 开发指南）；
- 命令、路径、默认值必须与代码一致；
- 涉及不可逆操作（删数据、换密钥）要加 ⚠️ 提示。

## 自测清单

提交 PR 之前至少完成：

- [ ] `cd backend && pytest -q` 全部通过
- [ ] `cd backend && ruff check . && ruff format --check .` 通过
- [ ] `cd frontend && npm run lint && npm run format:check` 通过
- [ ] `cd frontend && npm run build` 构建通过
- [ ] 新增 / 修改的接口在 `/api/docs` 里手动调通
- [ ] 涉及界面改动时，检查浅色 / 深色 / 移动端三种状态
- [ ] 涉及权限的改动，验证未登录与普通用户访问会被拒绝
- [ ] 文档与代码同步更新

## PR 描述

建议包含：

1. **背景**：解决什么问题，关联的 Issue；
2. **改动**：改了什么，关键文件路径；
3. **影响面**：是否涉及数据迁移、配置变更、兼容性；
4. **验证**：怎么验证的（命令、截图）。

## 安全问题

发现漏洞请不要直接公开 Issue，通过仓库主页的联系方式私下反馈，确认修复后再讨论披露细节。涉及加密、鉴权、限流的改动请额外说明威胁模型。

## 行为准则

- 对事不对人，技术讨论保持具体；
- 尊重不同实现选择，改动前先解释动机；
- 不接受把项目改成闭源分发或删除版权信息的 PR。

下一步：[API 参考](api.md) · [开发指南总览](README.md)
