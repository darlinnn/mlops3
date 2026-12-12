from psycopg.rows import dict_row

from app.database import get_connection
from app.knowledge.models import Identity

from tools_service.models import (
    Account,
    ServiceStatus,
    Ticket,
)


def get_identity(
        user_id: str,
) -> Identity | None:

    sql = """
          SELECT user_id, tenant_id, role
          FROM nimbusdesk.identities
          WHERE user_id = %s \
          """

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(sql, (user_id,))
            row = cursor.fetchone()

    return Identity.model_validate(row) if row else None


def get_account(
        identity: Identity,
) -> Account | None:

    sql = """
          SELECT
              tenant_id,
              name,
              plan,
              region,
              storage_used_gib,
              storage_limit_gib
          FROM nimbusdesk.accounts
          WHERE tenant_id = %s \
          """

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(sql, (identity.tenant_id,))
            row = cursor.fetchone()

    return Account.model_validate(row) if row else None


def get_service_status(
        service_id: str,
        identity: Identity,
) -> ServiceStatus | None:

    sql = """
          SELECT
              s.service_id,
              s.region,
              s.status,
              s.incident_id,
              s.description
          FROM nimbusdesk.service_statuses s

                   JOIN nimbusdesk.accounts a
                        ON a.region = s.region

          WHERE a.tenant_id = %s
            AND s.service_id = %s \
          """

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                sql,
                (identity.tenant_id, service_id),
            )

            row = cursor.fetchone()

    return (
        ServiceStatus.model_validate(row)
        if row else None
    )


def get_ticket(
        ticket_id: str,
        identity: Identity,
) -> Ticket | None:

    sql = """
          SELECT
              ticket_id,
              user_id,
              tenant_id,
              service_id,
              subject,
              description,
              priority,
              status
          FROM nimbusdesk.tickets

          WHERE ticket_id = %s
            AND tenant_id = %s
            AND (
              user_id = %s
                  OR %s = 'operator'
              ) \
          """

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                sql,
                (
                    ticket_id,
                    identity.tenant_id,
                    identity.user_id,
                    identity.role,
                ),
            )

            row = cursor.fetchone()

    return Ticket.model_validate(row) if row else None