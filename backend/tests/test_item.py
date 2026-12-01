from app.models.template import DataItem, TemplateItem

REPORTER = {"X-Role": "reporter"}


def test_item_library_crud(client, app):
    created = client.post(
        "/api/v1/items",
        json={
            "item_code": "IDX001",
            "name": "各项贷款",
            "data_type": "DECIMAL",
            "unit": "万元",
            "caliber": "贷款本金余额",
            "source_table": "loan_record",
            "source_field": "balance",
        },
        headers=REPORTER,
    )
    assert created.status_code == 200
    item = created.get_json()["data"]
    assert item["version"] == 1

    updated = client.put(
        f"/api/v1/items/{item['id']}",
        json={"caliber": "贷款本金余额，不含应计利息"},
        headers=REPORTER,
    )
    assert updated.get_json()["data"]["version"] == 2

    listed = client.get("/api/v1/items?keyword=IDX", headers=REPORTER)
    assert len(listed.get_json()["data"]) == 1

    deleted = client.delete(f"/api/v1/items/{item['id']}", headers=REPORTER)
    assert deleted.status_code == 200
    assert DataItem.query.count() == 0


def test_item_code_is_global(client):
    payload = {"item_code": "IDX002", "name": "各项存款"}
    assert client.post("/api/v1/items", json=payload, headers=REPORTER).status_code == 200
    duplicate = client.post("/api/v1/items", json=payload, headers=REPORTER)
    assert duplicate.status_code == 400


def test_template_references_shared_item(client):
    first = client.post(
        "/api/v1/templates",
        json={"code": "T1", "name": "模板一"},
        headers=REPORTER,
    ).get_json()["data"]["id"]
    second = client.post(
        "/api/v1/templates",
        json={"code": "T2", "name": "模板二"},
        headers=REPORTER,
    ).get_json()["data"]["id"]

    for template_id in (first, second):
        response = client.post(
            f"/api/v1/templates/{template_id}/items",
            json={"item_code": "IDX003", "name": "共享指标", "unit": "万元"},
            headers=REPORTER,
        )
        assert response.status_code == 200

    assert DataItem.query.filter_by(item_code="IDX003").count() == 1
    assert TemplateItem.query.count() == 2


def test_referenced_item_cannot_be_deleted(client):
    template_id = client.post(
        "/api/v1/templates",
        json={"code": "T3", "name": "模板三"},
        headers=REPORTER,
    ).get_json()["data"]["id"]
    link = client.post(
        f"/api/v1/templates/{template_id}/items",
        json={"item_code": "IDX004", "name": "被引用指标"},
        headers=REPORTER,
    ).get_json()["data"]

    response = client.delete(f"/api/v1/items/{link['data_item_id']}", headers=REPORTER)
    assert response.status_code == 400


def test_published_template_freezes_item_snapshot(client):
    item = client.post(
        "/api/v1/items",
        json={
            "item_code": "IDX005",
            "name": "冻结测试指标",
            "unit": "万元",
            "caliber": "旧口径",
            "source_table": "loan_record",
            "source_field": "balance",
        },
        headers=REPORTER,
    ).get_json()["data"]
    template_id = client.post(
        "/api/v1/templates",
        json={"code": "T5", "name": "冻结测试模板"},
        headers=REPORTER,
    ).get_json()["data"]["id"]
    client.post(
        f"/api/v1/templates/{template_id}/items",
        json={"data_item_id": item["id"], "sort_order": 1},
        headers=REPORTER,
    )
    client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)

    before = client.get(f"/api/v1/templates/{template_id}", headers=REPORTER).get_json()["data"]
    assert before["items"][0]["caliber"] == "旧口径"
    assert before["items"][0]["item_version"] == 1

    client.put(
        f"/api/v1/items/{item['id']}",
        json={"caliber": "新口径"},
        headers=REPORTER,
    )

    after = client.get(f"/api/v1/templates/{template_id}", headers=REPORTER).get_json()["data"]
    assert after["items"][0]["caliber"] == "旧口径"
    assert after["items"][0]["item_version"] == 1

    master = client.get(f"/api/v1/items/{item['id']}", headers=REPORTER).get_json()["data"]
    assert master["caliber"] == "新口径"
    assert master["version"] == 2
