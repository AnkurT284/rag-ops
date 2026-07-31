

import json
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chunker import UnknownStrategyError, chunk_text
from app.core.document_loader import DocumentLoaderError, load_document
from app.db.models import Chunk, Document
from app.db.session import get_db
from app.schemas.ingest import IngestResponse, QADataset, QADatasetResponse

logger = logging.getLogger(__name__)
router = APIRouter()

UPLOAD_DIR = Path("uploads")


@router.post("/", response_model=IngestResponse)
async def ingest_document(
    file: UploadFile = File(...),
    strategy: str = Form("recursive"),
    chunk_size: int = Form(500),
    chunk_overlap: int = Form(50),
    db: AsyncSession = Depends(get_db),
):
    try:
        text = load_document(file.file, filename=file.filename)
        chunks = chunk_text(text, strategy, chunk_size, chunk_overlap)
    except (DocumentLoaderError, UnknownStrategyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    UPLOAD_DIR.mkdir(exist_ok=True)
    file_path = UPLOAD_DIR / file.filename
    file.file.seek(0)
    file_path.write_bytes(file.file.read())

    document = Document(title=file.filename, file_path=str(file_path), chunk_count=len(chunks))
    db.add(document)
    await db.flush()
    db.add_all(
        Chunk(
            document_id=document.id,
            text=chunk,
            chunk_index=i,
            strategy=strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        for i, chunk in enumerate(chunks)
    )
    await db.commit()

    logger.info("Ingested document %s: %d chunks (%s)", document.id, len(chunks), strategy)
    return IngestResponse(
        document_id=document.id,
        chunk_count=len(chunks),
        strategy=strategy,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


@router.post("/qa-dataset", response_model=QADatasetResponse)
async def load_qa_dataset(file: UploadFile = File(...)):
    try:
        dataset = QADataset.model_validate(json.load(file.file))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(status_code=422, detail=f"Invalid QA dataset: {exc}")
    return QADatasetResponse(name=dataset.name, pair_count=len(dataset.pairs))
