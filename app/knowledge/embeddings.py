import httpx
from app.database.connection import settings


def generate_embedding(text: str) -> list[float]:
    """Convert a single text string into a 1024-dim vector using Ollama bge-m3."""
    url = f"{settings.ollama_base_url}/api/embed"
    payload = {
        "model": settings.embedding_model,
        "input": text,
    }
    resp = httpx.post(url, json=payload, timeout=60.0)
    resp.raise_for_status()
    data = resp.json()

    embeddings = data.get("embeddings")
    if not embeddings or not embeddings[0]:
        raise RuntimeError(f"Ollama returned empty embedding for model '{settings.embedding_model}'")

    return embeddings[0]