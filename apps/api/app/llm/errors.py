class LLMError(Exception):
    """Base class for provider failures. Messages never contain credentials."""


class LLMConfigError(LLMError):
    pass


class LLMAuthError(LLMError):
    pass


class LLMBadRequestError(LLMError):
    pass


class LLMToolCallError(LLMBadRequestError):
    """Groq rejected the model's tool call (it did not match the tool schema). Recoverable by retrying with feedback."""


class LLMModelUnavailableError(LLMError):
    pass


class LLMRateLimitError(LLMError):
    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class LLMServerError(LLMError):
    pass


class LLMTimeoutError(LLMError):
    pass


class LLMResponseError(LLMError):
    """The provider answered but the payload was malformed or violated the requested schema."""
