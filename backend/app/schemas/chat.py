"""Chatbot request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("question cannot be empty")
        return cleaned


class ChatResponse(BaseModel):
    id: int
    question: str
    answer: str
    intent: str
    used_llm: bool
    created_at: datetime


class ChatHistoryItem(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    items: list[ChatHistoryItem]
    total: int
    limit: int
    offset: int
