from tests.test_report_api import REPORTER, insert_business_data, prepare_published_template


def prepare_instance(client):
    template_id = prepare_published_template(client)
    response = client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2026-01"},
        headers=REPORTER,
    )
    return template_id, response.get_json()["data"]["id"]


def test_rule_crud(client):
    response = client.post(
        "/api/v1/rules",
        json={
            "code": "R001",
            "name": "贷款不为负",
            "rule_type": "threshold",
            "expression": "G01_ASSET_LOAN >= 0",
        },
        headers=REPORTER,
    )
    assert response.status_code == 200
    rule_id = response.get_json()["data"]["id"]

    listed = client.get("/api/v1/rules", headers=REPORTER)
    assert len(listed.get_json()["data"]) == 1

    updated = client.put(
        f"/api/v1/rules/{rule_id}", json={"enabled": False}, headers=REPORTER
    )
    assert updated.get_json()["data"]["enabled"] is False


def test_validate_balance_rule(client, app):
    insert_business_data(app)
    template_id, instance_id = prepare_instance(client)
    client.post(
        "/api/v1/rules",
        json={
            "code": "R002",
            "name": "贷款等于存款",
            "rule_type": "balance",
            "template_id": template_id,
            "expression": "G01_ASSET_LOAN - G01_LIABILITY_DEPOSIT",
            "tolerance": 0.01,
        },
        headers=REPORTER,
    )

    response = client.post(f"/api/v1/reports/{instance_id}/validate", headers=REPORTER)
    assert response.status_code == 200
    results = response.get_json()["data"]
    assert results[0]["status"] == "FAILED"
    assert results[0]["issue_count"] == 1

    issues = client.get(
        f"/api/v1/reports/{instance_id}/issues", headers=REPORTER
    ).get_json()["data"]
    assert len(issues) == 1
    assert issues[0]["rule_code"] == "R002"

    task = client.post(
        f"/api/v1/issues/{issues[0]['id']}/tasks",
        json={"assignee": "wangziyi", "due_date": "2026-07-10"},
        headers=REPORTER,
    )
    assert task.status_code == 200
    assert task.get_json()["data"]["status"] == "OPEN"

    closed = client.patch(
        f"/api/v1/tasks/{task.get_json()['data']['id']}",
        json={"status": "CLOSED", "resolution": "已核对"},
        headers=REPORTER,
    )
    assert closed.get_json()["data"]["status"] == "CLOSED"
    assert closed.get_json()["data"]["closed_at"] is not None


def test_required_rule(client):
    template_id, instance_id = prepare_instance(client)
    client.post(
        "/api/v1/rules",
        json={
            "code": "R003",
            "name": "必填校验",
            "rule_type": "required",
            "item_code": "NOT_EXIST_ITEM",
        },
        headers=REPORTER,
    )
    response = client.post(f"/api/v1/reports/{instance_id}/validate", headers=REPORTER)
    assert response.get_json()["data"][0]["status"] == "FAILED"
