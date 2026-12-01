from datetime import datetime, timezone

from ..extensions import db


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ValidationRule(db.Model):
    __tablename__ = "validation_rule"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), nullable=False, unique=True)
    name = db.Column(db.String(128), nullable=False)
    rule_type = db.Column(db.String(32), nullable=False, default="threshold")
    severity = db.Column(db.String(16), nullable=False, default="ERROR")
    template_id = db.Column(db.Integer, nullable=True, index=True)
    item_code = db.Column(db.String(64), nullable=False, default="")
    expression = db.Column(db.Text, nullable=False, default="")
    tolerance = db.Column(db.Numeric(18, 4), nullable=False, default=0)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "rule_type": self.rule_type,
            "severity": self.severity,
            "template_id": self.template_id,
            "item_code": self.item_code,
            "expression": self.expression,
            "tolerance": str(self.tolerance),
            "enabled": self.enabled,
        }


class ValidationResult(db.Model):
    __tablename__ = "validation_result"

    id = db.Column(db.Integer, primary_key=True)
    instance_id = db.Column(db.Integer, nullable=False, index=True)
    rule_id = db.Column(db.Integer, nullable=False)
    rule_code = db.Column(db.String(32), nullable=False, default="")
    rule_name = db.Column(db.String(128), nullable=False, default="")
    severity = db.Column(db.String(16), nullable=False, default="ERROR")
    status = db.Column(db.String(16), nullable=False, default="PASSED")
    issue_count = db.Column(db.Integer, nullable=False, default=0)
    duration_ms = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "instance_id": self.instance_id,
            "rule_id": self.rule_id,
            "rule_code": self.rule_code,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "status": self.status,
            "issue_count": self.issue_count,
            "duration_ms": self.duration_ms,
        }


class ValidationIssue(db.Model):
    __tablename__ = "validation_issue"

    id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, nullable=False, index=True)
    instance_id = db.Column(db.Integer, nullable=False, index=True)
    rule_code = db.Column(db.String(32), nullable=False, default="")
    item_code = db.Column(db.String(64), nullable=False, default="")
    severity = db.Column(db.String(16), nullable=False, default="ERROR")
    actual = db.Column(db.String(64), nullable=False, default="")
    expected = db.Column(db.String(64), nullable=False, default="")
    deviation = db.Column(db.String(64), nullable=False, default="")
    message = db.Column(db.String(255), nullable=False, default="")

    def to_dict(self):
        return {
            "id": self.id,
            "result_id": self.result_id,
            "instance_id": self.instance_id,
            "rule_code": self.rule_code,
            "item_code": self.item_code,
            "severity": self.severity,
            "actual": self.actual,
            "expected": self.expected,
            "deviation": self.deviation,
            "message": self.message,
        }


class RectificationTask(db.Model):
    __tablename__ = "rectification_task"

    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, nullable=True, unique=True)
    receipt_id = db.Column(db.Integer, nullable=True, index=True)
    instance_id = db.Column(db.Integer, nullable=False, index=True)
    source = db.Column(db.String(16), nullable=False, default="VALIDATION")
    reason = db.Column(db.String(255), nullable=False, default="")
    assignee = db.Column(db.String(64), nullable=False, default="")
    due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(16), nullable=False, default="OPEN")
    resolution = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    closed_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "receipt_id": self.receipt_id,
            "instance_id": self.instance_id,
            "source": self.source,
            "reason": self.reason,
            "assignee": self.assignee,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "status": self.status,
            "resolution": self.resolution,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
        }
