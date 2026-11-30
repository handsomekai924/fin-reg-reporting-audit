from decimal import Decimal

from sqlalchemy import func

from ..extensions import db
from ..models.business import (
    CustomerInfo,
    DepositRecord,
    InterbankRecord,
    LoanClassification,
    LoanRecord,
    OffBalanceItem,
)

ZERO = Decimal("0.00")


def _sum(column, *conditions):
    value = (
        db.session.query(func.coalesce(func.sum(column), 0))
        .filter(*conditions)
        .scalar()
    )
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


def aggregate_item(item, period_value, org_code="DEMO001"):
    table = item.source_table
    filter_text = item.source_filter or ""

    if table == "loan_record":
        conditions = [
            LoanRecord.period == period_value,
            LoanRecord.org_code == org_code,
            LoanRecord.status != "WRITTEN_OFF",
        ]
        return _sum(LoanRecord.balance, *conditions)

    if table == "loan_classification":
        conditions = [
            LoanClassification.period == period_value,
            LoanClassification.org_code == org_code,
        ]
        if filter_text.startswith("category="):
            conditions.append(
                LoanClassification.category == filter_text.split("=", 1)[1]
            )
        return _sum(LoanClassification.balance, *conditions)

    if table == "deposit_record":
        conditions = [
            DepositRecord.period == period_value,
            DepositRecord.org_code == org_code,
        ]
        return _sum(DepositRecord.balance, *conditions)

    if table == "interbank_record":
        conditions = [
            InterbankRecord.period == period_value,
            InterbankRecord.org_code == org_code,
        ]
        return _sum(InterbankRecord.balance, *conditions)

    if table == "off_balance_item":
        conditions = [
            OffBalanceItem.period == period_value,
            OffBalanceItem.org_code == org_code,
        ]
        return _sum(OffBalanceItem.amount, *conditions)

    if table == "customer_info":
        count = db.session.query(func.count(CustomerInfo.id)).scalar()
        return Decimal(str(count or 0)).quantize(Decimal("0.01"))

    return ZERO
