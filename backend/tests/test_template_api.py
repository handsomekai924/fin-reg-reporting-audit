REPORTER = {"X-Role": "reporter"}


def create_template(client, code="G01"):
    response = client.post(
        "/api/v1/templates",
        json={"code": code, "name": "资产负债项目统计表", "frequency": "MONTHLY"},
        headers=REPORTER,
    )
    return response


def test_create_and_get_template(client):
    response = create_template(client)
    assert response.status_code == 200
    body = response.get_json()
    assert body["code"] == 0
    template_id = body["data"]["id"]
    assert body["data"]["status"] == "DRAFT"
    assert body["data"]["version"] == 1

    detail = client.get(f"/api/v1/templates/{template_id}", headers=REPORTER)
    assert detail.status_code == 200
    assert detail.get_json()["data"]["code"] == "G01"


def test_duplicate_template_code(client):
    create_template(client)
    response = create_template(client)
    assert response.status_code == 400
    assert response.get_json()["code"] == 40001


def test_template_requires_code_and_name(client):
    response = client.post("/api/v1/templates", json={}, headers=REPORTER)
    assert response.status_code == 400


def test_item_crud(client):
    template_id = create_template(client).get_json()["data"]["id"]

    created = client.post(
        f"/api/v1/templates/{template_id}/items",
        json={
            "item_code": "G01_ASSET_LOAN",
            "name": "各项贷款",
            "data_type": "DECIMAL",
            "unit": "万元",
            "required": True,
            "caliber": "贷款本金余额，不含应计利息",
            "source_table": "loan_record",
            "source_field": "balance",
        },
        headers=REPORTER,
    )
    assert created.status_code == 200
    item_id = created.get_json()["data"]["id"]

    detail = client.get(f"/api/v1/templates/{template_id}", headers=REPORTER)
    assert len(detail.get_json()["data"]["items"]) == 1
    assert detail.get_json()["data"]["items"][0]["caliber"].startswith("贷款本金")

    updated = client.put(
        f"/api/v1/templates/{template_id}/items/{item_id}",
        json={"unit": "元"},
        headers=REPORTER,
    )
    assert updated.status_code == 200
    assert updated.get_json()["data"]["unit"] == "元"

    deleted = client.delete(
        f"/api/v1/templates/{template_id}/items/{item_id}", headers=REPORTER
    )
    assert deleted.status_code == 200


def test_duplicate_item_code(client):
    template_id = create_template(client).get_json()["data"]["id"]
    payload = {"item_code": "A", "name": "项目A"}
    client.post(f"/api/v1/templates/{template_id}/items", json=payload, headers=REPORTER)
    response = client.post(
        f"/api/v1/templates/{template_id}/items", json=payload, headers=REPORTER
    )
    assert response.status_code == 400


def test_role_forbidden(client):
    response = client.post(
        "/api/v1/templates",
        json={"code": "G02", "name": "利润表"},
        headers={"X-Role": "auditor"},
    )
    assert response.status_code == 403
    assert response.get_json()["code"] == 40300


def publish_ready_template(client):
    template_id = create_template(client, code="G01").get_json()["data"]["id"]
    client.post(
        f"/api/v1/templates/{template_id}/items",
        json={"item_code": "A", "name": "项目A", "caliber": "口径说明"},
        headers=REPORTER,
    )
    return template_id


def test_publish_template(client):
    template_id = publish_ready_template(client)
    response = client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["status"] == "PUBLISHED"
    assert data["effective_from"] is not None
    assert data["items"][0]["effective_from"] == data["effective_from"]


def test_publish_requires_item(client):
    template_id = create_template(client, code="G02").get_json()["data"]["id"]
    response = client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)
    assert response.status_code == 400


def test_published_template_cannot_edit(client):
    template_id = publish_ready_template(client)
    client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)
    response = client.put(
        f"/api/v1/templates/{template_id}", json={"name": "改名"}, headers=REPORTER
    )
    assert response.status_code == 400


def test_clone_template_creates_new_version(client):
    template_id = publish_ready_template(client)
    client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)

    response = client.post(f"/api/v1/templates/{template_id}/clone", headers=REPORTER)
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["version"] == 2
    assert data["status"] == "DRAFT"
    assert len(data["items"]) == 1

    client.post(f"/api/v1/templates/{data['id']}/publish", headers=REPORTER)
    old = client.get(f"/api/v1/templates/{template_id}", headers=REPORTER).get_json()["data"]
    assert old["status"] == "DEPRECATED"


def test_generate_monthly_periods(client):
    template_id = publish_ready_template(client)
    client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)

    response = client.post(
        "/api/v1/periods/generate",
        json={"template_id": template_id, "year": 2026},
        headers=REPORTER,
    )
    assert response.status_code == 200
    assert response.get_json()["data"] == {"created": 12, "skipped": 0}

    again = client.post(
        "/api/v1/periods/generate",
        json={"template_id": template_id, "year": 2026},
        headers=REPORTER,
    )
    assert again.get_json()["data"] == {"created": 0, "skipped": 12}

    periods = client.get(
        f"/api/v1/periods?template_id={template_id}", headers=REPORTER
    ).get_json()["data"]
    assert len(periods) == 12
    assert periods[0]["period_value"] == "2026-01"


def test_deadline_moves_to_monday(client):
    template_id = publish_ready_template(client)
    client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)
    client.post(
        "/api/v1/periods/generate",
        json={"template_id": template_id, "year": 2026},
        headers=REPORTER,
    )
    periods = client.get(
        f"/api/v1/periods?template_id={template_id}", headers=REPORTER
    ).get_json()["data"]
    january = periods[0]
    assert january["end_date"] == "2026-01-31"
    assert january["deadline"] == "2026-02-16"


def test_generate_periods_requires_published(client):
    template_id = create_template(client, code="G03").get_json()["data"]["id"]
    response = client.post(
        "/api/v1/periods/generate",
        json={"template_id": template_id, "year": 2026},
        headers=REPORTER,
    )
    assert response.status_code == 400
