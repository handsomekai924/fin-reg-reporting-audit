# 金融监管报送与合规审计系统

基于 Flask + Vue3 的监管报送管理演示系统。用于维护报送模板、数据项口径与报送周期，从模拟业务数据抽取并生成监管报表，按可配置规则校验并跟踪整改，记录报送版本、审批、提交与回执，同时提供审计日志、数据追溯和报表导出。

> 系统内的业务数据与监管回执均为模拟，不对接真实监管系统。

## 功能简介

- **模板管理**：维护报送模板、数据项口径和报送周期。
- **报表生成**：从模拟业务数据中抽取、校验并生成监管报送报表。
- **规则校验**：校验规则可配置，输出错误明细并生成整改任务。
- **报送流程**：记录报送版本、审批、提交和回执（模拟）。
- **合规审计**：提供合规审计日志、数据追溯和报表导出。

## 技术栈

- 后端：Python 3 + Flask + SQLAlchemy + SQLite
- 前端：Vue 3 + Vite + Element Plus

## 环境要求

- Python 3.10+
- Node.js 18+
- pnpm 8+

## 安装与启动

### 后端

```bash
cd backend
python -m venv .venv

# Linux / macOS
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
python app.py
```

默认启动在 `http://127.0.0.1:5000`，首次运行会自动创建 SQLite 数据库并写入示例数据。

### 前端

```bash
cd frontend
pnpm install
pnpm dev
```

默认启动在 `http://localhost:5173`，浏览器打开即可访问。

前端开发服务器已将 `/api` 请求代理到后端 `http://127.0.0.1:5000`，本地联调无需额外配置。

## 目录说明

- `backend/`：Flask 后端服务与数据库模型
- `frontend/`：Vue3 前端页面

## 开发文档

- [开发规则](docs/rules.md)
- [任务分配与开发计划](docs/tasks.md)
- [脚手架初始化说明](docs/scaffold.md)
- [冒烟测试与验收清单](docs/smoke-test.md)
- [报送全链路流水线](docs/pipeline.md)
