from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_rag_pipeline
from app.models.schemas import QARequest, QAResponse, FeedbackRequest, APIResponse
from app.models.db import UserFeedback
from app.services.memory import MemoryService

router = APIRouter()
rag_pipeline = get_rag_pipeline()


@router.post("/query", response_model=APIResponse[QAResponse])
async def query_rag(req: QARequest, db: Session = Depends(get_db)):
    if not req.question or not req.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question text cannot be empty."
        )

    response = rag_pipeline.process_query(
        question=req.question.strip(),
        db=db,
        session_id=req.session_id,
        document_ids=req.document_ids,
        top_k=req.top_k or 5,
        hybrid_search=req.hybrid_search
    )
    return APIResponse(
        success=True,
        message="RAG query processed successfully.",
        data=response
    )


@router.get("/sessions/{session_id}/history", response_model=APIResponse[List[Dict[str, Any]]])
async def get_session_history(session_id: str, db: Session = Depends(get_db)):
    messages = MemoryService.get_chat_history(db, session_id)
    history = [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "sources": m.sources,
            "confidence": m.confidence,
            "response_time": round(m.response_time, 2) if m.response_time else 0.0,
            "created_at": m.created_at.isoformat() if m.created_at else None
        }
        for m in messages
    ]
    return APIResponse(
        success=True,
        message=f"Retrieved {len(history)} message(s) for session.",
        data=history
    )


@router.post("/sessions/{session_id}/reset", response_model=APIResponse[Dict[str, Any]])
async def reset_session(session_id: str, db: Session = Depends(get_db)):
    MemoryService.reset_session(db, session_id)
    return APIResponse(
        success=True,
        message=f"Session '{session_id}' reset successfully.",
        data={"session_id": session_id}
    )


@router.get("/sessions/{session_id}/export", response_model=APIResponse[Dict[str, Any]])
async def export_session(session_id: str, db: Session = Depends(get_db)):
    history = MemoryService.export_history(db, session_id)
    return APIResponse(
        success=True,
        message="Chat history exported successfully.",
        data={"session_id": session_id, "messages": history}
    )


@router.post("/feedback", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def submit_feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    feedback = UserFeedback(
        message_id=req.message_id,
        rating=req.rating,
        comment=req.comment
    )
    db.add(feedback)
    db.commit()
    return APIResponse(
        success=True,
        message="Feedback submitted successfully.",
        data={"feedback_id": feedback.id}
    )
