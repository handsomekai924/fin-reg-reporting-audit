from datetime import datetime, timezone

from ..extensions import db


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LoanRecord(db.Model):
    __tablename__ = "loan_record"

    id = db.Column(db.Integer, primary_key=True)
    org_code = db.Column(db.String(32), nullable=False, index=True)
    period = db.Column(db.String(16), nullable=False, index=True)
    customer_id = db.Column(db.String(32), nullable=False)
    product_type = db.Column(db.String(32), nullable=False, default="GENERAL")
    balance = db.Column(db.Numeric(18, 2), nullable=False, default=0)
    status = db.Column(db.String(16), nullable=False, default="NORMAL")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)


class DepositRecord(db.Model):
    __tablename__ = "deposit_record"

    id = db.Column(db.Integer, primary_key=True)
    org_code = db.Column(db.String(32), nullable=False, index=True)
    period = db.Column(db.String(16), nullable=False, index=True)
    customer_id = db.Column(db.String(32), nullable=False)
    product_type = db.Column(db.String(32), nullable=False, default="DEMAND")
    balance = db.Column(db.Numeric(18, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)


class InterbankRecord(db.Model):
    __tablename__ = "interbank_record"

    id = db.Column(db.Integer, primary_key=True)
    org_code = db.Column(db.String(32), nullable=False, index=True)
    period = db.Column(db.String(16), nullable=False, index=True)
    counterparty = db.Column(db.String(64), nullable=False, default="")
    direction = db.Column(db.String(8), nullable=False, default="ASSET")
    balance = db.Column(db.Numeric(18, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)


class OffBalanceItem(db.Model):
    __tablename__ = "off_balance_item"

    id = db.Column(db.Integer, primary_key=True)
    org_code = db.Column(db.String(32), nullable=False, index=True)
    period = db.Column(db.String(16), nullable=False, index=True)
    item_name = db.Column(db.String(64), nullable=False, default="")
    amount = db.Column(db.Numeric(18, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)


class CustomerInfo(db.Model):
    __tablename__ = "customer_info"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.String(32), nullable=False, unique=True)
    name = db.Column(db.String(64), nullable=False, default="")
    industry = db.Column(db.String(32), nullable=False, default="")
    scale = db.Column(db.String(16), nullable=False, default="SMALL")


class LoanClassification(db.Model):
    __tablename__ = "loan_classification"

    id = db.Column(db.Integer, primary_key=True)
    org_code = db.Column(db.String(32), nullable=False, index=True)
    period = db.Column(db.String(16), nullable=False, index=True)
    loan_id = db.Column(db.String(32), nullable=False)
    category = db.Column(db.String(16), nullable=False, default="NORMAL")
    balance = db.Column(db.Numeric(18, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
