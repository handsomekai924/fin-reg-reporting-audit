from datetime import datetime, timezone

from ..extensions import db

FREQUENCIES = ("MONTHLY", "QUARTERLY", "SEMIANNUAL", "YEARLY")
TEMPLATE_STATUSES = ("DRAFT", "PUBLISHED", "DEPRECATED")


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ReportTemplate(db.Model):
    __tablename__ = "report_template"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), nullable=False, index=True)
    name = db.Column(db.String(128), nullable=False)
    regulator = db.Column(db.String(64), nullable=False, default="")
    frequency = db.Column(db.String(16), nullable=False, default="MONTHLY")
    version = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(16), nullable=False, default="DRAFT", index=True)
    effective_from = db.Column(db.Date)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow
    )

    items = db.relationship(
        "TemplateItem",
        back_populates="template",
        cascade="all, delete-orphan",
        order_by="TemplateItem.sort_order",
    )

    __table_args__ = (
        db.UniqueConstraint("code", "version", name="uq_template_code_version"),
    )

    def to_dict(self, with_items=False):
        data = {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "regulator": self.regulator,
            "frequency": self.frequency,
            "version": self.version,
            "status": self.status,
            "effective_from": self.effective_from.isoformat()
            if self.effective_from
            else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if with_items:
            data["items"] = [item.to_dict() for item in self.items]
        return data


class DataItem(db.Model):
    __tablename__ = "data_item"

    id = db.Column(db.Integer, primary_key=True)
    item_code = db.Column(db.String(64), nullable=False, unique=True, index=True)
    name = db.Column(db.String(128), nullable=False)
    data_type = db.Column(db.String(16), nullable=False, default="DECIMAL")
    unit = db.Column(db.String(16), nullable=False, default="")
    caliber = db.Column(db.Text, nullable=False, default="")
    formula = db.Column(db.Text, nullable=False, default="")
    source_table = db.Column(db.String(64), nullable=False, default="")
    source_field = db.Column(db.String(64), nullable=False, default="")
    source_filter = db.Column(db.String(255), nullable=False, default="")
    version = db.Column(db.Integer, nullable=False, default=1)
    effective_from = db.Column(db.Date)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow
    )

    def to_dict(self):
        return {
            "id": self.id,
            "item_code": self.item_code,
            "name": self.name,
            "data_type": self.data_type,
            "unit": self.unit,
            "caliber": self.caliber,
            "formula": self.formula,
            "source_table": self.source_table,
            "source_field": self.source_field,
            "source_filter": self.source_filter,
            "version": self.version,
            "effective_from": self.effective_from.isoformat()
            if self.effective_from
            else None,
        }


class TemplateItem(db.Model):
    __tablename__ = "template_item"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(
        db.Integer, db.ForeignKey("report_template.id", ondelete="CASCADE"), nullable=False
    )
    data_item_id = db.Column(
        db.Integer, db.ForeignKey("data_item.id"), nullable=False, index=True
    )
    item_code = db.Column(db.String(64), nullable=False)
    required = db.Column(db.Boolean, nullable=False, default=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    snapshot = db.Column(db.JSON, nullable=True)

    template = db.relationship("ReportTemplate", back_populates="items")
    data_item = db.relationship("DataItem", lazy="joined")

    __table_args__ = (
        db.UniqueConstraint("template_id", "item_code", name="uq_item_template_code"),
    )

    def _field(self, key, default=None):
        if self.snapshot:
            value = self.snapshot.get(key)
            return default if value is None else value
        if self.data_item is not None:
            value = getattr(self.data_item, key, None)
            return default if value is None else value
        return default

    @property
    def name(self):
        return self._field("name", "")

    @property
    def data_type(self):
        return self._field("data_type", "DECIMAL")

    @property
    def unit(self):
        return self._field("unit", "")

    @property
    def caliber(self):
        return self._field("caliber", "")

    @property
    def formula(self):
        return self._field("formula", "")

    @property
    def source_table(self):
        return self._field("source_table", "")

    @property
    def source_field(self):
        return self._field("source_field", "")

    @property
    def source_filter(self):
        return self._field("source_filter", "")

    @property
    def effective_from(self):
        return self._field("effective_from")

    def to_dict(self):
        data = self.snapshot or (self.data_item.to_dict() if self.data_item else {})
        return {
            "id": self.id,
            "template_id": self.template_id,
            "data_item_id": self.data_item_id,
            "item_code": self.item_code,
            "required": self.required,
            "sort_order": self.sort_order,
            "item_version": data.get("version"),
            "name": data.get("name", ""),
            "data_type": data.get("data_type", "DECIMAL"),
            "unit": data.get("unit", ""),
            "caliber": data.get("caliber", ""),
            "formula": data.get("formula", ""),
            "source_table": data.get("source_table", ""),
            "source_field": data.get("source_field", ""),
            "source_filter": data.get("source_filter", ""),
            "effective_from": data.get("effective_from"),
        }


class ReportingPeriod(db.Model):
    __tablename__ = "reporting_period"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(
        db.Integer, db.ForeignKey("report_template.id", ondelete="CASCADE"), nullable=False
    )
    period_type = db.Column(db.String(16), nullable=False)
    period_value = db.Column(db.String(16), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    deadline = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(16), nullable=False, default="OPEN")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    __table_args__ = (
        db.UniqueConstraint("template_id", "period_value", name="uq_period_template_value"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "template_id": self.template_id,
            "period_type": self.period_type,
            "period_value": self.period_value,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "deadline": self.deadline.isoformat(),
            "status": self.status,
        }
