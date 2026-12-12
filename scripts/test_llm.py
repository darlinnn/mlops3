import asyncio

from app.llm.client import LLMClient


async def main():
    client = LLMClient()

    try:
        response = await client.complete(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты помощник службы поддержки "
                        "сервиса NimbusDesk. "
                        "Отвечай кратко на русском языке."
                    ),
                },
                {
                    "role": "user",
                    "content": "Привет! Кто ты?",
                },
            ]
        )

        print(
            response.model_dump_json(
                indent=2
            )
        )

        assert response.content

        print("\nLLM CONNECTION TEST PASSED")

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())