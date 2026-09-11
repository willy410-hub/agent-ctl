"""Pydantic schemas for the RAG knowledge base."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocumentCreate(BaseModel):
    """Request body for ingesting a new document into the knowledge base."""

    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    source: str | None = None


class KnowledgeDocumentRead(BaseModel):
    """Response shape for a knowledge document (without its chunks)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    source: str | None
    created_at: datetime
    chunk_count: int = 0


class RetrievedChunk(BaseModel):
    """One chunk returned from a similarity search, with its relevance score."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    content: str
    similarity: float


class RetrievalQuery(BaseModel):
    """Request body for querying the knowledge base directly."""

    query: str = Field(..., min_length=1)
    top_k: int | None = None
