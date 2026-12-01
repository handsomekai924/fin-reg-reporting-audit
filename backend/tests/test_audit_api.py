from tests.test_report_api import REPORTER, insert_business_data, prepare_published_template

AUDITOR = {"X-Role": "auditor"}


def prepare_instance(client, app):
    insert_business_data(app)
    template_id = prepare_published_template(client)
    response = client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2026-01"},
        headers=REPORTER,
    )
    return response.get_json()["data"]["id"]


def test_business_audit_log(client, app):
    instance_id = prepare_instance(client, app)
    logs = client.get("/api/v1/audit/logs", headers=AUDITOR).get_json()["data"]

    report_logs = [log for log in logs if log["action"] == "生成监管报表"]
    assert report_logs
    latest = report_logs[0]
    assert latest["object_type"] == "report_instance"
    assert latest["object_id"] == str(instance_id)
    assert latest["result"] == "SUCCESS"
    assert latest["actor"] == "reporter"

    actions = {log["action"] for log in logs}
    assert "创建模板" in actions
    assert "发布模板" in actions
    assert "生成报送期次" in actions
    assert all(not log["action"].startswith(("POST", "PUT", "DELETE", "PATCH")) for log in logs)


def test_read_requests_not_logged(client, app):
    prepare_instance(client, app)
    before = len(client.get("/api/v1/audit/logs", headers=AUDITOR).get_json()["data"])
    client.get("/api/v1/reports", headers=REPORTER)
    client.get("/api/v1/templates", headers=REPORTER)
    after = len(client.get("/api/v1/audit/logs", headers=AUDITOR).get_json()["data"])
    assert after == before


def test_failed_action_logged(client):
    response = client.post(
        "/api/v1/templates",
        json={"code": "G10", "name": "越权"},
        headers=AUDITOR,
    )
    assert response.status_code == 403

    logs = client.get("/api/v1/audit/logs", headers=AUDITOR).get_json()["data"]
    failed = [log for log in logs if log["result"] == "FAILED"]
    assert failed
    assert failed[0]["action"] == "创建模板"


def test_audit_logs_forbidden_for_reporter(client):
    response = client.get("/api/v1/audit/logs", headers=REPORTER)
    assert response.status_code == 403


def test_provenance(client, app):
    instance_id = prepare_instance(client, app)
    response = client.get(
        f"/api/v1/reports/{instance_id}/provenance?item_code=G01_ASSET_LOAN",
        headers=REPORTER,
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["source_table"] == "loan_record"
    assert len(data["sources"]) == 1
    assert data["sources"][0]["value"] == "100.00"


def test_export_xlsx(client, app):
    instance_id = prepare_instance(client, app)
    response = client.get(f"/api/v1/reports/{instance_id}/export", headers=REPORTER)
    assert response.status_code == 200
    assert response.data[:2] == b"PK"
    assert (
        response.mimetype
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    logs = client.get("/api/v1/audit/logs", headers=AUDITOR).get_json()["data"]
    export_logs = [log for log in logs if log["action"] == "导出报表"]
    assert export_logs
    assert export_logs[0]["object_id"] == str(instance_id)
