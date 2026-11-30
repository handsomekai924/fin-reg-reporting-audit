from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models.user import User

TOKEN_MAX_AGE = 8 * 3600

DEFAULT_USERS = [
    ("admin", "admin123", "系统管理员", "admin"),
    ("reporter", "reporter123", "报送员", "reporter"),
    ("reviewer", "reviewer123", "复核员", "reviewer"),
    ("approver", "approver123", "审批员", "approver"),
    ("auditor", "auditor123", "审计员", "auditor"),
]


def _serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt="finreg-auth")


def hash_password(password):
    return generate_password_hash(password)


def create_user(username, password, display_name, role):
    user = User(
        username=username,
        password_hash=hash_password(password),
        display_name=display_name,
        role=role,
    )
    db.session.add(user)
    db.session.commit()
    return user


def ensure_default_users():
    created = 0
    for username, password, display_name, role in DEFAULT_USERS:
        if User.query.filter_by(username=username).first() is None:
            create_user(username, password, display_name, role)
            created += 1
    return created


def authenticate(username, password):
    user = User.query.filter_by(username=username).first()
    if user is None or not user.enabled:
        return None
    if not check_password_hash(user.password_hash, password):
        return None
    return user


def issue_token(user):
    return _serializer().dumps({"uid": user.id, "role": user.role})


def parse_token(token):
    try:
        payload = _serializer().loads(token, max_age=TOKEN_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    user = db.session.get(User, payload.get("uid"))
    if user is None or not user.enabled:
        return None
    return user
