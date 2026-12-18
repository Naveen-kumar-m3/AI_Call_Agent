from collections.abc import Generator
import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker


class Settings(BaseSettings):
    app_name: str = "AI Call Agent Platform"
    environment: str = "development"
    database_url: str
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:3b"
    embedding_model: str = "bge-m3"
    embedding_dimensions: int = 1024

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_system_health() -> dict:
    # 1. PostgreSQL
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))

    # 2. Ollama local server
    ollama_status = "unreachable"
    try:
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=2.0)
        if resp.status_code == 200:
            ollama_status = "connected"
    except httpx.HTTPError:
        pass

    return {
        "database": "connected",
        "vector_store": "postgres-array (cosine)",
        "ollama": ollama_status,
    }