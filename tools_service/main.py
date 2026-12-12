from fastapi import Depends, FastAPI, HTTPException

from app.database import get_connection
from app.knowledge.models import Identity
from tools_service.auth import authenticate

from tools_service.models import (
    Account,
    ServiceStatus,
    Ticket,
)
import secrets

from fastapi import Header

from app.config import settings
from tools_service.models import CreateTicketRequest

from tools_service import repository


app = FastAPI(
    title="NimbusDesk Tools API",
    version="0.1.0",
)


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")

        return {
            "status": "ok",
            "database": "ok",
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )


@app.get("/account", response_model=Account)
def account(
        identity: Identity = Depends(authenticate),
):
    result = repository.get_account(identity)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        )

    return result


@app.get(
    "/services/{service_id}/status",
    response_model=ServiceStatus,
)
def service_status(
        service_id: str,
        identity: Identity = Depends(authenticate),
):
    result = repository.get_service_status(
        service_id,
        identity,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found",
        )

    return result


@app.get(
    "/tickets/{ticket_id}",
    response_model=Ticket,
)
def ticket(
        ticket_id: str,
        identity: Identity = Depends(authenticate),
):
    result = repository.get_ticket(
        ticket_id,
        identity,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    return result

@app.post("/tickets", response_model=Ticket)
def create_ticket(
        request: CreateTicketRequest,

        idempotency_key: str = Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
        ),

        write_token: str = Header(
            default="",
            alias="X-Tools-Write-Token",
        ),

        identity: Identity = Depends(authenticate),
):

    expected_token = settings.tools_write_token

    if not expected_token or not secrets.compare_digest(
            write_token.encode(),
            expected_token.encode(),
    ):
        raise HTTPException(
            status_code=403,
            detail="Write operation is not authorized",
        )

    try:
        return repository.create_ticket(
            request=request,
            identity=identity,
            idempotency_key=idempotency_key,
        )

    except repository.IdempotencyConflict:
        raise HTTPException(
            status_code=409,
            detail=(
                "Idempotency key already used "
                "with different request content"
            ),
        )

    except repository.UnknownService:
        raise HTTPException(
            status_code=404,
            detail="Service not found",
        )