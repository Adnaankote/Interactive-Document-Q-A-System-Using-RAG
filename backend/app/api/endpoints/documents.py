import hashlib
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status
from sqlalchemy.orm import Session

import re
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_embedder_service, get_vector_store_service, get_chunker_service
from app.core.logging import logger
from app.models.db import Document, User
from app.models.schemas import DocumentOut, APIResponse
from app.services.parser import DocumentParserFactory
from app.api.endpoints.auth import get_current_user

router = APIRouter()
embedder_service = get_embedder_service()
vector_store_service = get_vector_store_service()
chunker_service = get_chunker_service()

def compute_file_hash(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()

@router.post("/upload", response_model=APIResponse[DocumentOut], status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    raw_name = Path(file.filename or "document").name
    filename = re.sub(r'[^\w.\- ]', '_', raw_name).strip() or "document"
    ext = Path(filename).suffix.lower().lstrip('.')
    allowed_exts = ['pdf', 'docx', 'doc', 'txt', 'png', 'jpg', 'jpeg', 'bmp', 'webp', 'tiff']
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '.{ext}'. Supported formats: PDF, DOCX, TXT, PNG, JPG, JPEG, BMP, WEBP, TIFF."
        )

    content = await file.read()
    file_size_mb = len(content) / (1024 * 1024)
    if file_size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size ({file_size_mb:.1f} MB) exceeds maximum allowed size ({settings.MAX_UPLOAD_SIZE_MB} MB)."
        )

    file_hash = compute_file_hash(content)

    # Prevent duplicate uploads
    existing_doc = db.query(Document).filter(Document.file_hash == file_hash).first()
    if existing_doc:
        doc_out = DocumentOut.model_validate(existing_doc)
        return APIResponse(
            success=True,
            message=f"Document '{filename}' already exists in system.",
            data=doc_out
        )

    # Generate unique document ID & save file
    doc_id = str(uuid.uuid4())
    safe_filename = f"{doc_id}_{filename}"
    file_path = settings.DOCUMENTS_DIR / safe_filename

    with open(file_path, "wb") as f:
        f.write(content)

    logger.info(f"Saved uploaded file '{filename}' to {file_path}")

    # Extract Text & OCR if applicable
    try:
        parser = DocumentParserFactory.get_parser(ext)
        pages, is_ocr, ocr_conf = parser.parse(file_path)
    except Exception as e:
        logger.error(f"Failed to parse document '{filename}': {e}")
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract text from document: {str(e)}"
        )

    # Split into Chunks
    chunks = chunker_service.create_chunks(pages, document_id=doc_id, filename=filename)
    if not chunks:
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document appears to be empty or contained no readable text."
        )

    # Generate Embeddings
    chunk_texts = [c.text for c in chunks]
    embeddings = embedder_service.embed_documents(chunk_texts)

    # Insert into Vector Store
    vector_store_service.insert_chunks(chunks, embeddings)

    # Save DB Record
    doc_record = Document(
        id=doc_id,
        filename=filename,
        file_path=str(file_path),
        file_size=len(content),
        file_hash=file_hash,
        file_type=ext,
        page_count=len(pages),
        chunk_count=len(chunks),
        is_ocr=is_ocr,
        ocr_confidence=ocr_conf,
        user_id=current_user.id if current_user else None
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)

    doc_out = DocumentOut.model_validate(doc_record)
    return APIResponse(
        success=True,
        message=f"Successfully uploaded and indexed '{filename}' into {len(chunks)} vector chunks.",
        data=doc_out
    )

@router.get("", response_model=APIResponse[List[DocumentOut]])
async def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    doc_list = [DocumentOut.model_validate(d) for d in docs]
    return APIResponse(
        success=True,
        message=f"Retrieved {len(doc_list)} document(s).",
        data=doc_list
    )

@router.delete("/{document_id}", response_model=APIResponse[Dict[str, Any]])
async def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    vector_store_service.delete_document_chunks(document_id)

    file_path = Path(doc.file_path)
    if file_path.exists():
        try:
            file_path.unlink()
        except Exception as e:
            logger.warning(f"Could not delete file {file_path}: {e}")

    db.delete(doc)
    db.commit()

    return APIResponse(
        success=True,
        message=f"Document '{doc.filename}' deleted successfully.",
        data={"document_id": document_id, "filename": doc.filename}
    )
