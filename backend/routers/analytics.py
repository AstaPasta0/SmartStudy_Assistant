from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from core.database import get_db, Notebook, TopicMastery
from services.stage3_math import compute_topic_schedule

router = APIRouter(prefix="/notebooks", tags=["Weak Topics & Schedule (Stage 3)"])


@router.get("/{notebook_id}/analytics")
def get_notebook_analytics(notebook_id: str, db: Session = Depends(get_db)):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")

    rows = db.query(TopicMastery).filter(TopicMastery.notebook_id == notebook_id).all()
    topic_dicts = [
        {
            "topic_name": r.topic_name,
            "bkt_mastery": r.bkt_mastery,
            "fsrs_card_json": r.fsrs_card_json,
            "attempts_count": r.attempts_count or 0,
        }
        for r in rows
    ]
    schedule = compute_topic_schedule(topic_dicts, nb.exam_date)
    weak_count = sum(1 for item in schedule if item["status"] == "weak")
    return {
        "notebook_id": notebook_id,
        "exam_date": nb.exam_date,
        "weak_topics_count": weak_count,
        "topics": schedule,
    }
