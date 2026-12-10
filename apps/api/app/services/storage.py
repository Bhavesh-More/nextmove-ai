import uuid
from pathlib import Path
from typing import Protocol


class FileStorage(Protocol):
    async def save(self, user_id: uuid.UUID, data: bytes) -> str: ...
    async def read(self, key: str) -> bytes: ...


class LocalFileStorage:
    """Private local storage. Keys are server-generated; client filenames never touch the path."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    async def save(self, user_id: uuid.UUID, data: bytes) -> str:
        key = f"{user_id}/{uuid.uuid4().hex}.pdf"
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    async def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("invalid storage key")
        return path
