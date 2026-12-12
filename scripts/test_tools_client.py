import asyncio

from app.config import settings
from app.tools.client import ToolsClient


async def main():
    client = ToolsClient()

    try:
        account = await client.get_account(
            settings.token_alice
        )

        assert account.tenant_id == "aurora"
        assert account.plan == "Team"

        print("PASS: get_account")
        print(account.model_dump_json(indent=2))

        service = await client.get_service_status(
            settings.token_alice,
            "upload",
        )

        assert service.region == "eu"
        assert service.status == "degraded"
        assert service.incident_id == "INC-17"

        print("\nPASS: get_service_status")
        print(service.model_dump_json(indent=2))

        ticket = await client.get_ticket(
            settings.token_alice,
            "T100",
        )

        assert ticket.user_id == "alice"
        assert ticket.tenant_id == "aurora"

        print("\nPASS: get_ticket")
        print(ticket.model_dump_json(indent=2))

        print("\nTOOLS CLIENT TEST PASSED")

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())