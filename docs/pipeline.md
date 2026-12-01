# 报送全链路流水线

一条命令跑完“报送”环节的端到端流程，用于演示、冒烟和回归：

指标库准备 → 模板创建与引用 → 发布 → 期次 → 报表 → 规则校验 → 整改闭环 → 版本 → 复核审批 → 报送回执 → 审计日志 → 数据溯源 → 报表导出。

## 运行

前置条件：

1. 后端已启动（默认 `http://127.0.0.1:5000`）；
2. 内置演示账号存在（首次启动后端自动创建）；
3. 模拟业务数据已生成：

```powershell
cd backend
.venv\Scripts\python.exe -m app.seeds.seed --periods 12 --rows 30
```

执行流水线：

```powershell
python scripts\pipeline.py --year 2026
```

参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--base-url` | `http://127.0.0.1:5000/api/v1` | 后端地址 |
| `--year` | 当前年份 | 生成期次使用的年份，默认取 `1 月` 期次 |
| `--org` | `DEMO001` | 报送机构 |
| `--artifact-dir` | `storage/pipeline` | 导出文件目录 |

成功时输出 `PIPELINE OK` 和汇总 JSON，失败返回非 0 并打印失败步骤与接口错误。

## 工作流程

```mermaid
flowchart TD
    A[启动 pipeline.py] --> B[登录报送员/复核员/审计员]
    B --> C[准备指标库数据项]
    C --> D[创建模板并引用指标]
    D --> E[发布模板]
    E --> F[生成报送期次]
    F --> G[生成监管报表]
    G --> H[配置规则并执行校验]
    H --> I{是否存在问题}
    I -- 是 --> J[生成整改任务]
    J --> K[关闭整改任务]
    I -- 否 --> L[进入版本流程]
    K --> L
    L --> M[创建报送版本]
    M --> N[提交复核]
    N --> O[复核员审批通过]
    O --> P[报送监管]
    P --> Q[接收回执]
    Q --> R[查询审计日志]
    Q --> S[查询数据溯源]
    Q --> T[导出报表]
    R --> U[输出 PIPELINE OK]
    S --> U
    T --> U
```

## 调用时序

```mermaid
sequenceDiagram
    autonumber
    participant P as 流水线脚本
    participant A as 后端 API
    participant D as 数据库

    P->>A: 登录报送员、复核员、审计员
    P->>A: 查询/创建指标 PIPE_LOAN、PIPE_DEPOSIT
    A->>D: 写入 data_item
    P->>A: 创建模板并引用指标
    A->>D: 写入 report_template、template_item
    P->>A: 发布模板
    P->>A: 生成期次
    A->>D: 写入 reporting_period
    P->>A: 生成报表
    A->>D: 写入 report_instance、report_cell
    P->>A: 配置规则并执行校验
    A->>D: 写入 validation_result、validation_issue
    P->>A: 生成整改任务并关闭
    A->>D: 写入 rectification_task
    P->>A: 创建版本、提交复核
    P->>A: 复核员审批通过
    P->>A: 报送监管
    A->>D: 写入 submission、receipt
    A-->>P: 回执 ACCEPTED
    P->>A: 查询审计日志
    P->>A: 查询数据溯源
    P->>A: 导出 xlsx
    A-->>P: 文件流
    P-->>P: 输出 PIPELINE OK
```

## 覆盖的接口

| 环节 | 接口 |
| --- | --- |
| 登录 | `POST /auth/login` |
| 指标库 | `GET /items`、`POST /items` |
| 模板 | `POST /templates`、`POST /templates/{id}/items`、`POST /templates/{id}/publish` |
| 期次 | `POST /periods/generate`、`GET /periods` |
| 报表 | `POST /reports/generate` |
| 校验 | `POST /rules`、`POST /reports/{id}/validate`、`GET /reports/{id}/issues` |
| 整改 | `POST /issues/{id}/tasks`、`PATCH /tasks/{id}` |
| 流程 | `POST /reports/{id}/versions`、`POST /versions/{id}/review`、`POST /versions/{id}/approve`、`POST /submissions` |
| 审计 | `GET /audit/logs` |
| 溯源 | `GET /reports/{id}/provenance` |
| 导出 | `GET /reports/{id}/export` |

## 关键断言

流水线不是“点一遍”，每一步都做校验，任一失败立即退出：

- 模板发布后状态为 `PUBLISHED`；
- 期次列表包含目标期次；
- 报表单元格数量大于 0；
- 校验至少产生 1 条问题；
- 整改任务可以关闭为 `CLOSED`；
- 版本审批后为 `APPROVED`，回执为 `ACCEPTED`；
- 审计日志不为空，数据溯源有来源记录；
- 导出文件以 `PK` 开头，可被 Excel 识别。

## 说明

- 指标使用固定编码 `PIPE_LOAN`、`PIPE_DEPOSIT`，重复运行会复用；
- 模板和规则编码带时间戳，重复运行会新增记录，不会覆盖历史；
- 导出目录 `storage/pipeline` 已在 `.gitignore` 中，不会进入版本库。
