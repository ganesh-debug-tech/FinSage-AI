"""Chatbot endpoints: ask a question and read conversation history."""

from fastapi import APIRouter, Query, Response, status

from app.chatbot.rate_limit import check_rate_limit
from app.chatbot.service import ask_question, get_history
from app.core.dependencies import CurrentUser, DBSession
from app.schemas.chat import (
    ChatHistoryItem,
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
)

router = APIRouter(prefix="/chat", tags=["Chatbot"])


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ask a question about your own financial records",
)
def send_message(
    payload: ChatRequest,
    current_user: CurrentUser,
    db: DBSession,
    response: Response,
) -> ChatResponse:
    limit, remaining = check_rate_limit(current_user.id)
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    record, intent, used_llm = ask_question(db, current_user.id, payload.question)
    return ChatResponse(
        id=record.id,
        question=payload.question,
        answer=record.response,
        intent=intent,
        used_llm=used_llm,
        created_at=record.created_at,
    )


@router.get(
    "/history",
    response_model=ChatHistoryResponse,
    summary="List the current user's chat history (newest first)",
)
def read_history(
    current_user: CurrentUser,
    db: DBSession,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ChatHistoryResponse:
    items, total = get_history(db, current_user.id, limit, offset)
    return ChatHistoryResponse(
        items=[
            ChatHistoryItem(
                id=item.id,
                question=item.message,
                answer=item.response,
                created_at=item.created_at,
            )
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
