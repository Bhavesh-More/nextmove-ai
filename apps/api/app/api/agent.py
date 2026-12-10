import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from app.agents.service import AgentService, AgentTimeoutError, ThreadNotFoundError
from app.api.deps import CurrentUser
from app.core.errors import AppError
from app.llm.errors import (
    LLMAuthError,
    LLMConfigError,
    LLMError,
    LLMRateLimitError,
)

router = APIRouter(prefix="/agent/threads", tags=["agent"])


class ThreadCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ThreadOut(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ThreadList(BaseModel):
    items: list[ThreadOut]


class MessageOut(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    tool_calls: list[dict[str, Any]]
    created_at: datetime


class ThreadDetail(ThreadOut):
    messages: list[MessageOut]


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class TurnOut(BaseModel):
    message_id: uuid.UUID
    reply: str
    tool_calls: list[dict[str, Any]]
    steps: int
    usage: dict[str, int]


def _svc(request: Request) -> AgentService:
    svc: AgentService | None = request.app.state.agent
    if svc is None:
        raise AppError(503, "agent_unavailable", "The assistant is temporarily unavailable")
    return svc


def _thread(c: Any) -> ThreadOut:
    return ThreadOut(id=c.id, title=c.title, created_at=c.created_at, updated_at=c.updated_at)


@router.post("", response_model=ThreadOut, status_code=201)
async def create_thread(request: Request, body: ThreadCreate, user: CurrentUser) -> ThreadOut:
    return _thread(await _svc(request).create_thread(user.id, body.title))


@router.get("", response_model=ThreadList)
async def list_threads(request: Request, user: CurrentUser) -> ThreadList:
    return ThreadList(items=[_thread(c) for c in await _svc(request).list_threads(user.id)])


@router.get("/{thread_id}", response_model=ThreadDetail)
async def get_thread(request: Request, thread_id: uuid.UUID, user: CurrentUser) -> ThreadDetail:
    try:
        conv, msgs = await _svc(request).get_thread(user.id, thread_id)
    except ThreadNotFoundError as exc:
        raise AppError(404, "not_found", "Thread not found") from exc
    return ThreadDetail(
        **_thread(conv).model_dump(),
        messages=[
            MessageOut(id=m.id, role=m.role, content=m.content, tool_calls=list(m.trace), created_at=m.created_at)
            for m in msgs
        ],
    )


@router.post("/{thread_id}/messages", response_model=TurnOut)
async def send_message(
    request: Request, response: Response, thread_id: uuid.UUID, body: MessageIn, user: CurrentUser
) -> TurnOut:
    try:
        res = await _svc(request).send_message(user.id, thread_id, body.content)
    except ThreadNotFoundError as exc:
        raise AppError(404, "not_found", "Thread not found") from exc
    except LLMConfigError as exc:
        raise AppError(503, "llm_not_configured", "The AI provider is not configured on this server") from exc
    except LLMRateLimitError as exc:
        err = AppError(429, "llm_rate_limited", "The AI provider is rate limiting requests; try again shortly")
        err.headers = {"Retry-After": str(int(exc.retry_after))} if exc.retry_after else None
        raise err from exc
    except AgentTimeoutError as exc:
        raise AppError(504, "agent_timeout", "The assistant took too long to respond") from exc
    except LLMAuthError as exc:
        raise AppError(502, "llm_unavailable", "The AI provider is unavailable") from exc
    except LLMError as exc:
        raise AppError(502, "llm_unavailable", "The AI provider is unavailable") from exc
    return TurnOut(
        message_id=res.message_id, reply=res.reply, tool_calls=res.tool_calls, steps=res.steps, usage=res.usage
    )
