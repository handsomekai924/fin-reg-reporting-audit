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


def test_audit_log_written_for_write_request(client, app):
    prepare_instance(client, app)
    response = client.get("/api/v1/audit/logs", headers=AUDITOR)
    assert response.status_code == 200
    logs = response.get_json()["data"]
    assert any(log["action"].startswith("POST") for log in logs)


def test_audit_logs_forbidden_for_reporter(client):
    response = client.get("/api/v1/audit/logs", headers=REPORTER)
    assert response.status_code == 403


def test_lineage(client, app):
    instance_id = prepare_instance(client, app)
    response = client.get(
        f"/api/v1/reports/{instance_id}/lineage?item_code=G01_ASSET_LOAN",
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
    assert any(log["action"] == "report.export" for log in logs)
