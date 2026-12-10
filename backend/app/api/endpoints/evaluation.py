from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.schemas import EvaluationReport, APIResponse
from app.services.evaluator import EvaluationEngine

router = APIRouter()

@router.get("/report", response_model=APIResponse[EvaluationReport])
async def get_evaluation_report(db: Session = Depends(get_db)):
    report = EvaluationEngine.get_evaluation_report(db)
    return APIResponse(
        success=True,
        message="Evaluation report generated.",
        data=report
    )
