from datetime import datetime, timezone

from ..extensions import db


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    actor = db.Column(db.String(64), nullable=False, default="")
    role = db.Column(db.String(32), nullable=False, default="")
    action = db.Column(db.String(64), nullable=False, default="")
    object_type = db.Column(db.String(32), nullable=False, default="")
    object_id = db.Column(db.String(64), nullable=False, default="")
    result = db.Column(db.String(16), nullable=False, default="SUCCESS")
    detail = db.Column(db.Text, nullable=False, default="")
    ip = db.Column(db.String(64), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "actor": self.actor,
            "role": self.role,
            "action": self.action,
            "object_type": self.object_type,
            "object_id": self.object_id,
            "result": self.result,
            "detail": self.detail,
            "ip": self.ip,
            "created_at": self.created_at.isoformat(),
        }
