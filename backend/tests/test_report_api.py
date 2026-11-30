from decimal import Decimal

from app.extensions import db
from app.models.business import DepositRecord, LoanRecord

REPORTER = {"X-Role": "reporter"}


def prepare_published_template(client):
    template_id = client.post(
        "/api/v1/templates",
        json={"code": "G01", "name": "资产负债项目统计表", "frequency": "MONTHLY"},
        headers=REPORTER,
    ).get_json()["data"]["id"]

    items = [
        {
            "item_code": "G01_ASSET_LOAN",
            "name": "各项贷款",
            "source_table": "loan_record",
            "source_field": "balance",
        },
        {
            "item_code": "G01_LIABILITY_DEPOSIT",
            "name": "各项存款",
            "source_table": "deposit_record",
            "source_field": "balance",
        },
    ]
    for item in items:
        client.post(
            f"/api/v1/templates/{template_id}/items", json=item, headers=REPORTER
        )

    client.post(f"/api/v1/templates/{template_id}/publish", headers=REPORTER)
    client.post(
        "/api/v1/periods/generate",
        json={"template_id": template_id, "year": 2026},
        headers=REPORTER,
    )
    return template_id


def insert_business_data(app):
    with app.app_context():
        db.session.add_all(
            [
                LoanRecord(
                    org_code="DEMO001",
                    period="2026-01",
                    customer_id="C00001",
                    balance=Decimal("100.00"),
                    status="NORMAL",
                ),
                LoanRecord(
                    org_code="DEMO001",
                    period="2026-01",
                    customer_id="C00002",
                    balance=Decimal("50.00"),
                    status="WRITTEN_OFF",
                ),
                DepositRecord(
                    org_code="DEMO001",
                    period="2026-01",
                    customer_id="C00001",
                    balance=Decimal("200.00"),
                ),
            ]
        )
        db.session.commit()


def test_generate_report(client, app):
    template_id = prepare_published_template(client)
    insert_business_data(app)

    response = client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2026-01"},
        headers=REPORTER,
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["status"] == "GENERATED"
    cells = {cell["item_code"]: cell["value"] for cell in data["cells"]}
    assert cells["G01_ASSET_LOAN"] == "100.00"
    assert cells["G01_LIABILITY_DEPOSIT"] == "200.00"


def test_generate_requires_period(client):
    template_id = prepare_published_template(client)
    response = client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2025-01"},
        headers=REPORTER,
    )
    assert response.status_code == 400


def test_generate_requires_published_template(client):
    template_id = client.post(
        "/api/v1/templates",
        json={"code": "G02", "name": "利润表"},
        headers=REPORTER,
    ).get_json()["data"]["id"]
    response = client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2026-01"},
        headers=REPORTER,
    )
    assert response.status_code == 400


def test_list_reports(client, app):
    template_id = prepare_published_template(client)
    insert_business_data(app)
    client.post(
        "/api/v1/reports/generate",
        json={"template_id": template_id, "period_value": "2026-01"},
        headers=REPORTER,
    )
    response = client.get(f"/api/v1/reports?template_id={template_id}", headers=REPORTER)
    assert response.status_code == 200
    assert len(response.get_json()["data"]) == 1
