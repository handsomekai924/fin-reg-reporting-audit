from tests.test_report_api import REPORTER, prepare_published_template

REVIEWER = {"X-Role": "reviewer", "X-User": "zhangjiping"}
APPROVER = {"X-Role": "approver", "X-User": "yuziting"}


def prepare_instance(client):
    template_id = prepare_published_template(client)
    response = client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2026-01"},
        headers=REPORTER,
    )
    return response.get_json()["data"]["id"]


def add_rule(client, instance_id, expression, severity="ERROR", code="WF-PASS"):
    report = client.get(f"/api/v1/reports/{instance_id}", headers=REPORTER).get_json()["data"]
    client.post(
        "/api/v1/rules",
        json={
            "code": code,
            "name": "工作流测试规则",
            "rule_type": "threshold",
            "template_id": report["template_id"],
            "expression": expression,
            "severity": severity,
        },
        headers=REPORTER,
    )


def pass_validation(client, instance_id):
    add_rule(client, instance_id, "G01_ASSET_LOAN >= 0")
    client.post(f"/api/v1/reports/{instance_id}/validate", headers=REPORTER)


def create_version(client, instance_id):
    return client.post(
        f"/api/v1/reports/{instance_id}/versions", headers=REPORTER
    ).get_json()["data"]


def test_version_and_approval_flow(client):
    instance_id = prepare_instance(client)
    pass_validation(client, instance_id)
    version = create_version(client, instance_id)
    assert version["status"] == "GENERATED"
    assert version["checksum"]

    reviewed = client.post(
        f"/api/v1/versions/{version['id']}/review",
        json={"comment": "提交复核"},
        headers=REPORTER,
    )
    assert reviewed.get_json()["data"]["status"] == "PENDING_REVIEW"

    approved = client.post(
        f"/api/v1/versions/{version['id']}/approve",
        json={"comment": "数据无误"},
        headers=REVIEWER,
    )
    assert approved.status_code == 200
    assert approved.get_json()["data"]["status"] == "APPROVED"

    submitted = client.post(
        "/api/v1/submissions",
        json={"version_id": version["id"]},
        headers=REPORTER,
    )
    assert submitted.status_code == 200
    data = submitted.get_json()["data"]
    assert data["receipt"]["result"] == "ACCEPTED"
    assert data["receipt"]["receipt_no"]


def test_submit_requires_validation(client):
    instance_id = prepare_instance(client)
    version = create_version(client, instance_id)
    response = client.post(
        f"/api/v1/versions/{version['id']}/review", headers=REPORTER
    )
    assert response.status_code == 400
    assert "校验" in response.get_json()["message"]


def test_blocker_rule_blocks_review(client):
    instance_id = prepare_instance(client)
    add_rule(
        client,
        instance_id,
        "G01_ASSET_LOAN >= 999999999999",
        severity="BLOCKER",
        code="WF-BLOCK",
    )
    client.post(f"/api/v1/reports/{instance_id}/validate", headers=REPORTER)
    version = create_version(client, instance_id)
    response = client.post(
        f"/api/v1/versions/{version['id']}/review", headers=REPORTER
    )
    assert response.status_code == 400
    assert "禁止提交" in response.get_json()["message"]


def test_warning_requires_comment(client):
    instance_id = prepare_instance(client)
    add_rule(
        client,
        instance_id,
        "G01_ASSET_LOAN >= 999999999999",
        severity="WARNING",
        code="WF-WARN",
    )
    client.post(f"/api/v1/reports/{instance_id}/validate", headers=REPORTER)
    version = create_version(client, instance_id)

    blocked = client.post(
        f"/api/v1/versions/{version['id']}/review", headers=REPORTER
    )
    assert blocked.status_code == 400
    assert "警告" in blocked.get_json()["message"]

    passed = client.post(
        f"/api/v1/versions/{version['id']}/review",
        json={"comment": "已核实差异原因"},
        headers=REPORTER,
    )
    assert passed.status_code == 200


def test_four_eyes_rule(client):
    instance_id = prepare_instance(client)
    pass_validation(client, instance_id)
    creator = {"X-Role": "reporter", "X-User": "wangziyi"}
    version = client.post(
        f"/api/v1/reports/{instance_id}/versions", headers=creator
    ).get_json()["data"]
    client.post(f"/api/v1/versions/{version['id']}/review", headers=creator)
    response = client.post(
        f"/api/v1/versions/{version['id']}/approve",
        headers={"X-Role": "approver", "X-User": "wangziyi"},
    )
    assert response.status_code == 400


def test_returned_receipt(client):
    instance_id = prepare_instance(client)
    pass_validation(client, instance_id)
    version = create_version(client, instance_id)
    client.post(f"/api/v1/versions/{version['id']}/review", headers=REPORTER)
    client.post(
        f"/api/v1/versions/{version['id']}/approve",
        json={"comment": "通过"},
        headers=REVIEWER,
    )
    response = client.post(
        "/api/v1/submissions",
        json={"version_id": version["id"], "force_result": "RETURNED"},
        headers=REPORTER,
    )
    data = response.get_json()["data"]
    assert data["receipt"]["result"] == "RETURNED"
    assert data["task"]["source"] == "RECEIPT"
    assert data["task"]["receipt_id"] == data["receipt"]["id"]
    assert data["task"]["status"] == "OPEN"

    tasks = client.get("/api/v1/tasks", headers=REPORTER).get_json()["data"]
    assert any(task["source"] == "RECEIPT" for task in tasks)

    detail = client.get(f"/api/v1/versions/{version['id']}", headers=REPORTER)
    assert detail.get_json()["data"]["status"] == "RETURNED"


def test_reject_version(client):
    instance_id = prepare_instance(client)
    pass_validation(client, instance_id)
    version = create_version(client, instance_id)
    client.post(f"/api/v1/versions/{version['id']}/review", headers=REPORTER)
    response = client.post(
        f"/api/v1/versions/{version['id']}/reject",
        json={"comment": "数据不符"},
        headers=APPROVER,
    )
    assert response.get_json()["data"]["status"] == "REJECTED"
