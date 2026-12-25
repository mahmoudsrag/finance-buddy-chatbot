"""FastAPI application: expenses CRUD plus a Gemini-backed chat endpoint."""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, timedelta

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from . import llm
from .config import settings
from .db import get_session, init_db
from .models import (
    ChatReply,
    ChatRequest,
    Expense,
    ExpenseCreate,
    ExtractedExpense,
)

@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create tables on startup, release resources on shutdown."""
    init_db()
    yield


app = FastAPI(
    title="Finance Buddy",
    description="Track expenses and talk about your budget with a Gemini-backed assistant.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": settings.model}


@app.post("/expenses", response_model=Expense)
def create_expense(
    payload: ExpenseCreate, session: Session = Depends(get_session)
) -> Expense:
    """Log an expense manually."""
    expense = Expense(**payload.model_dump(exclude_none=True))
    session.add(expense)
    session.commit()
    session.refresh(expense)
    return expense


@app.get("/expenses", response_model=list[Expense])
def list_expenses(
    user_id: str,
    days: int = 30,
    session: Session = Depends(get_session),
) -> list[Expense]:
    """List a user's expenses from the last `days` days."""
    since = date.today() - timedelta(days=days)
    statement = (
        select(Expense)
        .where(Expense.user_id == user_id, Expense.spent_on >= since)
        .order_by(Expense.spent_on.desc())
    )
    return list(session.exec(statement))


@app.get("/summary")
def summary(user_id: str, session: Session = Depends(get_session)) -> dict:
    """Total and per-category totals for the current month."""
    first_of_month = date.today().replace(day=1)
    rows = session.exec(
        select(Expense).where(
            Expense.user_id == user_id, Expense.spent_on >= first_of_month
        )
    ).all()
    totals: dict[str, float] = {}
    for row in rows:
        totals[row.category] = round(totals.get(row.category, 0.0) + row.amount, 2)
    return {
        "month": first_of_month.isoformat(),
        "total": round(sum(totals.values()), 2),
        "by_category": totals,
        "currency": settings.currency,
    }


@app.post("/expenses/extract", response_model=ExtractedExpense)
def extract(message: str) -> ExtractedExpense:
    """Parse a free-text message such as 'coffee 40' into an expense (no save)."""
    data = llm.extract_expense(message)
    return ExtractedExpense(**{k: data.get(k) for k in ("amount", "category", "note")})


@app.post("/chat", response_model=ChatReply)
def chat(payload: ChatRequest, session: Session = Depends(get_session)) -> ChatReply:
    """Chat with the assistant, auto-logging any expense mentioned in the message."""
    logged = 0
    parsed = llm.extract_expense(payload.message)
    if parsed.get("amount"):
        session.add(
            Expense(
                user_id=payload.user_id,
                amount=float(parsed["amount"]),
                category=(parsed.get("category") or "other"),
                note=parsed.get("note"),
            )
        )
        session.commit()
        logged = 1

    month_rows = session.exec(
        select(Expense).where(
            Expense.user_id == payload.user_id,
            Expense.spent_on >= date.today().replace(day=1),
        )
    ).all()
    context = "\n".join(
        f"- {row.spent_on}: {row.amount} {settings.currency} ({row.category})"
        for row in month_rows[-20:]
    )
    messages = [
        {
            "role": "system",
            "content": (
                f"Currency: {settings.currency}. "
                f"Expenses logged this month:\n{context or 'none yet'}"
            ),
        },
        {"role": "user", "content": payload.message},
    ]
    try:
        reply = llm.chat(messages)
    except RuntimeError as exc:  # missing API key
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatReply(reply=reply, expenses_logged=logged)
