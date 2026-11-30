from datetime import datetime, timezone

from ..extensions import db


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ExtractBatch(db.Model):
    __tablename__ = "extract_batch"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, nullable=False, index=True)
    period_value = db.Column(db.String(16), nullable=False)
    org_code = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(16), nullable=False, default="SUCCESS")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)


class ReportInstance(db.Model):
    __tablename__ = "report_instance"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, nullable=False, index=True)
    template_code = db.Column(db.String(32), nullable=False, default="")
    template_version = db.Column(db.Integer, nullable=False, default=1)
    period_value = db.Column(db.String(16), nullable=False, index=True)
    org_code = db.Column(db.String(32), nullable=False, default="DEMO001")
    status = db.Column(db.String(16), nullable=False, default="GENERATED")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    cells = db.relationship(
        "ReportCell",
        backref="instance",
        cascade="all, delete-orphan",
        order_by="ReportCell.row_no",
    )

    def to_dict(self, with_cells=False):
        data = {
            "id": self.id,
            "template_id": self.template_id,
            "template_code": self.template_code,
            "template_version": self.template_version,
            "period_value": self.period_value,
            "org_code": self.org_code,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
        }
        if with_cells:
            data["cells"] = [cell.to_dict() for cell in self.cells]
        return data


class ReportCell(db.Model):
    __tablename__ = "report_cell"

    id = db.Column(db.Integer, primary_key=True)
    instance_id = db.Column(
        db.Integer, db.ForeignKey("report_instance.id", ondelete="CASCADE"), nullable=False
    )
    batch_id = db.Column(db.Integer, nullable=True)
    row_no = db.Column(db.Integer, nullable=False, default=0)
    item_code = db.Column(db.String(64), nullable=False)
    item_name = db.Column(db.String(128), nullable=False, default="")
    data_type = db.Column(db.String(16), nullable=False, default="DECIMAL")
    unit = db.Column(db.String(16), nullable=False, default="")
    value = db.Column(db.Numeric(18, 2), nullable=True)
    value_text = db.Column(db.String(255), nullable=False, default="")

    def to_dict(self):
        value = None
        if self.value is not None:
            value = str(self.value)
        return {
            "id": self.id,
            "item_code": self.item_code,
            "item_name": self.item_name,
            "data_type": self.data_type,
            "unit": self.unit,
            "value": value,
            "value_text": self.value_text,
            "row_no": self.row_no,
            "batch_id": self.batch_id,
        }
