from typing import Protocol


class ResumeQueue(Protocol):
    def enqueue_resume_parse(self, resume_id: str) -> None: ...
