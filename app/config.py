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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()