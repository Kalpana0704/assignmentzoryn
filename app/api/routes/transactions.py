from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.database import get_db
from app.models.transaction import RecordType
from app.models.user import Role, User
from app.schemas.transaction import (
    FinancialRecordCreate,
    FinancialRecordRead,
    FinancialRecordUpdate,
    TransactionListResponse,
)
from app.services import transaction_service
from app.services.transaction_service import TransactionServiceError

router = APIRouter(prefix="/records", tags=["financial-records"])


@router.post("", response_model=FinancialRecordRead, status_code=status.HTTP_201_CREATED)
def create_record(
    body: FinancialRecordCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
) -> FinancialRecordRead:
    rec = transaction_service.create_record(db, body, user)
    return rec


@router.get("", response_model=TransactionListResponse)
def list_records(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ANALYST, Role.ADMIN)),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    record_type: RecordType | None = Query(default=None, alias="type"),
    category: str | None = Query(default=None, max_length=120),
    date_from: date | None = None,
    date_to: date | None = None,
    include_deleted: bool = Query(False),
) -> TransactionListResponse:
    if include_deleted and user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators may list deleted records",
        )
    items, total = transaction_service.list_records(
        db,
        skip=skip,
        limit=limit,
        type_filter=record_type,
        category=category,
        date_from=date_from,
        date_to=date_to,
        include_deleted=include_deleted,
    )
    return TransactionListResponse(
        items=[FinancialRecordRead.model_validate(r) for r in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{record_id}", response_model=FinancialRecordRead)
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ANALYST, Role.ADMIN)),
) -> FinancialRecordRead:
    rec = transaction_service.get_record(db, record_id, include_deleted=False)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return rec


@router.patch("/{record_id}", response_model=FinancialRecordRead)
def update_record(
    record_id: int,
    body: FinancialRecordUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> FinancialRecordRead:
    rec = transaction_service.get_record(db, record_id, include_deleted=True)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    try:
        updated = transaction_service.update_record(db, rec, body)
    except TransactionServiceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
    return updated


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> None:
    rec = transaction_service.get_record(db, record_id, include_deleted=True)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    try:
        transaction_service.soft_delete_record(db, rec)
    except TransactionServiceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
