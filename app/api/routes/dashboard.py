from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.database import get_db
from app.models.user import Role, User
from app.schemas.dashboard import (
    DashboardSummary,
    MonthlyTrend,
    RecentActivityResponse,
    WeeklyTrend,
)
from app.schemas.transaction import FinancialRecordRead
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_dashboard_roles = require_roles(Role.VIEWER, Role.ANALYST, Role.ADMIN)


@router.get("/summary", response_model=DashboardSummary)
def summary(
    db: Session = Depends(get_db),
    _: User = Depends(_dashboard_roles),
    date_from: date | None = None,
    date_to: date | None = None,
) -> DashboardSummary:
    data = dashboard_service.summary(db, date_from=date_from, date_to=date_to)
    return DashboardSummary.model_validate(data)


@router.get("/recent", response_model=RecentActivityResponse)
def recent(
    db: Session = Depends(get_db),
    _: User = Depends(_dashboard_roles),
    limit: int = Query(10, ge=1, le=100),
) -> RecentActivityResponse:
    rows = dashboard_service.recent_activity(db, limit=limit)
    return RecentActivityResponse(items=[FinancialRecordRead.model_validate(r) for r in rows])


@router.get("/trends/monthly", response_model=list[MonthlyTrend])
def trends_monthly(
    db: Session = Depends(get_db),
    _: User = Depends(_dashboard_roles),
    months: int = Query(6, ge=1, le=36),
) -> list[MonthlyTrend]:
    rows = dashboard_service.monthly_trends(db, months=months)
    return [MonthlyTrend.model_validate(r) for r in rows]


@router.get("/trends/weekly", response_model=list[WeeklyTrend])
def trends_weekly(
    db: Session = Depends(get_db),
    _: User = Depends(_dashboard_roles),
    weeks: int = Query(8, ge=1, le=52),
) -> list[WeeklyTrend]:
    rows = dashboard_service.weekly_trends(db, weeks=weeks)
    return [WeeklyTrend.model_validate(r) for r in rows]
