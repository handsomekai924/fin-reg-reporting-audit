# 开发任务分配与计划

> 5 人小组，每人对应一项核心需求。
> **本轮（M0）只产出文档，不写业务代码。** 脚手架由 u1（luyating）在下一轮执行。

## 1. 账号与分工

| 账号 | 别名 | GitHub 账号 | 邮箱 | 负责需求 | 分支 |
| --- | --- | --- | --- | --- | --- |
| u1 | luyating | BELIEVE-u | 2330574870@qq.com | ① 模板 / 数据项口径 / 报送周期（兼脚手架） | `chore/scaffold`、`docs/plan`、`feature/luyating-template` |
| u2 | wangziyi | jsjddke | 2567440927@qq.com | ② 模拟业务数据抽取与报表生成 | `feature/wangziyi-generate` |
| u3 | zhangjiping | dt-711sp | 874593031@qq.com | ③ 校验规则、错误明细、整改任务 | `feature/zhangjiping-validation` |
| u4 | yuziting | YYY0110 | 1427186823@qq.com | ④ 版本、审批、提交、回执 | `feature/yuziting-workflow` |
| u5 | houwei | YU1-yy | 3363526491@qq.com | ⑤ 审计日志、数据追溯、报表导出 | `feature/houwei-audit` |

- **别名**：用于分支命名和提交显示名（`$Accounts.Name`）；
- **GitHub 账号**：用于邀请 Collaborator、核对推送者，以 `ssh -T git@github-uN` 的输出为准；
- 切换账号仍用 `.\switch.cmd uN`，u1~u5 是本地账号表的键。

## 2. 里程碑

| 阶段 | 内容 | 负责人 | 完成标准 |
| --- | --- | --- | --- |
| M0 文档 | 任务分配、脚手架说明、接口约定 | 全员（u1 汇总） | 文档评审通过 |
| M1 脚手架 | Flask + Vue3 骨架、健康检查、前后端联调 | u1 | 两端可启动，`/api/v1/health` 返回正常 |
| M2 基础数据 | 模板/口径/期次、模拟数据、报表生成 | u1、u2 | 能生成一张完整报表 |
| M3 校验整改 | 规则配置、校验执行、错误明细、任务闭环 | u3 | 校验后能生成并关闭整改任务 |
| M4 流程审计 | 版本审批、报送回执、审计追溯、导出 | u4、u5 | 端到端流程跑通 |
| M5 联调验收 | 集成测试、演示数据、文档收尾 | 全员 | 演示通过 |

## 3. 任务清单

| 编号 | 任务 | 负责人 | 分支 | 依赖 | 交付物 | 验收标准 |
| --- | --- | --- | --- | --- | --- | --- |
| T00 | 需求文档与任务分配 | u1 | `docs/plan` | — | 本文档、脚手架说明 | 分工与范围无歧义 |
| T01 | 脚手架初始化 | u1 | `chore/scaffold` | T00 | Flask + Vue3 骨架、健康检查、代理配置 | 两端启动，`/api/v1/health` 通 |
| T02 | 数据库与模型基座 | u1 | `feature/luyating-template` | T01 | `extensions.py`、`models/__init__.py`、迁移配置 | `flask db upgrade` 成功 |
| T03 | 模板与数据项 CRUD | u1 | `feature/luyating-template` | T02 | 模板/数据项模型、接口、页面 | 能新增、编辑、查看模板 |
| T04 | 口径版本与生效区间 | u1 | `feature/luyating-template` | T03 | 口径字段、历史版本、生效校验 | 口径变更可追溯 |
| T05 | 报送周期与期次生成 | u1 | `feature/luyating-template` | T03 | 周期配置、期次生成、截止日 | 按月/季生成期次正确 |
| T06 | 模板管理前端 | u1 | `feature/luyating-template` | T03~T05 | 模板列表、详情、数据项编辑页 | 页面可完成模板全流程 |
| T07 | 模拟业务数据与种子脚本 | u2 | `feature/wangziyi-generate` | T01、T02 | 业务表模型、`flask seed-demo` | 一条命令生成多期模拟数据 |
| T08 | 数据抽取服务 | u2 | `feature/wangziyi-generate` | T07 | 按数据项口径取数、批次记录 | 按模板项汇总出正确数值 |
| T09 | 报表生成与单元格落库 | u2 | `feature/wangziyi-generate` | T08 | 报表实例、单元格、生成记录 | 生成一张报表并可查看明细 |
| T10 | 生成接口与报表页 | u2 | `feature/wangziyi-generate` | T09 | `/reports/generate` 等接口、报表页面 | 页面触发生成并展示报表 |
| T11 | 规则模型与 CRUD | u3 | `feature/zhangjiping-validation` | T02 | 规则表、规则接口 | 可配置规则并启停 |
| T12 | 规则引擎 | u3 | `feature/zhangjiping-validation` | T09、T11 | 必填/类型/阈值/表内平衡/跨表校验 | 各类规则用例通过 |
| T13 | 校验执行与错误明细 | u3 | `feature/zhangjiping-validation` | T12 | 校验结果、单元格级问题明细 | 能定位到行号与数据项 |
| T14 | 整改任务流转 | u3 | `feature/zhangjiping-validation` | T13 | 任务生成、指派、状态流转 | 问题能闭环关闭 |
| T15 | 规则/校验/整改前端 | u3 | `feature/zhangjiping-validation` | T11~T14 | 规则配置页、错误明细抽屉、任务页 | 页面可完成配置与整改 |
| T16 | 版本与差异对比 | u4 | `feature/yuziting-workflow` | T09 | 版本表、版本快照、diff | 每次生成产生新版本 |
| T17 | 审批流 | u4 | `feature/yuziting-workflow` | T16 | 提交/复核/审批/退回接口与记录 | 状态机流转正确，越权被拦截 |
| T18 | 报送与回执模拟 | u4 | `feature/yuziting-workflow` | T17 | 报文生成、Mock 回执、回执记录 | 提交后能收到模拟回执 |
| T19 | 流程前端 | u4 | `feature/yuziting-workflow` | T16~T18 | 版本列表、审批页、回执页 | 页面可完成提交到回执 |
| T20 | 审计日志 | u5 | `feature/houwei-audit` | T02 | 审计表、写入钩子、查询接口 | 写操作均留痕且可检索 |
| T21 | 数据追溯 | u5 | `feature/houwei-audit` | T09、T20 | 单元格到源数据的血缘记录与接口 | 任一单元格可查到来源 |
| T22 | 报表导出 | u5 | `feature/houwei-audit` | T09 | Excel 导出服务与下载接口 | 导出的表格与页面一致 |
| T23 | 审计/追溯/导出前端 | u5 | `feature/houwei-audit` | T20~T22 | 审计日志页、血缘视图、导出按钮 | 页面可查询与下载 |

### 每人的第一件事

- **u1**：先做 T01 脚手架，再在骨架上建模型基座，避免其他人等环境。
- **u2**：等 T01/T02 合并后开始 T07，先跑通"生成模拟数据 → 抽数 → 出报表"。
- **u3**：与 u2 约定报表单元格的数据结构（行号、数据项、值），先写规则引擎单测。
- **u4**：与 u1 约定版本表字段，与 u2 约定生成后如何创建版本。
- **u5**：先定义审计日志与血缘表的字段，再做页面；导出可以最后做。

## 4. 接口与数据约定

- 统一前缀 `/api/v1`，响应格式 `{"code": 0, "message": "ok", "data": {...}}`。
- 分页参数 `page`、`page_size`，返回 `data.items` 与 `data.total`。
- 时间统一 ISO 8601（`2026-07-03T10:12:44+08:00`）。
- 金额使用 `DECIMAL(18,2)`，接口里用字符串传输，避免浮点误差。
- 错误码：`0` 成功，`400xx` 参数错误，`401xx` 认证失败，`403xx` 无权限，`500xx` 服务端错误。
- 所有写操作都要经过审计（u5 提供统一装饰器/钩子）。

## 5. 协作规范

- `main` 受保护，禁止直接 push；所有改动走 PR，至少 1 人 review。
- 分支：`feature/luyating-template`、`feature/wangziyi-generate`、`feature/zhangjiping-validation`、`feature/yuziting-workflow`、`feature/houwei-audit`。
- 提交信息：`feat: 新增模板接口`、`fix: 修复期次计算`、`docs: 补充接口说明`、`chore: 初始化脚手架`。
- 页面文案与路由权限遵守 [rules.md](rules.md)：不写提示语，无权限路由不渲染。
- 每天开工前 `git pull --rebase`；合并前先 rebase 到最新 `main`。
- 公共文件（`backend/app/__init__.py`、`models/__init__.py`、前端 `router/index.js`）由 u1 维护，其他人改之前先在群里说一声。
- 数据库迁移：各自在自己的分支生成；合并顺序固定为 u1 → u2 → u3 → u4 → u5，后合并的人 rebase 后重新生成迁移，避免文件冲突。

## 6. 分支纪律与验证

### 6.1 分支归属

| 账号 | 别名 | 允许提交的分支前缀 |
| --- | --- | --- |
| u1 | luyating | `chore/`、`docs/`、`feature/luyating-` |
| u2 | wangziyi | `feature/wangziyi-` |
| u3 | zhangjiping | `feature/zhangjiping-` |
| u4 | yuziting | `feature/yuziting-` |
| u5 | houwei | `feature/houwei-` |

- 一人一分支，**只能在自己负责的分支上提交**，不允许跨分支提交，也不允许在别人的分支上改代码；
- `main` 只读：**禁止本地提交、禁止直接 push**，只能通过 PR 合并；
- 需要改别人的代码时先在群里沟通，由对应负责人在自己的分支修改；确需紧急修复时，由该负责人开 `fix/` 分支，并在 `switch-account.ps1` 里临时登记前缀。

### 6.2 本地冒烟

每个功能点提交 PR 前，负责人必须在本分支跑完自己的冒烟清单（见 [smoke-test.md](smoke-test.md)），并在 PR 描述里贴结果（命令 + 输出/截图）。**没跑冒烟的 PR 不进入 review。**

### 6.3 总体验证

- PR 合并进 `main` 后，由 **u1（luyating）** 在 `main` 上执行总体验证：端到端流程 + 5 份冒烟清单回归；
- 验证结果记录在 PR 评论或 issue 中；失败不在 `main` 直接改，开修复分支走 PR；
- 只有总体验证通过，才算本轮交付完成。

### 6.4 钩子强制

以上规则已经写进仓库钩子，切错账号或分支会直接失败：

- `pre-commit`：校验 `user.email` 与当前账号一致、当前分支在允许前缀内、暂存文件在本人 `$Paths` 范围内；
- `pre-push`：校验远端是当前账号的 SSH 别名，拒绝推送 `main`，拒绝推送别人的分支。

### 6.5 文件归属

| 账号 | 负责范围 | 可修改路径（摘要） |
| --- | --- | --- |
| u1 | 模板/口径/周期、脚手架、文档、共享入口 | `docs/`、`scripts/`、`.githooks/`、`backend/app/__init__.py`、`api/__init__.py`、`models/__init__.py`、`migrations/`、`*template*`、`frontend/src/views/template/` |
| u2 | 模拟数据与报表生成 | `api/report*`、`services/extract*`、`services/generate*`、`models/business*`、`models/report*`、`seeds/`、`views/report/` |
| u3 | 规则校验与整改 | `api/rule*`、`api/task*`、`services/validate*`、`services/rectif*`、`models/rule*`、`models/task*`、`views/rule/`、`views/task/` |
| u4 | 版本、审批、报送与回执 | `api/version*`、`api/submission*`、`services/workflow*`、`services/receipt*`、`models/version*`、`models/approval*`、`views/approval/` |
| u5 | 审计、追溯与导出 | `api/audit*`、`api/export*`、`services/audit*`、`services/export*`、`models/audit*`、`models/lineage*`、`views/audit/` |

- 完整通配符在 `scripts/switch-account.ps1` 的 `$Paths` 里，以那里为准；
- 共享文件只有 u1 能改，其他人需要时找 u1；
- 跨功能提交会被 `pre-commit` 直接拒绝。

## 7. 本轮范围

本轮（M0）只做文档，明确不做：

- 不创建 Flask / Vue3 工程；
- 不建数据库、不写模型；
- 不写业务代码，不提交代码。

脚手架的具体步骤见 [scaffold.md](scaffold.md)，由 u1 在账号和权限配置完成后执行。

## 8. 风险与应对

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| 5 人同时改 Flask 公共文件 | 冲突频繁 | 模型、蓝图、服务按人分文件；公共文件 u1 维护 |
| 前端路由互相覆盖 | 页面丢失 | 每人一个 `views/子目录`，路由由 u1 汇总合并 |
| 规则引擎与报表结构不一致 | 校验无法定位单元格 | M1 结束前冻结单元格数据结构 |
| 数据库迁移冲突 | 无法升级 | 固定合并顺序，后合并者重生成迁移 |
| 账号/公钥未配好 | 无法推送 | 先完成 5 个公钥、Collaborator、邮箱验证 |
