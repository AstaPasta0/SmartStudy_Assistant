from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from core.database import get_db, Notebook
from routers.study_tools import consolidate_notebook_topics
from services.stage3_math import compute_days_until_exam, compute_topic_schedule

router = APIRouter(prefix="/notebooks", tags=["Weak Topics & Schedule (Stage 3)"])


@router.get("/{notebook_id}/analytics")
def get_notebook_analytics(notebook_id: str, db: Session = Depends(get_db)):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")

    topic_map, mutated = consolidate_notebook_topics(db, notebook_id)
    if mutated:
        db.commit()

    active_rows = [
        tm for tm in topic_map.values() if (tm.attempts_count or 0) > 0
    ]
    topic_dicts = [
        {
            "topic_name": r.topic_name,
            "bkt_mastery": r.bkt_mastery,
            "fsrs_card_json": r.fsrs_card_json,
            "attempts_count": r.attempts_count or 0,
        }
        for r in active_rows
    ]
    schedule = compute_topic_schedule(topic_dicts, nb.exam_date)
    weak_count = sum(1 for item in schedule if item["status"] == "weak")
    days_until_exam = compute_days_until_exam(nb.exam_date)
    overall_mastery_pct = (
        round(
            sum(item["effective_score_pct"] for item in schedule) / len(schedule),
            1,
        )
        if schedule
        else None
    )
    total_attempts = sum(item["attempts_count"] for item in schedule)

    return {
        "notebook_id": notebook_id,
        "exam_date": nb.exam_date,
        "days_until_exam": days_until_exam,
        "overall_mastery_pct": overall_mastery_pct,
        "total_attempts": total_attempts,
        "weak_topics_count": weak_count,
        "topics": schedule,
    }
