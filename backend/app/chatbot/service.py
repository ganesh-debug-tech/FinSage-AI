"""Chat orchestration: route, compute, optionally rephrase, persist."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.chatbot import llm
from app.chatbot.intents import detect_intent
from app.chatbot.tools import run_tool
from app.models import ChatHistory
from app.services.transaction_service import get_available_categories


def ask_question(
    db: Session, user_id: int, question: str
) -> tuple[ChatHistory, str, bool]:
    """Answer a question from verified records and store the exchange.

    Returns ``(history_record, intent, used_llm)``.
    """
    categories = get_available_categories(db, user_id)["expense_categories"]
    intent = detect_intent(question, categories)
    result = run_tool(db, user_id, intent)

    # Keep scope guardrails deterministic: never let the LLM rephrase refusals or
    # guidance, so a crafted question cannot steer it off-topic.
    if result.intent in {"out_of_scope", "unknown", "help"}:
        polished = None
    else:
        polished = llm.rephrase(
            question=question,
            answer=result.answer,
            facts=result.facts,
            intent=result.intent,
        )
    answer = polished or result.answer

    record = ChatHistory(user_id=user_id, message=question, response=answer)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record, result.intent, polished is not None


def get_history(
    db: Session, user_id: int, limit: int, offset: int
) -> tuple[list[ChatHistory], int]:
    items = list(
        db.scalars(
            select(ChatHistory)
            .where(ChatHistory.user_id == user_id)
            .order_by(ChatHistory.created_at.desc(), ChatHistory.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    total = (
        db.scalar(
            select(func.count(ChatHistory.id)).where(
                ChatHistory.user_id == user_id
            )
        )
        or 0
    )
    return items, total
