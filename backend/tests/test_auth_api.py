from app.extensions import db
from app.services.auth import create_user


def test_login_success(client):
    create_user("reporter", "reporter123", "报送员", "reporter")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "reporter", "password": "reporter123"},
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["token"]
    assert data["user"]["role"] == "reporter"


def test_login_wrong_password(client):
    create_user("reporter", "reporter123", "报送员", "reporter")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "reporter", "password": "bad"},
    )
    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401

    create_user("auditor", "auditor123", "审计员", "auditor")
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "auditor", "password": "auditor123"},
    ).get_json()["data"]
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login['token']}"},
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["username"] == "auditor"


def test_token_role_enforced(client, app):
    create_user("auditor", "auditor123", "审计员", "auditor")
    token = client.post(
        "/api/v1/auth/login",
        json={"username": "auditor", "password": "auditor123"},
    ).get_json()["data"]["token"]

    app.config["AUTH_ALLOW_ROLE_HEADER"] = False
    response = client.post(
        "/api/v1/templates",
        json={"code": "G10", "name": "测试表"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
