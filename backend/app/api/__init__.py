import importlib
import pkgutil
from functools import wraps

from flask import Blueprint, current_app, jsonify, request

from ..services import auth as auth_service

api_bp = Blueprint("api", __name__)


def ok(data=None, message="ok"):
    return jsonify({"code": 0, "message": message, "data": data})


def fail(message, code=40000, status=400):
    return jsonify({"code": code, "message": message, "data": None}), status


def current_identity():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        user = auth_service.parse_token(header[7:])
        if user is not None:
            return user.role, user.username
    if current_app.config.get("AUTH_ALLOW_ROLE_HEADER", True):
        return request.headers.get("X-Role", "admin"), request.headers.get("X-User", "")
    return None, None


def require_roles(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role, _ = current_identity()
            if roles and role not in roles:
                return fail("无权限", 40300, 403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


for module_info in pkgutil.iter_modules(__path__):
    if module_info.name.startswith("_"):
        continue
    module = importlib.import_module(f"{__name__}.{module_info.name}")
    blueprint = getattr(module, "bp", None)
    if blueprint is not None:
        api_bp.register_blueprint(blueprint)
