from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.transaction import RecordType


class FinancialRecordCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    type: RecordType
    category: str = Field(min_length=1, max_length=120)
    occurred_on: date
    notes: str | None = Field(default=None, max_length=4000)


class FinancialRecordUpdate(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0)
    type: RecordType | None = None
    category: str | None = Field(default=None, min_length=1, max_length=120)
    occurred_on: date | None = None
    notes: str | None = Field(default=None, max_length=4000)


class FinancialRecordRead(BaseModel):
    id: int
    amount: Decimal
    type: RecordType
    category: str
    occurred_on: date
    notes: str | None
    created_at: datetime
    created_by_id: int | None

    model_config = {"from_attributes": True}


class TransactionListResponse(BaseModel):
    items: list[FinancialRecordRead]
    total: int
    skip: int
    limit: int
