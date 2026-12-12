from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):

    token_alice: str = ""
    token_anton: str = ""
    token_olga: str = ""
    token_boris: str = ""
    tools_write_token: str = ""

    database_url: str

    embedding_model: str = (
        "intfloat/multilingual-e5-small"
    )
    enable_fault_injection: bool = False
    retrieval_top_k: int = 5

    # LLM configuration
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "openai/gpt-oss-20b"

    llm_timeout_sec: float = 30.0
    llm_max_output_tokens: int = 1024

    # Business Tools API
    tools_base_url: str = "http://127.0.0.1:8001"
    tools_timeout_sec: float = 10.0

    # Agent limits
    agent_max_steps: int = 6
    agent_max_tool_calls: int = 10
    agent_max_repeated_calls: int = 2
    agent_timeout_sec: float = 90.0

    # LLM retry policy
    llm_max_retries: int = 2
    llm_retry_base_delay_sec: float = 1.0
    llm_retry_max_delay_sec: float = 60.0

    # Conversation history
    conversation_history_limit: int = 20

    # Semantic memory
    memory_top_k: int = 3
    memory_max_text_length: int = 2000
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()