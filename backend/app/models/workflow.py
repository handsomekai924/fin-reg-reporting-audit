from datetime import datetime, timezone

from ..extensions import db


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ReportVersion(db.Model):
    __tablename__ = "report_version"

    id = db.Column(db.Integer, primary_key=True)
    instance_id = db.Column(db.Integer, nullable=False, index=True)
    version_no = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(16), nullable=False, default="GENERATED")
    checksum = db.Column(db.String(64), nullable=False, default="")
    snapshot = db.Column(db.JSON, nullable=False, default=dict)
    created_by = db.Column(db.String(64), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    __table_args__ = (
        db.UniqueConstraint("instance_id", "version_no", name="uq_version_instance_no"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "instance_id": self.instance_id,
            "version_no": self.version_no,
            "status": self.status,
            "checksum": self.checksum,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat(),
        }


class ApprovalRecord(db.Model):
    __tablename__ = "approval_record"

    id = db.Column(db.Integer, primary_key=True)
    version_id = db.Column(db.Integer, nullable=False, index=True)
    node = db.Column(db.String(32), nullable=False, default="REVIEW")
    action = db.Column(db.String(32), nullable=False, default="APPROVE")
    actor = db.Column(db.String(64), nullable=False, default="")
    role = db.Column(db.String(32), nullable=False, default="")
    comment = db.Column(db.String(255), nullable=False, default="")
    acted_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "version_id": self.version_id,
            "node": self.node,
            "action": self.action,
            "actor": self.actor,
            "role": self.role,
            "comment": self.comment,
            "acted_at": self.acted_at.isoformat(),
        }


class Submission(db.Model):
    __tablename__ = "submission"

    id = db.Column(db.Integer, primary_key=True)
    version_id = db.Column(db.Integer, nullable=False, index=True)
    channel = db.Column(db.String(16), nullable=False, default="MOCK")
    payload = db.Column(db.JSON, nullable=False, default=dict)
    submitted_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "version_id": self.version_id,
            "channel": self.channel,
            "payload": self.payload,
            "submitted_at": self.submitted_at.isoformat(),
        }


class Receipt(db.Model):
    __tablename__ = "receipt"

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, nullable=False, index=True)
    receipt_no = db.Column(db.String(64), nullable=False, default="")
    result = db.Column(db.String(16), nullable=False, default="ACCEPTED")
    code = db.Column(db.String(32), nullable=False, default="")
    message = db.Column(db.String(255), nullable=False, default="")
    received_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "submission_id": self.submission_id,
            "receipt_no": self.receipt_no,
            "result": self.result,
            "code": self.code,
            "message": self.message,
            "received_at": self.received_at.isoformat(),
        }
