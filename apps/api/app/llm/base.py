from typing import Any, Protocol

from app.llm.groq import ChatResult


class ChatModel(Protocol):
    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
        response_format: dict[str, Any] | None = None,
        temperature: float | None = None,
        max_completion_tokens: int | None = None,
    ) -> ChatResult: ...
