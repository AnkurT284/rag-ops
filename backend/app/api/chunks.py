"""Chunk preview endpoint — inspect chunking output before a full run."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chunker import UnknownStrategyError, chunk_text
from app.core.document_loader import DocumentLoaderError, load_document
from app.db.models import Document
from app.db.session import get_db
from app.schemas.ingest import ChunkPreviewResponse

router = APIRouter()


@router.get("/preview", response_model=ChunkPreviewResponse)
async def preview_chunks(
    text: str | None = Query(None, description="Raw text to chunk"),
    document_id: int | None = Query(None, description="Previously ingested document id"),
    strategy: str = Query("recursive"),
    chunk_size: int = Query(500, gt=0),
    chunk_overlap: int = Query(50, ge=0),
    db: AsyncSession = Depends(get_db),
):
    if (text is None) == (document_id is None):
        raise HTTPException(status_code=422, detail="Provide exactly one of 'text' or 'document_id'.")

    if document_id is not None:
        document = await db.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail=f"Document {document_id} not found.")
        try:
            text = load_document(document.file_path)
        except DocumentLoaderError as exc:
            raise HTTPException(status_code=422, detail=str(exc))

    try:
        chunks = chunk_text(text, strategy, chunk_size, chunk_overlap)
    except (UnknownStrategyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    return ChunkPreviewResponse(
        strategy=strategy,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        chunk_count=len(chunks),
        chunks=chunks,
    )
