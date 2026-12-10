from fastapi import APIRouter
from app.api.endpoints import auth, documents, rag, evaluation, admin, bonus

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(documents.router, prefix="/documents", tags=["Document Management"])
api_router.include_router(rag.router, prefix="/rag", tags=["RAG & Chat Engine"])
api_router.include_router(evaluation.router, prefix="/evaluation", tags=["Evaluation Metrics"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin Dashboard"])
api_router.include_router(bonus.router, prefix="/bonus", tags=["Bonus Features"])
