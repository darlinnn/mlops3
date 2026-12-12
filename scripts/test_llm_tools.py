import asyncio
import json

from app.llm.client import LLMClient


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_account",
            "description": (
                "Получить актуальную информацию "
                "об организации пользователя, "
                "включая тариф и квоту хранилища."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    }
]


async def main():
    client = LLMClient()

    messages = [
        {
            "role": "system",
            "content": (
                "Ты агент поддержки NimbusDesk. "
                "Для получения актуальной информации "
                "об организации используй get_account. "
                "Не выдумывай данные."
            ),
        },
        {
            "role": "user",
            "content": "Какой у меня тариф?",
        },
    ]

    try:
        # Step 1: LLM selects a tool
        response = await client.complete(
            messages=messages,
            tools=TOOLS,
        )

        print("STEP 1: LLM response")
        print(response.model_dump_json(indent=2))

        assert response.tool_calls
        assert len(response.tool_calls) == 1

        call = response.tool_calls[0]

        assert call.name == "get_account"
        assert json.loads(call.arguments) == {}

        print("\nPASS: correct tool selected")

        # Step 2: simulate a business API response
        account = {
            "tenant_id": "aurora",
            "name": "Aurora",
            "plan": "Team",
            "region": "eu",
            "storage_used_gib": 480,
            "storage_limit_gib": 500,
        }

        messages.append({
            "role": "assistant",
            "content": response.content,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": call.arguments,
                    },
                }
            ],
        })

        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(
                account,
                ensure_ascii=False,
            ),
        })

        print("\nSTEP 2: Tool result")
        print(json.dumps(account, indent=2))

        # Step 3: LLM generates a grounded answer
        final_response = await client.complete(
            messages=messages,
            tools=TOOLS,
        )

        print("\nSTEP 3: Final response")
        print(final_response.model_dump_json(indent=2))

        assert final_response.content
        assert not final_response.tool_calls
        assert "team" in final_response.content.lower()

        print("\nPASS: answer uses tool result")
        print("LLM TOOL CALLING TEST PASSED")

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())