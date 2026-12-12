from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict, Field

class Account(BaseModel):
    tenant_id: str
    name: str
    plan: str
    region: str
    storage_used_gib: float
    storage_limit_gib: float


class ServiceStatus(BaseModel):
    service_id: str
    region: str
    status: Literal[
        "operational",
        "degraded",
        "outage",
    ]
    incident_id: str | None
    description: str


class Ticket(BaseModel):
    ticket_id: str
    user_id: str
    tenant_id: str
    service_id: str
    subject: str
    description: str
    priority: Literal["P1", "P2", "P3"]
    status: Literal["open", "in_progress", "closed"]

class CreateTicketRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    service_id: str = Field(
        min_length=1,
        max_length=100,
    )

    subject: str = Field(
        min_length=1,
        max_length=200,
    )

    description: str = Field(
        min_length=1,
        max_length=5000,
    )

    priority: Literal["P1", "P2", "P3"]