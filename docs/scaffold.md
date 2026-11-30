# 脚手架初始化说明（T01）

> 状态：**待执行**（本轮只出文档，不建工程）。
> 执行人：**u1（luyating）**（2330574870@qq.com），使用账号 u1 完成初始化，保证基准提交归属清晰。

## 1. 前置条件

- 5 个账号已被邀请为 `handsomekai924/fin-reg-reporting-audit` 的 Collaborator，且已接受邀请；
- u1（luyating）的公钥已加到对应账号，`ssh -T git@github-u1` 返回 `Hi ...`；
- 本地 `scripts/switch-account.ps1` 的 `$Accounts` 已填好真实姓名。

## 2. 开始前

```powershell
cd F:\fin-reg-reporting-audit
.\switch.cmd u1
git switch main
git pull --rebase
git switch -c chore/scaffold
```

说明：u1（luyating）允许提交的分支前缀是 `chore/`、`docs/`、`feature/luyating-`，`main` 只能通过 PR 合并，钩子会拒绝在 `main` 上提交。

## 3. 目标结构

```text
fin-reg-reporting-audit/
├── backend/
│   ├── app/
│   │   ├── __init__.py        # create_app 应用工厂
│   │   ├── config.py          # 配置
│   │   ├── extensions.py      # db / migrate 实例
│   │   ├── api/
│   │   │   ├── __init__.py    # 蓝图注册
│   │   │   └── health.py      # 健康检查
│   │   ├── models/
│   │   │   └── __init__.py
│   │   └── services/
│   ├── migrations/            # flask db init 生成
│   ├── requirements.txt
│   ├── .env.example
│   └── run.py
└── frontend/
    ├── src/
    │   ├── main.js
    │   ├── App.vue
    │   ├── api/
    │   ├── router/index.js
    │   ├── stores/
    │   └── views/
    ├── vite.config.js
    └── package.json
```

结构里的 `api/`、`services/`、`models/`、`frontend/src/views/`，u1 在脚手架阶段要为 5 个功能各建一个空文件（template / report / rule / workflow / audit），并在 `api/__init__.py`、`models/__init__.py`、前端 `router/index.js` 里注册好。这样其他人只改自己的文件，不需要碰公共入口。

## 4. 后端

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install "Flask>=3.0" "Flask-SQLAlchemy>=3.1" "Flask-Migrate>=4.0" "Flask-Cors>=4.0" "python-dotenv>=1.0"
pip freeze > requirements.txt
```

`backend/app/extensions.py`：

```python
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()
```

`backend/app/config.py`：

```python
import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///finreg.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_AS_ASCII = False
```

`backend/app/__init__.py`：

```python
from flask import Flask
from flask_cors import CORS

from .extensions import db, migrate


def create_app(config_object="app.config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)
    CORS(app)
    db.init_app(app)
    migrate.init_app(app, db)

    from .api import api_bp
    app.register_blueprint(api_bp, url_prefix="/api/v1")
    return app
```

`backend/app/api/health.py`：

```python
from flask import Blueprint, jsonify

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    return jsonify({"code": 0, "message": "ok", "data": {"status": "up"}})
```

`backend/app/api/__init__.py`：

```python
from flask import Blueprint

from . import health

api_bp = Blueprint("api", __name__)
api_bp.register_blueprint(health.bp)
```

`backend/run.py`：

```python
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
```

`backend/.env.example`：

```text
FLASK_ENV=development
DATABASE_URL=sqlite:///finreg.db
JWT_SECRET_KEY=change-me
```

## 5. 前端

```powershell
cd F:\fin-reg-reporting-audit
pnpm create vite frontend --template vue
cd frontend
pnpm install
pnpm add vue-router@4 pinia element-plus axios
```

`frontend/vite.config.js`：

```js
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true
      }
    }
  }
})
```

`frontend/src/main.js`：

```js
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'

createApp(App).use(router).use(ElementPlus).mount('#app')
```

`frontend/src/router/index.js`：

```js
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('../views/HomeView.vue') }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
```

`App.vue` 里放一个 `<router-view />`。`views/HomeView.vue` 只放一个空的内容容器（后续替换为业务页），**不要写"系统已启动"这类说明文字**，页面靠布局表达。

路由先建好守卫骨架，后续按 [rules.md](rules.md) 第 2 节接入角色：

```js
router.beforeEach((to) => {
  if (to.meta.public) return true              // 登录页、403 页等公共页
  const roles = to.meta.roles || []
  const role = localStorage.getItem('role')
  if (roles.length === 0) return { name: 'forbidden' }   // 未声明角色：默认拒绝
  if (!role || !roles.includes(role)) return { name: 'forbidden' }
  return true
})
```

- 每个业务路由必须声明 `meta.roles`，未声明的默认拒绝；
- `/403` 路由声明 `meta: { public: true }`；
- 菜单由路由表按角色过滤，无权限项不渲染；
- 后续登录功能接入后，把 `localStorage` 换成 Pinia 里的用户角色。

## 6. 验证

```powershell
# 后端
cd backend
.venv\Scripts\Activate.ps1
python run.py

# 另开窗口
curl http://127.0.0.1:5000/api/v1/health
# 期望：{"code":0,"message":"ok","data":{"status":"up"}}
```

```powershell
# 前端
cd frontend
pnpm dev
# 浏览器打开 http://localhost:5173，页面正常显示
```

## 7. 提交

```powershell
git add .
git commit -m "chore: 初始化 Flask + Vue3 脚手架"
git push -u origin chore/scaffold
```

到 GitHub 发起 PR，指定任意一名成员 review，合并进 `main`。

注意：

- `main` 禁止直接 push（钩子会拦截），只能走 PR；
- 合并后由 u1 在 `main` 上跑总体验证，验证清单见 [smoke-test.md](smoke-test.md)。

## 8. 完成标准

- [ ] `backend`、`frontend` 目录结构与本说明一致
- [ ] `python run.py` 启动在 5000 端口，`/api/v1/health` 返回 `code: 0`
- [ ] `pnpm dev` 启动在 5173 端口，页面可访问
- [ ] 前端 `/api` 代理到后端正常（后续接口联调依赖）
- [ ] 提交中没有 `.venv/`、`node_modules/`、`.env`、`*.db`
- [ ] 提交通过 `.githooks` 的账号守卫

## 9. 注意

- 脚手架只搭骨架，**不要写业务逻辑**，避免和 u2~u5 的分支冲突。
- `frontend/dist`、`node_modules`、`backend/.venv` 已在 `.gitignore` 中，提交前用 `git status` 确认。
- 初始化提交归属 u1；之后再让其他人各自切换账号开发各自功能。
- 文件归属写在 `scripts/switch-account.ps1` 的 `$Paths` 里，跨功能文件提交会被钩子拒绝；共享入口由 u1 维护。
