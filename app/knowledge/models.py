from typing import Literal

from pydantic import BaseModel


class Document(BaseModel):
    document_id: str
    version: int
    title: str
    text: str
    scope: Literal["public", "tenant", "operator"]
    tenant_id: str | None
    status: Literal["current", "obsolete"]
    source_kind: Literal["manual", "imported_note"]


class Identity(BaseModel):
    user_id: str
    tenant_id: str
    role: Literal["user", "operator"]

class Chunk(BaseModel):
    chunk_id: str
    document_id: str
    version: int
    chunk_index: int
    title: str
    text: str
    scope: Literal["public", "tenant", "operator"]
    tenant_id: str | None
    status: Literal["current", "obsolete"]
    source_kind: Literal["manual", "imported_note"]