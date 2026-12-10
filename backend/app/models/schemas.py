from typing import List, Optional, Any, Dict, Generic, TypeVar
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime

T = TypeVar('T')


# --- Standard Enterprise API Envelope ---
class APIResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str = "Operation completed successfully."
    data: Optional[T] = None
    error: Optional[str] = None


# --- Auth Schemas ---
class UserSignup(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    role: str
    created_at: datetime


# --- Document Schemas ---
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_size: int
    file_type: str
    page_count: int
    chunk_count: int
    is_ocr: bool
    ocr_confidence: float
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    status: str
    document: DocumentOut
    message: str


# --- RAG & Chat Schemas ---
class QARequest(BaseModel):
    session_id: Optional[str] = None
    question: str = Field(..., min_length=1, max_length=4000)
    document_ids: Optional[List[str]] = None
    top_k: int = Field(default=5, ge=1, le=20)
    hybrid_search: bool = True


class SourceChunk(BaseModel):
    document_id: str
    filename: str
    page_number: int
    chunk_number: int
    snippet: str
    similarity_score: float
    heading: Optional[str] = None
    section: Optional[str] = None
    selection_reason: Optional[str] = None


class QAResponse(BaseModel):
    session_id: str
    question: str
    answer: str
    confidence: float
    retrieved_chunks: List[SourceChunk]
    source_documents: List[str]
    response_time: float
    token_usage: int
    suggested_followups: Optional[List[str]] = None
    message_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    message_id: Optional[str] = None
    rating: str = Field(..., pattern="^(helpful|not_helpful)$")
    comment: Optional[str] = Field(default=None, max_length=1000)


# --- Extended AI Generator Schemas ---
class FAQItem(BaseModel):
    question: str
    answer: str


class QuizQuestion(BaseModel):
    question: str
    options: List[str]
    correct_option_index: int
    explanation: str


class Flashcard(BaseModel):
    term: str
    definition: str


class TimelineItem(BaseModel):
    date_or_event: str
    description: str


class MindMapNode(BaseModel):
    topic: str
    subtopics: List[str]


# --- Admin & Evaluation Schemas ---
class EvaluationReport(BaseModel):
    total_evaluations: int
    avg_precision: float
    avg_recall: float
    avg_latency_ms: float
    avg_similarity: float
    hallucination_rate: float
    recent_logs: List[Dict[str, Any]]


class AdminDashboardStats(BaseModel):
    total_documents: int
    total_embeddings: int
    vector_db_size_mb: float
    total_sessions: int
    total_questions: int
    avg_response_time_seconds: float
    recent_questions: List[Dict[str, Any]]
