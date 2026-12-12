import asyncio

from app.config import settings

from app.agent.loop import Agent
from app.llm.client import LLMClient

from app.knowledge.embedder import Embedder
from app.knowledge.models import Identity
from app.knowledge.retriever import PostgresRetriever

from app.tools.client import ToolsClient
from app.tools.models import ToolContext
from app.tools.registry import ToolRegistry
import logging

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

async def main():

    embedder = Embedder(
        settings.embedding_model
    )

    retriever = PostgresRetriever(embedder)

    llm = LLMClient()
    tools_client = ToolsClient()

    registry = ToolRegistry(
        retriever=retriever,
        tools_client=tools_client,
    )

    agent = Agent(
        llm=llm,
        registry=registry,
    )

    # Trusted test identity.
    # Production identity will come from authentication.
    context = ToolContext(
        identity=Identity(
            user_id="alice",
            tenant_id="aurora",
            role="user",
        ),
        access_token=settings.token_alice,
    )

    questions = [
        "Какой у меня тариф?",

        "Есть ли сейчас проблемы с загрузкой файлов?",

        (
            "Проверь, сколько свободного места "
            "в моей организации и есть ли проблемы "
            "с загрузкой файлов."
        ),

        "Как поделиться файлом с коллегами?",

        "Что происходит с моим обращением T100?",

        "Покажи мне обращение T200.",
    ]

    try:

        for question in questions:

            print("\n" + "=" * 70)
            print(f"QUESTION: {question}")

            result = await agent.run(
                user_message=question,
                context=context,
            )

            print(
                result.model_dump_json(
                    indent=2
                )
            )

    finally:
        await llm.close()
        await tools_client.close()


if __name__ == "__main__":
    asyncio.run(main())