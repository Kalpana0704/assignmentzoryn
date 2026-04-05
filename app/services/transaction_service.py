from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.transaction import FinancialRecord, RecordType
from app.models.user import User
from app.schemas.transaction import FinancialRecordCreate, FinancialRecordUpdate


class TransactionServiceError(Exception):
    def __init__(self, message: str, code: str = "transaction_error"):
        super().__init__(message)
        self.message = message
        self.code = code


def _base_query(include_deleted: bool) -> Select:
    q = select(FinancialRecord)
    if not include_deleted:
        q = q.where(FinancialRecord.is_deleted.is_(False))
    return q


def create_record(db: Session, data: FinancialRecordCreate, creator: User) -> FinancialRecord:
    rec = FinancialRecord(
        amount=data.amount,
        type=data.type,
        category=data.category.strip(),
        occurred_on=data.occurred_on,
        notes=data.notes,
        created_by_id=creator.id,
        is_deleted=False,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def list_records(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 50,
    type_filter: RecordType | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    include_deleted: bool = False,
) -> tuple[list[FinancialRecord], int]:
    q = _base_query(include_deleted)
    if type_filter is not None:
        q = q.where(FinancialRecord.type == type_filter)
    if category:
        q = q.where(FinancialRecord.category.ilike(f"%{category.strip()}%"))
    if date_from is not None:
        q = q.where(FinancialRecord.occurred_on >= date_from)
    if date_to is not None:
        q = q.where(FinancialRecord.occurred_on <= date_to)

    count_q = select(func.count()).select_from(q.subquery())
    total = int(db.scalar(count_q) or 0)
    rows = db.scalars(q.order_by(FinancialRecord.occurred_on.desc(), FinancialRecord.id.desc()).offset(skip).limit(limit)).all()
    return list(rows), total


def get_record(db: Session, record_id: int, include_deleted: bool = False) -> FinancialRecord | None:
    q = select(FinancialRecord).where(FinancialRecord.id == record_id)
    if not include_deleted:
        q = q.where(FinancialRecord.is_deleted.is_(False))
    return db.scalar(q)


def update_record(db: Session, rec: FinancialRecord, data: FinancialRecordUpdate) -> FinancialRecord:
    if rec.is_deleted:
        raise TransactionServiceError("Cannot update a deleted record", "deleted")
    if data.amount is not None:
        rec.amount = data.amount
    if data.type is not None:
        rec.type = data.type
    if data.category is not None:
        rec.category = data.category.strip()
    if data.occurred_on is not None:
        rec.occurred_on = data.occurred_on
    if data.notes is not None:
        rec.notes = data.notes
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def soft_delete_record(db: Session, rec: FinancialRecord) -> None:
    if rec.is_deleted:
        raise TransactionServiceError("Record already deleted", "already_deleted")
    rec.is_deleted = True
    db.add(rec)
    db.commit()
