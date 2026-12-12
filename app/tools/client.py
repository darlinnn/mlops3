from urllib.parse import quote

import httpx

from app.config import settings

from tools_service.models import (
    Account,
    ServiceStatus,
    Ticket,
)


class ToolsClient:

    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=settings.tools_base_url,
            timeout=settings.tools_timeout_sec,
            follow_redirects=False,
        )

    @staticmethod
    def _headers(token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
        }

    async def get_account(
            self,
            token: str,
    ) -> Account:

        response = await self.client.get(
            "/account",
            headers=self._headers(token),
        )

        response.raise_for_status()

        return Account.model_validate(
            response.json()
        )

    async def get_service_status(
            self,
            token: str,
            service_id: str,
    ) -> ServiceStatus:

        service_id = quote(
            service_id,
            safe="",
        )

        response = await self.client.get(
            f"/services/{service_id}/status",
            headers=self._headers(token),
        )

        response.raise_for_status()

        return ServiceStatus.model_validate(
            response.json()
        )

    async def get_ticket(
            self,
            token: str,
            ticket_id: str,
    ) -> Ticket:

        ticket_id = quote(
            ticket_id,
            safe="",
        )

        response = await self.client.get(
            f"/tickets/{ticket_id}",
            headers=self._headers(token),
        )

        response.raise_for_status()

        return Ticket.model_validate(
            response.json()
        )

    async def close(self):
        await self.client.aclose()