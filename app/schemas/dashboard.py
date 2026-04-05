from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.transaction import FinancialRecordRead


class CategoryTotal(BaseModel):
    category: str
    income: Decimal
    expense: Decimal
    net: Decimal


class MonthlyTrend(BaseModel):
    period: str
    income: Decimal
    expense: Decimal
    net: Decimal


class WeeklyTrend(BaseModel):
    week_start: date
    income: Decimal
    expense: Decimal
    net: Decimal


class DashboardSummary(BaseModel):
    total_income: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    record_count: int
    category_totals: list[CategoryTotal]


class RecentActivityResponse(BaseModel):
    items: list[FinancialRecordRead]
