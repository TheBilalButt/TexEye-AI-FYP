from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class RollRegisterIn(BaseModel):
    """UC-12 step 1: article number, lot number, length and width. No other mandatory fields."""
    article_no: str = Field(min_length=1, max_length=50)
    lot_no: str = Field(min_length=1, max_length=50)
    length_m: Decimal = Field(gt=0, le=100000, max_digits=9, decimal_places=2)
    width_cm: Decimal = Field(gt=0, le=1000, max_digits=7, decimal_places=2)

    @field_validator("article_no", "lot_no", mode="before")
    @classmethod
    def _strip(cls, v):
        if isinstance(v, str):
            v = v.strip()
        return v


class RollHistoryOut(BaseModel):
    history_id: int
    type: str
    old_value: str | None
    new_value: str | None
    changed_at: datetime
    changed_by_name: str | None


class RollOut(BaseModel):
    roll_id: int
    roll_code: str
    article_no: str
    lot_no: str
    length_m: Decimal
    width_cm: Decimal
    status: str
    status_label: str
    result: str | None            # derived from the latest inspection's RESULT; never stored
    result_label: str | None
    added_at: datetime
    added_by_name: str | None


class RollDetailOut(RollOut):
    history: list[RollHistoryOut]
