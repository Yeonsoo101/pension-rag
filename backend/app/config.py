from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API keys
    OPENAI_API_KEY: str
    CO_API_KEY: str

    # Model names
    LLM_MODEL: str = "gpt-4o"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    RERANK_MODEL: str = "rerank-english-v3.0"

    # RAG parameters
    RETRIEVAL_K: int = 15
    RERANK_TOP_N: int = 5
    MEMORY_WINDOW: int = 8  # number of messages in rolling window

    # Cost rates (USD per 1K tokens, GPT-4o)
    COST_PER_1K_PROMPT_TOKENS: float = 0.0025
    COST_PER_1K_COMPLETION_TOKENS: float = 0.010

    # Limits
    DAILY_COST_LIMIT_USD: float = 5.0
    GENERATION_MAX_TOKENS: int = 1024
    GENERATION_TEMPERATURE: float = 0.1

    # Paths
    CHROMA_DB_PATH: str = str(BASE_DIR.parent / "db" / "chroma_db")
    SQLITE_DB_PATH: str = str(BASE_DIR / "data" / "pension_rag.db")

    # Circuit breaker
    CB_ERROR_WINDOW: int = 10
    CB_ERROR_THRESHOLD: float = 0.5  # 50% error rate opens the breaker
    CB_HALF_OPEN_SECONDS: int = 60


settings = Settings()
