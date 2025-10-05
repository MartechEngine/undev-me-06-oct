from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    RAG_DB_URL: str = "postgresql://dev_user:dev_password@postgres:5432/martech_engine_dev"

    # Embeddings
    EMBEDDINGS_PROVIDER: str = "ollama"  # ollama | tei | openai | vertex
    EMBEDDINGS_MODEL: str = "nomic-embed-text"
    VECTOR_DIM: int = 768
    RERANK_PROVIDER: Optional[str] = None

    # Runtime
    LOG_LEVEL: str = "INFO"
    DEV_MODE: bool = True

    # Ollama/OpenAI compatible base URL (used when EMBEDDINGS_PROVIDER=ollama or openai-compatible)
    OLLAMA_BASE_URL: Optional[str] = None  # e.g., http://host.docker.internal:11434

    # OpenAI / OpenAI-compatible
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None  # e.g., http://host.docker.internal:11434/v1 for LM Studio

    # TEI (Text Embeddings Inference)
    TEI_BASE_URL: Optional[str] = None  # e.g., http://tei:8080

    # Vertex (placeholder for future)
    VERTEX_PROJECT: Optional[str] = None
    VERTEX_LOCATION: Optional[str] = None
    VERTEX_EMBEDDINGS_MODEL: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
