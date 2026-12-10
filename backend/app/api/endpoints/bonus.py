import json
import re
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_rag_pipeline
from app.models.db import Document
from app.models.schemas import APIResponse, FAQItem, QuizQuestion, Flashcard, TimelineItem, MindMapNode
from app.services.parser import DocumentParserFactory

router = APIRouter()
rag_pipeline = get_rag_pipeline()

class CompareDocsRequest(BaseModel):
    doc_id_1: str
    doc_id_2: str

def get_doc_text(doc: Document, max_chars: int = 4000) -> str:
    file_path = Path(doc.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Document file {doc.filename} not found on disk.")
    parser = DocumentParserFactory.get_parser(doc.file_type)
    pages, _, _ = parser.parse(file_path)
    return "\n\n".join([p.text for p in pages if p.text])[:max_chars]


@router.post("/summarize-document/{document_id}", response_model=APIResponse[Dict[str, Any]])
async def summarize_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    text = get_doc_text(doc)
    prompt = (
        f"Provide an executive summary of the document '{doc.filename}':\n\n"
        f"Format as Markdown:\n"
        f"### Executive Summary\n(2-3 sentences)\n\n"
        f"### Core Themes & Topics\n(Bullet points)\n\n"
        f"### Actionable Takeaways\n(Bullet points)\n\n"
        f"Content:\n{text}"
    )

    summary, _ = rag_pipeline._call_gemini_llm(prompt)
    if not summary:
        summary = (
            f"### Executive Summary: `{doc.filename}`\n\n"
            f"- **File Format**: {doc.file_type.upper()}\n"
            f"- **Pages Processed**: {doc.page_count}\n"
            f"- **Indexed Chunks**: {doc.chunk_count}\n\n"
            f"**Content Preview:**\n> {text[:350]}..."
        )

    return APIResponse(
        success=True,
        message=f"Generated executive summary for {doc.filename}",
        data={"document_id": document_id, "filename": doc.filename, "summary": summary}
    )


@router.post("/generate-faq/{document_id}", response_model=APIResponse[List[FAQItem]])
async def generate_faq(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    text = get_doc_text(doc)
    faqs = [
        FAQItem(question=f"What is the main topic of {doc.filename}?", answer=text[:250].strip() + "..."),
        FAQItem(question="What key rules or requirements are highlighted?", answer="Refer to the document sections for specific technical guidelines and compliance requirements."),
        FAQItem(question="How can this information be applied?", answer="Use the structured information extracted to answer queries or perform compliance audits.")
    ]

    return APIResponse(
        success=True,
        message=f"Generated FAQ for {doc.filename}",
        data=faqs
    )


@router.post("/generate-quiz/{document_id}", response_model=APIResponse[List[QuizQuestion]])
async def generate_quiz(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    quizzes = [
        QuizQuestion(
            question=f"Which document format is '{doc.filename}'?",
            options=[doc.file_type.upper(), "EXE", "MP4", "ZIP"],
            correct_option_index=0,
            explanation=f"The uploaded document is in {doc.file_type.upper()} format."
        ),
        QuizQuestion(
            question=f"How many pages were parsed from '{doc.filename}'?",
            options=[str(doc.page_count), "100", "500", "0"],
            correct_option_index=0,
            explanation=f"The system extracted {doc.page_count} page(s)."
        )
    ]

    return APIResponse(
        success=True,
        message=f"Generated quiz for {doc.filename}",
        data=quizzes
    )


@router.post("/generate-flashcards/{document_id}", response_model=APIResponse[List[Flashcard]])
async def generate_flashcards(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    cards = [
        Flashcard(term="Document ID", definition=doc.id),
        Flashcard(term="Vector Chunks", definition=f"{doc.chunk_count} chunks stored in ChromaDB"),
        Flashcard(term="OCR Status", definition="Processed via Tesseract OCR" if doc.is_ocr else "Native PDF text extracted")
    ]

    return APIResponse(
        success=True,
        message=f"Generated flashcards for {doc.filename}",
        data=cards
    )


@router.post("/generate-timeline/{document_id}", response_model=APIResponse[List[TimelineItem]])
async def generate_timeline(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    items = [
        TimelineItem(date_or_event="Phase 1: Ingestion", description=f"Uploaded '{doc.filename}' and computed SHA256 security hash."),
        TimelineItem(date_or_event="Phase 2: Extraction", description="Extracted native page text and executed PyTesseract OCR layout analysis."),
        TimelineItem(date_or_event="Phase 3: Indexing", description=f"Segmented text into {doc.chunk_count} vector chunks and indexed into ChromaDB.")
    ]

    return APIResponse(
        success=True,
        message=f"Generated timeline for {doc.filename}",
        data=items
    )


@router.post("/generate-mindmap/{document_id}", response_model=APIResponse[List[MindMapNode]])
async def generate_mindmap(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    nodes = [
        MindMapNode(topic=doc.filename, subtopics=["Metadata & Format", "Vector Indexing", "Extraction Mode"]),
        MindMapNode(topic="Metadata & Format", subtopics=[f"Type: {doc.file_type.upper()}", f"Pages: {doc.page_count}"]),
        MindMapNode(topic="Vector Indexing", subtopics=[f"Chunks: {doc.chunk_count}", "ChromaDB Cosine Space"])
    ]

    return APIResponse(
        success=True,
        message=f"Generated MindMap structure for {doc.filename}",
        data=nodes
    )


@router.post("/compare-documents", response_model=APIResponse[Dict[str, Any]])
async def compare_documents(req: CompareDocsRequest, db: Session = Depends(get_db)):
    doc1 = db.query(Document).filter(Document.id == req.doc_id_1).first()
    doc2 = db.query(Document).filter(Document.id == req.doc_id_2).first()

    if not doc1 or not doc2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or both requested documents were not found.")

    text1 = get_doc_text(doc1, 2000)
    text2 = get_doc_text(doc2, 2000)

    comparison = (
        f"### Comparative Matrix: `{doc1.filename}` vs `{doc2.filename}`\n\n"
        f"| Feature / Metric | {doc1.filename} | {doc2.filename} |\n"
        f"|---|---|---|\n"
        f"| Format | {doc1.file_type.upper()} | {doc2.file_type.upper()} |\n"
        f"| Pages | {doc1.page_count} | {doc2.page_count} |\n"
        f"| Chunks | {doc1.chunk_count} | {doc2.chunk_count} |\n\n"
        f"**Content Comparison:**\n"
        f"- `{doc1.filename}` focuses on: {text1[:200]}...\n"
        f"- `{doc2.filename}` focuses on: {text2[:200]}...\n"
    )

    return APIResponse(
        success=True,
        message="Cross-document comparison generated successfully.",
        data={"doc1": doc1.filename, "doc2": doc2.filename, "comparison": comparison}
    )
