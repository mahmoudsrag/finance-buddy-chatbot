"""Database models."""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlmodel import Field, SQLModel


class Expense(SQLModel, table=True):
    """One logged expense."""

    __tablename__ = "expenses"

    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    amount: float = Field(gt=0)
    category: str = Field(index=True, max_length=40)
    note: str | None = Field(default=None, max_length=200)
    spent_on: date = Field(default_factory=date.today)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExpenseCreate(SQLModel):
    """Payload for POST /expenses."""

    user_id: str
    amount: float = Field(gt=0)
    category: str = Field(max_length=40)
    note: str | None = None
    spent_on: date | None = None


class ChatRequest(SQLModel):
    """Payload for POST /chat."""

    user_id: str
    message: str


class ChatReply(SQLModel):
    """Response from POST /chat."""

    reply: str
    expenses_logged: int = 0


class ExtractedExpense(SQLModel):
    """What the model is asked to return when parsing a free-text message."""

    amount: float | None = None
    category: str | None = None
    note: str | None = None
