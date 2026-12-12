from uuid import UUID

from pydantic import BaseModel


class MemoryItem(BaseModel):
    memory_id: UUID
    version: int
    text: str


class MemorySearchResult(MemoryItem):
    score: float


class MemoryNotFound(Exception):
    pass