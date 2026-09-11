"""Routes for managing and querying the RAG knowledge base."""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_admin_key
from app.models.rag import KnowledgeDocument
from app.rag.service import get_document_chunk_count, ingest_document, retrieve_relevant_chunks
from app.schemas.rag import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentRead,
    RetrievalQuery,
    RetrievedChunk,
)

router = APIRouter(prefix="/v1/knowledge", tags=["rag"])


@router.post("/documents", response_model=KnowledgeDocumentRead, dependencies=[Depends(require_admin_key)])
async def create_document(payload: KnowledgeDocumentCreate, db: AsyncSession = Depends(get_db)):
    document = await ingest_document(db, payload.title, payload.content, payload.source)
    chunk_count = await get_document_chunk_count(db, document.id)
    return KnowledgeDocumentRead.model_validate(document).model_copy(update={"chunk_count": chunk_count})


@router.get("/documents", response_model=list[KnowledgeDocumentRead])
async def list_documents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()))
    documents = result.scalars().all()

    output = []
    for doc in documents:
        chunk_count = await get_document_chunk_count(db, doc.id)
        output.append(
            KnowledgeDocumentRead.model_validate(doc).model_copy(update={"chunk_count": chunk_count})
        )
    return output


@router.delete("/documents/{document_id}", status_code=204, dependencies=[Depends(require_admin_key)])
async def delete_document(document_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    document = await db.get(KnowledgeDocument, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    await db.delete(document)
    await db.commit()


@router.post("/query", response_model=list[RetrievedChunk])
async def query_knowledge_base(payload: RetrievalQuery, db: AsyncSession = Depends(get_db)):
    return await retrieve_relevant_chunks(db, payload.query, payload.top_k)
