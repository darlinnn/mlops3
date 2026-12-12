import secrets

import httpx

from app.config import settings


BASE_URL = "http://127.0.0.1:8001"


def main():
    key = f"timeout-test-{secrets.token_hex(8)}"

    headers = {
        "Authorization": f"Bearer {settings.token_alice}",
        "X-Tools-Write-Token": settings.tools_write_token,
        "Idempotency-Key": key,
    }

    payload = {
        "service_id": "upload",
        "subject": "Timeout recovery test",
        "description": "Simulate timeout after database commit",
        "priority": "P2",
    }

    print(f"Idempotency key: {key}")

    # First request: simulate lost response.
    try:
        response = httpx.post(
            f"{BASE_URL}/tickets",
            headers={
                **headers,
                "X-Test-Fault": "timeout_after_commit",
            },
            json=payload,
            timeout=1.0,
        )

    except httpx.ReadTimeout:
        print("PASS: client received expected timeout")

    else:
        raise AssertionError(
            f"Expected timeout, got HTTP {response.status_code}"
        )

    # Retry without fault injection.
    response = httpx.post(
        f"{BASE_URL}/tickets",
        headers=headers,
        json=payload,
        timeout=10.0,
    )

    response.raise_for_status()

    ticket = response.json()
    ticket_id = ticket["ticket_id"]

    print(f"Recovered ticket: {ticket_id}")

    # Repeat to verify the same ticket is returned.
    repeated = httpx.post(
        f"{BASE_URL}/tickets",
        headers=headers,
        json=payload,
        timeout=10.0,
    )

    repeated.raise_for_status()

    assert repeated.json()["ticket_id"] == ticket_id

    print("PASS: retry returned the same ticket")

    # Verify ticket is accessible through the read API.
    result = httpx.get(
        f"{BASE_URL}/tickets/{ticket_id}",
        headers={
            "Authorization": headers["Authorization"],
        },
        timeout=10.0,
    )

    result.raise_for_status()

    assert result.json()["ticket_id"] == ticket_id

    print("PASS: ticket exists in business storage")
    print("TIMEOUT RECOVERY TEST PASSED")


if __name__ == "__main__":
    main()