"""RAG knowledge-base ingestion and similarity-search retrieval."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.rag import DocumentChunk, KnowledgeDocument
from app.rag.chunking import chunk_text
from app.rag.embeddings import embed_batch, embed_text
from app.schemas.rag import RetrievedChunk


async def ingest_document(
    db: AsyncSession, title: str, content: str, source: str | None = None
) -> KnowledgeDocument:
    """Chunk, embed, and persist a new document into the knowledge base."""
    document = KnowledgeDocument(title=title, source=source)
    db.add(document)
    await db.flush()  # assigns document.id without committing yet

    chunks = chunk_text(content)
    if chunks:
        embeddings = embed_batch(chunks)
        for index, (chunk_content, embedding) in enumerate(zip(chunks, embeddings)):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=index,
                    content=chunk_content,
                    embedding=embedding,
                )
            )

    await db.commit()
    await db.refresh(document)
    return document


async def retrieve_relevant_chunks(
    db: AsyncSession, query: str, top_k: int | None = None
) -> list[RetrievedChunk]:
    """
    Return the top-k most similar chunks to `query` via pgvector cosine
    distance, joined with their parent document's title.
    """
    settings = get_settings()
    k = top_k or settings.retrieval_top_k
    query_embedding = embed_text(query)

    # pgvector's cosine_distance() operator: smaller = more similar.
    # similarity = 1 - distance for a 0..1-ish intuitive score.
    distance_expr = DocumentChunk.embedding.cosine_distance(query_embedding)
    stmt = (
        select(DocumentChunk, KnowledgeDocument.title, distance_expr.label("distance"))
        .join(KnowledgeDocument, DocumentChunk.document_id == KnowledgeDocument.id)
        .order_by(distance_expr)
        .limit(k)
    )
    result = await db.execute(stmt)

    return [
        RetrievedChunk(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            document_title=title,
            content=chunk.content,
            similarity=round(1 - distance, 4),
        )
        for chunk, title, distance in result.all()
    ]


async def build_context_string(db: AsyncSession, query: str, top_k: int | None = None) -> str:
    """Retrieve relevant chunks and join them into a single context string for an agent prompt."""
    chunks = await retrieve_relevant_chunks(db, query, top_k)
    if not chunks:
        return ""
    return "\n\n".join(f"[{c.document_title}] {c.content}" for c in chunks)


async def get_document_chunk_count(db: AsyncSession, document_id: uuid.UUID) -> int:
    stmt = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
    result = await db.execute(stmt)
    return len(result.all())
