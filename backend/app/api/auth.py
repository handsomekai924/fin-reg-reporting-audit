from flask import Blueprint, request

from . import fail, ok
from ..services import auth as service

bp = Blueprint("auth", __name__)


@bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = service.authenticate(username, password)
    if user is None:
        return fail("用户名或密码错误", 40101, 401)
    return ok({"token": service.issue_token(user), "user": user.to_dict()})


@bp.get("/auth/me")
def me():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return fail("未登录", 40100, 401)
    user = service.parse_token(header[7:])
    if user is None:
        return fail("登录已过期", 40102, 401)
    return ok(user.to_dict())
