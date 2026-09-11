"""
Embedding generation for the RAG knowledge base.

The sentence-transformers model is loaded lazily, on first use — not
at import time — so importing this module (or anything that depends
on it, like in tests) never requires downloading a model or having
network access, matching the pattern used throughout this project's
providers and evaluators.
"""
from app.core.config import get_settings

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        settings = get_settings()
        _model = SentenceTransformer(settings.embedding_model_name)
    return _model


def embed_text(text: str) -> list[float]:
    """Return a single embedding vector for the given text."""
    model = _get_model()
    return model.encode(text, convert_to_numpy=True).tolist()


def embed_batch(texts: list[str]) -> list[list[float]]:
    """Return embedding vectors for a batch of texts (more efficient than one-at-a-time)."""
    if not texts:
        return []
    model = _get_model()
    return model.encode(texts, convert_to_numpy=True).tolist()
