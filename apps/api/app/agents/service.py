import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.context import Services
from app.agents.graph import build_graph
from app.agents.tools import ToolRegistry
from app.llm.base import ChatModel
from app.models import Conversation, ConversationMessage

logger = logging.getLogger("nextmove.agent")

DEFAULT_TITLE = "New conversation"
TURN_TIMEOUT_S = 90.0


class ThreadNotFoundError(LookupError):
    pass


class AgentTimeoutError(RuntimeError):
    pass


@dataclass
class TurnResult:
    reply: str
    tool_calls: list[dict[str, Any]]
    steps: int
    usage: dict[str, int]
    message_id: uuid.UUID
    extra: dict[str, Any] = field(default_factory=dict)


class AgentService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        llm: ChatModel,
        registry: ToolRegistry,
        services: Services,
        checkpointer: Any,
        max_steps: int = 6,
    ) -> None:
        self._sf = session_factory
        self._graph = build_graph(llm, registry, services, checkpointer, max_steps)

    # ---- threads ------------------------------------------------------------------------
    async def create_thread(self, user_id: uuid.UUID, title: str | None = None) -> Conversation:
        async with self._sf() as s:
            conv = Conversation(user_id=user_id, title=(title or DEFAULT_TITLE)[:200])
            s.add(conv)
            await s.commit()
            return conv

    async def list_threads(self, user_id: uuid.UUID) -> list[Conversation]:
        async with self._sf() as s:
            rows = await s.execute(
                select(Conversation).where(Conversation.user_id == user_id).order_by(Conversation.updated_at.desc())
            )
            return list(rows.scalars())

    async def get_thread(
        self, user_id: uuid.UUID, thread_id: uuid.UUID
    ) -> tuple[Conversation, list[ConversationMessage]]:
        async with self._sf() as s:
            conv = await self._owned(s, user_id, thread_id)
            msgs = (
                await s.execute(
                    select(ConversationMessage).where(ConversationMessage.conversation_id == thread_id)
                    .order_by(ConversationMessage.created_at, ConversationMessage.role.desc())
                )
            ).scalars()  # fmt: skip
            return conv, list(msgs)

    @staticmethod
    async def _owned(s: AsyncSession, user_id: uuid.UUID, thread_id: uuid.UUID) -> Conversation:
        conv = (
            await s.execute(select(Conversation).where(Conversation.id == thread_id, Conversation.user_id == user_id))
        ).scalar_one_or_none()
        if conv is None:
            raise ThreadNotFoundError(str(thread_id))
        return conv

    # ---- a turn -------------------------------------------------------------------------
    async def send_message(self, user_id: uuid.UUID, thread_id: uuid.UUID, content: str) -> TurnResult:
        async with self._sf() as s:
            conv = await self._owned(s, user_id, thread_id)
            s.add(ConversationMessage(conversation_id=thread_id, role="user", content=content))
            if conv.title == DEFAULT_TITLE:
                conv.title = " ".join(content.split())[:60] or DEFAULT_TITLE
            await s.commit()

        config = {"configurable": {"thread_id": str(thread_id), "user_id": str(user_id)}}
        turn_input = {
            "messages": [{"role": "user", "content": content}],
            "steps": 0,
            "trace": [],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            "arg_errors": {},
        }
        try:
            graph: Any = self._graph
            final = await asyncio.wait_for(graph.ainvoke(turn_input, config), timeout=TURN_TIMEOUT_S)
        except TimeoutError as exc:
            raise AgentTimeoutError("The agent took too long to respond") from exc

        reply = str(final["messages"][-1].get("content") or "")
        async with self._sf() as s:
            row = ConversationMessage(
                conversation_id=thread_id, role="assistant", content=reply, trace=final["trace"], usage=final["usage"]
            )
            s.add(row)
            await s.execute(update(Conversation).where(Conversation.id == thread_id).values(title=Conversation.title))
            await s.commit()
            message_id = row.id
        logger.info("agent turn thread=%s steps=%d tools=%d", thread_id, final["steps"], len(final["trace"]))
        return TurnResult(reply, final["trace"], final["steps"], final["usage"], message_id)
