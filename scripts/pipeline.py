#!/usr/bin/env python3
"""报送全链路流水线。

启动后按顺序完成：
指标准备 -> 模板创建/引用 -> 发布 -> 期次 -> 报表 -> 校验 -> 整改 ->
版本 -> 复核/审批 -> 报送/回执 -> 审计日志 -> 数据溯源 -> 导出。

默认连接 http://127.0.0.1:5000/api/v1，账号使用系统内置演示账号。
"""

import argparse
import datetime
import json
import pathlib
import sys
import urllib.error
import urllib.request

DEFAULT_USERS = {
    "reporter": ("reporter", "reporter123"),
    "reviewer": ("reviewer", "reviewer123"),
    "auditor": ("auditor", "auditor123"),
}


class PipelineError(Exception):
    pass


class Api:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")

    def call(self, method, path, token=None, payload=None, raw=False):
        url = f"{self.base_url}{path}"
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        if token:
            headers["Authorization"] = f"Bearer {token}"

        request = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")
            try:
                message = json.loads(body).get("message", body)
            except json.JSONDecodeError:
                message = body
            raise PipelineError(f"{method} {path} -> {error.code}: {message}")

        if raw:
            return body
        return json.loads(body.decode("utf-8"))

    def login(self, username, password):
        response = self.call(
            "POST", "/auth/login", payload={"username": username, "password": password}
        )
        return response["data"]["token"]

    def get(self, path, token):
        return self.call("GET", path, token)["data"]

    def post(self, path, token, payload=None):
        return self.call("POST", path, token, payload)["data"]

    def put(self, path, token, payload=None):
        return self.call("PUT", path, token, payload)["data"]

    def patch(self, path, token, payload=None):
        return self.call("PATCH", path, token, payload)["data"]


def step(index, total, title):
    print(f"[{index}/{total}] {title}")


def ensure_item(api, token, payload):
    items = api.get(f"/items?keyword={payload['item_code']}", token)
    for item in items:
        if item["item_code"] == payload["item_code"]:
            return item
    return api.post("/items", token, payload)


def run(args):
    api = Api(args.base_url)
    run_id = datetime.datetime.now().strftime("%H%M%S")
    total = 10

    step(1, total, "login as reporter / reviewer / auditor")
    reporter = api.login(*DEFAULT_USERS["reporter"])
    reviewer = api.login(*DEFAULT_USERS["reviewer"])
    auditor = api.login(*DEFAULT_USERS["auditor"])
    print("    reporter, reviewer, auditor logged in")

    step(2, total, "prepare data items in library")
    loan = ensure_item(
        api,
        reporter,
        {
            "item_code": "PIPE_LOAN",
            "name": "各项贷款",
            "data_type": "DECIMAL",
            "unit": "万元",
            "caliber": "贷款本金余额，不含应计利息",
            "source_table": "loan_record",
            "source_field": "balance",
        },
    )
    deposit = ensure_item(
        api,
        reporter,
        {
            "item_code": "PIPE_DEPOSIT",
            "name": "各项存款",
            "data_type": "DECIMAL",
            "unit": "万元",
            "caliber": "存款本金余额，不含应计利息",
            "source_table": "deposit_record",
            "source_field": "balance",
        },
    )
    print(f"    items: {loan['item_code']}#{loan['id']}, {deposit['item_code']}#{deposit['id']}")

    step(3, total, "create template and reference items")
    template = api.post(
        "/templates",
        reporter,
        {
            "code": f"PIPE{run_id}",
            "name": "流水线报送模板",
            "frequency": "MONTHLY",
            "regulator": "人民银行",
        },
    )
    template_id = template["id"]
    api.post(
        f"/templates/{template_id}/items",
        reporter,
        {"data_item_id": loan["id"], "sort_order": 1, "required": True},
    )
    api.post(
        f"/templates/{template_id}/items",
        reporter,
        {"data_item_id": deposit["id"], "sort_order": 2, "required": False},
    )
    print(f"    template {template['code']}#{template_id} with 2 items")

    step(4, total, "publish template")
    published = api.post(f"/templates/{template_id}/publish", reporter)
    print(f"    status={published['status']} version={published['version']}")

    step(5, total, "generate reporting period")
    api.post(
        "/periods/generate", reporter, {"template_id": template_id, "year": args.year}
    )
    periods = api.get(f"/periods?template_id={template_id}&year={args.year}", reporter)
    period = f"{args.year}-01"
    if not any(item["period_value"] == period for item in periods):
        raise PipelineError(f"period {period} not generated")
    print(f"    periods={len(periods)}, target={period}")

    step(6, total, "generate regulatory report")
    report = api.post(
        "/reports/generate",
        reporter,
        {"template_id": template_id, "period_value": period, "org_code": args.org},
    )
    report_id = report["id"]
    print(f"    report #{report_id}, cells={len(report['cells'])}")

    step(7, total, "configure rules and run validation")
    rule = api.post(
        "/rules",
        reporter,
        {
            "code": f"PIPE-R{run_id}",
            "name": "贷款余额必须大于阈值",
            "rule_type": "threshold",
            "template_id": template_id,
            "expression": "PIPE_LOAN >= 999999999999",
            "severity": "WARNING",
        },
    )
    results = api.post(f"/reports/{report_id}/validate", reporter)
    issues = api.get(f"/reports/{report_id}/issues", reporter)
    failed = [item for item in results if item["status"] == "FAILED"]
    print(f"    rule {rule['code']}, failed={len(failed)}, issues={len(issues)}")
    if not issues:
        raise PipelineError("expected at least one validation issue")

    step(8, total, "create and close rectification task")
    task = api.post(
        f"/issues/{issues[0]['id']}/tasks",
        reporter,
        {
            "assignee": "wangziyi",
            "due_date": (datetime.date.today() + datetime.timedelta(days=7)).isoformat(),
        },
    )
    closed = api.patch(
        f"/tasks/{task['id']}",
        reporter,
        {"status": "CLOSED", "resolution": "流水线自动核对完成"},
    )
    print(f"    task #{task['id']} -> {closed['status']}")

    step(9, total, "version, review, approve and submit")
    version = api.post(f"/reports/{report_id}/versions", reporter)
    api.post(f"/versions/{version['id']}/review", reporter, {"comment": "提交复核"})
    approved = api.post(
        f"/versions/{version['id']}/approve", reviewer, {"comment": "复核通过"}
    )
    submission = api.post("/submissions", reporter, {"version_id": version["id"]})
    receipt = submission["receipt"]
    print(
        f"    version v{version['version_no']} -> {approved['status']} -> {receipt['result']} {receipt['receipt_no']}"
    )

    step(10, total, "audit, provenance and export")
    logs = api.get("/audit/logs?limit=20", auditor)
    provenance = api.get(
        f"/reports/{report_id}/provenance?item_code=PIPE_LOAN", reporter
    )
    content = api.call(
        "GET", f"/reports/{report_id}/export", reporter, raw=True
    )

    artifact_dir = pathlib.Path(args.artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    export_path = artifact_dir / f"report_{report_id}.xlsx"
    export_path.write_bytes(content)

    print(f"    audit_logs={len(logs)}, provenance_sources={len(provenance['sources'])}")
    print(f"    export={export_path} ({len(content)} bytes)")

    summary = {
        "template_id": template_id,
        "report_id": report_id,
        "version_id": version["id"],
        "receipt_no": receipt["receipt_no"],
        "receipt_result": receipt["result"],
        "audit_logs": len(logs),
        "provenance_sources": len(provenance["sources"]),
        "export": str(export_path),
    }
    print("\nPIPELINE OK")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description="报送全链路流水线")
    parser.add_argument(
        "--base-url", default="http://127.0.0.1:5000/api/v1", help="后端 API 地址"
    )
    parser.add_argument("--year", type=int, default=datetime.date.today().year)
    parser.add_argument("--org", default="DEMO001")
    parser.add_argument("--artifact-dir", default="storage/pipeline")
    args = parser.parse_args()

    try:
        run(args)
    except PipelineError as error:
        print(f"\nPIPELINE FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
