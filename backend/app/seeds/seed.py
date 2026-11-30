import argparse
import random
from datetime import date

from app import create_app
from app.extensions import db
from app.models.business import (
    CustomerInfo,
    DepositRecord,
    InterbankRecord,
    LoanClassification,
    LoanRecord,
    OffBalanceItem,
)

CATEGORIES = ["NORMAL", "SPECIAL_MENTION", "SUBSTANDARD", "DOUBTFUL", "LOSS"]
INDUSTRIES = ["制造业", "批发零售", "建筑业", "交通运输", "信息技术"]
PRODUCTS = ["GENERAL", "MORTGAGE", "CREDIT_CARD"]


def _periods(year, count):
    periods = []
    for month in range(1, count + 1):
        periods.append(f"{year}-{month:02d}")
    return periods


def seed(periods_count=12, year=2026, rows=30, random_seed=42):
    rng = random.Random(random_seed)
    periods = _periods(year, periods_count)
    org = "DEMO001"

    for index in range(rows):
        customer_id = f"C{index:05d}"
        if not CustomerInfo.query.filter_by(customer_id=customer_id).first():
            db.session.add(
                CustomerInfo(
                    customer_id=customer_id,
                    name=f"客户{index:03d}",
                    industry=INDUSTRIES[index % len(INDUSTRIES)],
                    scale=["SMALL", "MEDIUM", "LARGE"][index % 3],
                )
            )

    for period in periods:
        for index in range(rows):
            balance = round(rng.uniform(100_000, 5_000_000), 2)
            loan_id = f"LN{period.replace('-', '')}{index:04d}"
            status = "WRITTEN_OFF" if index % 17 == 0 else "NORMAL"
            db.session.add(
                LoanRecord(
                    org_code=org,
                    period=period,
                    customer_id=f"C{index:05d}",
                    product_type=PRODUCTS[index % len(PRODUCTS)],
                    balance=balance,
                    status=status,
                )
            )
            db.session.add(
                LoanClassification(
                    org_code=org,
                    period=period,
                    loan_id=loan_id,
                    category=CATEGORIES[index % len(CATEGORIES)],
                    balance=balance,
                )
            )
            db.session.add(
                DepositRecord(
                    org_code=org,
                    period=period,
                    customer_id=f"C{index:05d}",
                    product_type=["DEMAND", "TIME"][index % 2],
                    balance=round(rng.uniform(50_000, 3_000_000), 2),
                )
            )
            db.session.add(
                InterbankRecord(
                    org_code=org,
                    period=period,
                    counterparty=f"BANK{index % 5:02d}",
                    direction=["ASSET", "LIABILITY"][index % 2],
                    balance=round(rng.uniform(200_000, 8_000_000), 2),
                )
            )
            db.session.add(
                OffBalanceItem(
                    org_code=org,
                    period=period,
                    item_name=["保函", "信用证", "承诺"][index % 3],
                    amount=round(rng.uniform(10_000, 1_000_000), 2),
                )
            )

    db.session.commit()
    return {"periods": len(periods), "rows": rows, "org": org}


def main():
    parser = argparse.ArgumentParser(description="生成模拟业务数据")
    parser.add_argument("--periods", type=int, default=12)
    parser.add_argument("--year", type=int, default=date.today().year)
    parser.add_argument("--rows", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        db.create_all()
        result = seed(args.periods, args.year, args.rows, args.seed)
        print(f"生成模拟数据完成：{result}")


if __name__ == "__main__":
    main()
