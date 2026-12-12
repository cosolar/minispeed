# 参与贡献

欢迎提交 Issue 与 Pull Request。完整的开发环境、代码结构与自测清单见文档：

- [贡献指南](docs/develop/contributing.md)
- [开发指南总览](docs/develop/README.md)
- [架构与核心机制](docs/develop/architecture.md)

## 快速开始

```bash
# 后端
cd backend
python -m venv .venv
.venv/Scripts/activate        # Linux / macOS 用 source .venv/bin/activate
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev
```

## 提交约定

- 提交信息使用英文祈使句，例如 `fix: keep avatar color in sync with header`
- 不要包含 AI 工具、模型名称或 `Co-Authored-By` 署名
- 未经维护者确认不要升级版本号，改动默认归入当前版本
- 修改 UI 时同时检查浅色 / 深色模式与移动端
- 新增数据库字段时，记得同步 `_migrate_legacy_schema()`，老库才会自动补列

## 文档截图

`npm run shots` 会在 `.shots/` 生成各页面截图（需要本地后端已启动），转成 WebP 后可替换 `docs/screenshots/` 下的文件。
