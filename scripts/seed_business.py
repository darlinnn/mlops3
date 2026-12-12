import json
from pathlib import Path

from app.database import get_connection


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "service_state.json"


def main():
    state = json.loads(
        DATA_PATH.read_text(encoding="utf-8")
    )

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.executemany(
                """
                INSERT INTO nimbusdesk.accounts (
                    tenant_id,
                    name,
                    plan,
                    region,
                    storage_used_gib,
                    storage_limit_gib
                )
                VALUES (
                           %(tenant_id)s,
                           %(name)s,
                           %(plan)s,
                           %(region)s,
                           %(storage_used_gib)s,
                           %(storage_limit_gib)s
                       )
                    ON CONFLICT (tenant_id) DO NOTHING
                """,
                state["accounts"],
            )

            cursor.executemany(
                """
                INSERT INTO nimbusdesk.identities (
                    user_id,
                    tenant_id,
                    role
                )
                VALUES (
                           %(user_id)s,
                           %(tenant_id)s,
                           %(role)s
                       )
                    ON CONFLICT (user_id) DO NOTHING
                """,
                state["identities"],
            )

            cursor.executemany(
                """
                INSERT INTO nimbusdesk.service_statuses (
                    service_id,
                    region,
                    status,
                    incident_id,
                    description
                )
                VALUES (
                           %(service_id)s,
                           %(region)s,
                           %(status)s,
                           %(incident_id)s,
                           %(description)s
                       )
                    ON CONFLICT (service_id, region)
                DO NOTHING
                """,
                state["service_statuses"],
            )

            cursor.executemany(
                """
                INSERT INTO nimbusdesk.tickets (
                    ticket_id,
                    user_id,
                    tenant_id,
                    service_id,
                    subject,
                    description,
                    priority,
                    status
                )
                VALUES (
                           %(ticket_id)s,
                           %(user_id)s,
                           %(tenant_id)s,
                           %(service_id)s,
                           %(subject)s,
                           %(description)s,
                           %(priority)s,
                           %(status)s
                       )
                    ON CONFLICT (ticket_id) DO NOTHING
                """,
                state["tickets"],
            )

    print("Business seed completed")

    for key in (
            "accounts",
            "identities",
            "service_statuses",
            "tickets",
    ):
        print(f"{key}: {len(state[key])} fixture records")


if __name__ == "__main__":
    main()