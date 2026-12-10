from sqlalchemy.orm import Session
from app.models.db import EvaluationLog
from app.models.schemas import EvaluationReport


class EvaluationEngine:
    @staticmethod
    def log_evaluation(
        db: Session,
        query: str,
        retrieved_chunks_count: int,
        precision_score: float,
        recall_score: float,
        latency_ms: float,
        similarity_score: float,
        hallucination_detected: bool
    ) -> EvaluationLog:
        log_entry = EvaluationLog(
            query=query,
            retrieved_chunks_count=retrieved_chunks_count,
            precision_score=precision_score,
            recall_score=recall_score,
            latency_ms=latency_ms,
            similarity_score=similarity_score,
            hallucination_detected=hallucination_detected
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        return log_entry

    @staticmethod
    def get_evaluation_report(db: Session) -> EvaluationReport:
        logs = db.query(EvaluationLog).order_by(EvaluationLog.created_at.desc()).limit(100).all()

        if not logs:
            return EvaluationReport(
                total_evaluations=0,
                avg_precision=0.0,
                avg_recall=0.0,
                avg_latency_ms=0.0,
                avg_similarity=0.0,
                hallucination_rate=0.0,
                recent_logs=[]
            )

        total = len(logs)
        avg_precision = sum(l.precision_score for l in logs) / total
        avg_recall = sum(l.recall_score for l in logs) / total
        avg_latency = sum(l.latency_ms for l in logs) / total
        avg_similarity = sum(l.similarity_score for l in logs) / total
        hallucinations = sum(1 for l in logs if l.hallucination_detected) / total

        recent = [
            {
                "id": l.id,
                "query": l.query,
                "retrieved_chunks_count": l.retrieved_chunks_count,
                "precision": round(l.precision_score, 2),
                "recall": round(l.recall_score, 2),
                "latency_ms": round(l.latency_ms, 1),
                "similarity": round(l.similarity_score, 2),
                "hallucination": l.hallucination_detected,
                "created_at": l.created_at.isoformat() if l.created_at else None
            }
            for l in logs[:10]
        ]

        return EvaluationReport(
            total_evaluations=total,
            avg_precision=round(avg_precision, 3),
            avg_recall=round(avg_recall, 3),
            avg_latency_ms=round(avg_latency, 1),
            avg_similarity=round(avg_similarity, 3),
            hallucination_rate=round(hallucinations, 3),
            recent_logs=recent
        )
