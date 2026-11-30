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


def test_version_and_approval_flow(client):
    instance_id = prepare_instance(client)
    version = client.post(
        f"/api/v1/reports/{instance_id}/versions", headers=REPORTER
    ).get_json()["data"]
    assert version["status"] == "GENERATED"
    assert version["checksum"]

    reviewed = client.post(
        f"/api/v1/versions/{version['id']}/review", headers=REPORTER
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


def test_four_eyes_rule(client):
    instance_id = prepare_instance(client)
    creator = {"X-Role": "reporter", "X-User": "wangziyi"}
    version = client.post(
        f"/api/v1/reports/{instance_id}/versions", headers=creator
    ).get_json()["data"]
    client.post(f"/api/v1/versions/{version['id']}/review", headers=REPORTER)
    response = client.post(
        f"/api/v1/versions/{version['id']}/approve",
        headers={"X-Role": "approver", "X-User": "wangziyi"},
    )
    assert response.status_code == 400


def test_returned_receipt(client):
    instance_id = prepare_instance(client)
    version = client.post(
        f"/api/v1/reports/{instance_id}/versions", headers=REPORTER
    ).get_json()["data"]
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
    assert response.get_json()["data"]["receipt"]["result"] == "RETURNED"

    detail = client.get(f"/api/v1/versions/{version['id']}", headers=REPORTER)
    assert detail.get_json()["data"]["status"] == "RETURNED"


def test_reject_version(client):
    instance_id = prepare_instance(client)
    version = client.post(
        f"/api/v1/reports/{instance_id}/versions", headers=REPORTER
    ).get_json()["data"]
    client.post(f"/api/v1/versions/{version['id']}/review", headers=REPORTER)
    response = client.post(
        f"/api/v1/versions/{version['id']}/reject",
        json={"comment": "数据不符"},
        headers=APPROVER,
    )
    assert response.get_json()["data"]["status"] == "REJECTED"
