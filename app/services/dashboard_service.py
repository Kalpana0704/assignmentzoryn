from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.transaction import FinancialRecord, RecordType


def _active_filter():
    return FinancialRecord.is_deleted.is_(False)


def _date_clause(date_from: date | None, date_to: date | None):
    clauses = [_active_filter()]
    if date_from is not None:
        clauses.append(FinancialRecord.occurred_on >= date_from)
    if date_to is not None:
        clauses.append(FinancialRecord.occurred_on <= date_to)
    return clauses


def summary(db: Session, date_from: date | None = None, date_to: date | None = None) -> dict:
    clauses = _date_clause(date_from, date_to)
    income_q = select(func.coalesce(func.sum(FinancialRecord.amount), 0)).where(
        *clauses,
        FinancialRecord.type == RecordType.INCOME,
    )
    expense_q = select(func.coalesce(func.sum(FinancialRecord.amount), 0)).where(
        *clauses,
        FinancialRecord.type == RecordType.EXPENSE,
    )
    count_q = select(func.count()).select_from(FinancialRecord).where(*clauses)

    total_income = Decimal(db.scalar(income_q) or 0)
    total_expenses = Decimal(db.scalar(expense_q) or 0)
    record_count = int(db.scalar(count_q) or 0)

    cat_rows = db.execute(
        select(FinancialRecord.category, FinancialRecord.type, func.sum(FinancialRecord.amount))
        .where(*clauses)
        .group_by(FinancialRecord.category, FinancialRecord.type)
    ).all()

    by_cat: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0)})
    for category, rtype, total in cat_rows:
        key = "income" if rtype == RecordType.INCOME else "expense"
        by_cat[category][key] = Decimal(total or 0)

    category_totals = []
    for category, vals in sorted(by_cat.items()):
        income = vals["income"]
        expense = vals["expense"]
        category_totals.append(
            {
                "category": category,
                "income": income,
                "expense": expense,
                "net": income - expense,
            }
        )

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_balance": total_income - total_expenses,
        "record_count": record_count,
        "category_totals": category_totals,
    }


def recent_activity(db: Session, limit: int = 10) -> list[FinancialRecord]:
    q = (
        select(FinancialRecord)
        .where(_active_filter())
        .order_by(FinancialRecord.occurred_on.desc(), FinancialRecord.id.desc())
        .limit(limit)
    )
    return list(db.scalars(q).all())


def monthly_trends(db: Session, months: int = 6) -> list[dict]:
    if months < 1 or months > 36:
        months = 6
    end = date.today().replace(day=1)
    start_year = end.year
    start_month = end.month - (months - 1)
    while start_month < 1:
        start_month += 12
        start_year -= 1
    start = date(start_year, start_month, 1)

    rows = db.execute(
        select(
            func.strftime("%Y-%m", FinancialRecord.occurred_on).label("period"),
            FinancialRecord.type,
            func.sum(FinancialRecord.amount),
        )
        .where(_active_filter(), FinancialRecord.occurred_on >= start)
        .group_by("period", FinancialRecord.type)
        .order_by("period")
    ).all()

    by_period: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0)})
    for period, rtype, total in rows:
        key = "income" if rtype == RecordType.INCOME else "expense"
        by_period[period][key] = Decimal(total or 0)

    out = []
    for period in sorted(by_period.keys()):
        vals = by_period[period]
        inc = vals["income"]
        exp = vals["expense"]
        out.append({"period": period, "income": inc, "expense": exp, "net": inc - exp})
    return out


def weekly_trends(db: Session, weeks: int = 8) -> list[dict]:
    if weeks < 1 or weeks > 52:
        weeks = 8
    today = date.today()
    start = today - timedelta(weeks=weeks)
    start_monday = start - timedelta(days=start.weekday())

    rows = db.execute(
        select(FinancialRecord.occurred_on, FinancialRecord.type, FinancialRecord.amount).where(
            _active_filter(),
            FinancialRecord.occurred_on >= start_monday,
        )
    ).all()

    buckets: dict[date, dict[str, Decimal]] = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0)})
    for occurred_on, rtype, amount in rows:
        week_start = occurred_on - timedelta(days=occurred_on.weekday())
        key = "income" if rtype == RecordType.INCOME else "expense"
        buckets[week_start][key] += Decimal(amount or 0)

    out = []
    for week_start in sorted(buckets.keys()):
        vals = buckets[week_start]
        inc = vals["income"]
        exp = vals["expense"]
        out.append({"week_start": week_start, "income": inc, "expense": exp, "net": inc - exp})
    return out
