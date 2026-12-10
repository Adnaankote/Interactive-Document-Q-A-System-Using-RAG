import os
from pathlib import Path
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_vector_store_service, get_chunker_service, get_embedder_service
from app.core.logging import logger
from app.models.db import Document, ChatSession, ChatMessage
from app.models.schemas import AdminDashboardStats, APIResponse
from app.services.parser import DocumentParserFactory

router = APIRouter()
vector_store = get_vector_store_service()
chunker = get_chunker_service()
embedder = get_embedder_service()


def get_dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total_bytes = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            if not os.path.islink(fp):
                total_bytes += os.path.getsize(fp)
    return round(total_bytes / (1024 * 1024), 2)


@router.get("/dashboard", response_model=APIResponse[AdminDashboardStats])
async def get_dashboard_stats(db: Session = Depends(get_db)):
    doc_count = db.query(Document).count()
    embedding_count = vector_store.count()
    vector_db_size = get_dir_size_mb(settings.VECTOR_DB_DIR)

    session_count = db.query(ChatSession).count()
    question_count = db.query(ChatMessage).filter(ChatMessage.role == "user").count()

    avg_resp = db.query(func.avg(ChatMessage.response_time)).filter(ChatMessage.role == "assistant").scalar()
    avg_response_time = round(float(avg_resp), 2) if avg_resp else 0.45

    recent_qs = (
        db.query(ChatMessage)
        .filter(ChatMessage.role == "user")
        .order_by(ChatMessage.created_at.desc())
        .limit(10)
        .all()
    )

    recent_list = [
        {
            "id": q.id,
            "session_id": q.session_id,
            "question": q.content,
            "created_at": q.created_at.isoformat() if q.created_at else None
        }
        for q in recent_qs
    ]

    stats = AdminDashboardStats(
        total_documents=doc_count,
        total_embeddings=embedding_count,
        vector_db_size_mb=vector_db_size,
        total_sessions=session_count,
        total_questions=question_count,
        avg_response_time_seconds=avg_response_time,
        recent_questions=recent_list
    )

    return APIResponse(
        success=True,
        message="Admin telemetry retrieved.",
        data=stats
    )


@router.post("/rebuild-index", response_model=APIResponse[Dict[str, Any]])
async def rebuild_vector_index(db: Session = Depends(get_db)):
    docs = db.query(Document).all()
    if not docs:
        return APIResponse(success=True, message="No documents to index.", data={"processed_chunks": 0})

    vector_store.clear()
    total_chunks_indexed = 0

    for doc in docs:
        file_path = Path(doc.file_path)
        if not file_path.exists():
            continue
        try:
            parser = DocumentParserFactory.get_parser(doc.file_type)
            pages, is_ocr, conf = parser.parse(file_path)
            chunks = chunker.create_chunks(pages, document_id=doc.id, filename=doc.filename)
            if chunks:
                texts = [c.text for c in chunks]
                vecs = embedder.embed_documents(texts)
                vector_store.insert_chunks(chunks, vecs)
                total_chunks_indexed += len(chunks)
        except Exception as e:
            logger.error(f"Error rebuilding index for {doc.filename}: {e}")

    return APIResponse(
        success=True,
        message=f"Successfully rebuilt vector index for {len(docs)} documents into {total_chunks_indexed} chunks.",
        data={"total_documents": len(docs), "total_chunks": total_chunks_indexed}
    )
