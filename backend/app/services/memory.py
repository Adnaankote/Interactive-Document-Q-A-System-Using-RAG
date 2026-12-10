import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.db import ChatSession, ChatMessage
from app.core.logging import logger

try:
    from langchain.memory import ConversationBufferWindowMemory, ConversationSummaryMemory
    HAS_LANGCHAIN_MEMORY = True
except ImportError:
    HAS_LANGCHAIN_MEMORY = False


class MemoryService:
    """Enterprise Memory System supporting Buffer, Window, Summary, and Coreference Follow-up Resolution."""

    @staticmethod
    def get_or_create_session(db: Session, session_id: Optional[str] = None, user_id: Optional[str] = None) -> ChatSession:
        if session_id:
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                return session

        new_session = ChatSession(session_name="Document Q&A Session", user_id=user_id)
        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        return new_session

    @staticmethod
    def add_message(
        db: Session,
        session_id: str,
        role: str,
        content: str,
        sources: Optional[List[Dict[str, Any]]] = None,
        confidence: Optional[float] = None,
        response_time: Optional[float] = None,
        token_usage: Optional[int] = None
    ) -> ChatMessage:
        msg = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            sources=sources,
            confidence=confidence,
            response_time=response_time,
            token_usage=token_usage
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def get_chat_history(db: Session, session_id: str, limit: int = 20) -> List[ChatMessage]:
        return (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_window_memory(db: Session, session_id: str, window_size: int = 6) -> List[ChatMessage]:
        """Returns the last N messages (Window Memory)."""
        messages = MemoryService.get_chat_history(db, session_id, limit=window_size * 2)
        return messages[-window_size:] if len(messages) > window_size else messages

    @staticmethod
    def resolve_followup_question(db: Session, session_id: str, current_question: str) -> str:
        """Resolves pronouns & follow-up references ('it', 'this', 'explain point 2') using past context."""
        history = MemoryService.get_window_memory(db, session_id, window_size=4)
        if not history:
            return current_question

        last_user_msg = None
        for m in reversed(history):
            if m.role == "user":
                last_user_msg = m.content
                break

        if not last_user_msg:
            return current_question

        # Follow-up triggers
        followup_patterns = [
            r'^(it|this|that|they|them)\b',
            r'\b(can you|please)\s+(elaborate|explain|summarize)\b',
            r'\b(tell me more|what about|point \d+)\b'
        ]

        is_followup = any(re.search(pat, current_question.lower()) for pat in followup_patterns)
        if is_followup:
            resolved = f"Regarding '{last_user_msg}': {current_question}"
            logger.info(f"Resolved follow-up question: '{current_question}' -> '{resolved}'")
            return resolved

        return current_question

    @staticmethod
    def reset_session(db: Session, session_id: str) -> bool:
        logger.info(f"Resetting conversation history for session: {session_id}")
        db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
        db.commit()
        return True

    @staticmethod
    def export_history(db: Session, session_id: str) -> List[Dict[str, Any]]:
        messages = MemoryService.get_chat_history(db, session_id, limit=500)
        return [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "sources": m.sources,
                "confidence": m.confidence,
                "created_at": m.created_at.isoformat() if m.created_at else None
            }
            for m in messages
        ]

    @staticmethod
    def summarize_history(db: Session, session_id: str) -> str:
        messages = MemoryService.get_chat_history(db, session_id, limit=30)
        if not messages:
            return "No conversation history to summarize."

        lines = [f"{m.role.upper()}: {m.content[:200]}" for m in messages]
        summary = "Conversation Summary & Overview:\n" + "\n".join(lines)
        return summary
