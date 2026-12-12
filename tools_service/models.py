from typing import Literal

from pydantic import BaseModel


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