import json
from datetime import datetime, timezone
from typing import Optional, Dict, Tuple, List
from fsrs import Scheduler, Card, Rating

_scheduler = Scheduler()


def bkt_update(
    p_known: float,
    is_correct: bool,
    p_learn: float = 0.20,
    p_guess: float = 0.25,
    p_slip: float = 0.10,
) -> float:
    """Bayesian Knowledge Tracing (Corbett & Anderson, 1995) tuned for 4-option MCQs."""
    p_known = max(0.01, min(0.99, float(p_known)))
    if is_correct:
        p_obs = p_known * (1.0 - p_slip) + (1.0 - p_known) * p_guess
        p_post = (p_known * (1.0 - p_slip)) / max(p_obs, 1e-9)
    else:
        p_obs = p_known * p_slip + (1.0 - p_known) * (1.0 - p_guess)
        p_post = (p_known * p_slip) / max(p_obs, 1e-9)
    updated = p_post + (1.0 - p_post) * p_learn
    return round(max(0.01, min(0.99, updated)), 4)


def load_fsrs_card(card_json: Optional[str]) -> Card:
    if not card_json:
        return Card()
    try:
        return Card.from_dict(json.loads(card_json))
    except Exception:
        return Card()


def review_fsrs_card(card_json: Optional[str], rating_value: int) -> Tuple[str, datetime]:
    """
    Updates an FSRS-6 card state.
    rating_value: 1=Again, 2=Hard, 3=Good, 4=Easy
    """
    mapping = {1: Rating.Again, 2: Rating.Hard, 3: Rating.Good, 4: Rating.Easy}
    rating = mapping.get(int(rating_value), Rating.Good)
    card = load_fsrs_card(card_json)
    now = datetime.now(timezone.utc)
    updated_card, _ = _scheduler.review_card(card, rating, now)
    due_at = getattr(updated_card, "due", now)
    return json.dumps(updated_card.to_dict()), due_at


def get_retrievability(card_json: Optional[str], now: Optional[datetime] = None) -> float:
    if not card_json:
        return 1.0
    now = now or datetime.now(timezone.utc)
    card = load_fsrs_card(card_json)
    try:
        if hasattr(_scheduler, "get_card_retrievability"):
            return float(_scheduler.get_card_retrievability(card, now))
        return float(card.get_retrievability(now))
    except Exception:
        stab = float(getattr(card, "stability", None) or 1.0)
        last_rev = getattr(card, "last_review", None) or now
        elapsed_days = max(0.0, (now - last_rev).total_seconds() / 86400.0)
        return float((1.0 + elapsed_days / (9.0 * max(stab, 0.1))) ** -1)


def compute_topic_schedule(topics: List[Dict], exam_date_str: Optional[str] = None) -> List[Dict]:
    """Combines BKT mastery + FSRS retrievability + Exam-Countdown urgency."""
    now = datetime.now(timezone.utc)
    days_until_exam = None
    exam_urgency = 1.0

    if exam_date_str:
        try:
            exam_dt = datetime.fromisoformat(exam_date_str)
            if exam_dt.tzinfo is None:
                exam_dt = exam_dt.replace(tzinfo=timezone.utc)
            days_until_exam = max(1, (exam_dt - now).days)
            exam_urgency = 1.0 + (10.0 / days_until_exam)
        except Exception:
            pass

    ranked = []
    for t in topics:
        bkt = float(t["bkt_mastery"])
        ret = get_retrievability(t.get("fsrs_card_json"), now)
        effective_pct = round(bkt * ret * 100.0, 1)
        priority = round((100.0 - effective_pct) * exam_urgency, 2)

        if effective_pct < 60.0:
            status = "weak"
            action = "Review Today (Priority)"
        elif effective_pct < 75.0:
            status = "moderate"
            action = "Review in 2 Days"
        else:
            status = "mastered"
            action = "Scheduled Maintenance"

        ranked.append({
            "topic_name": t["topic_name"],
            "bkt_mastery_pct": round(bkt * 100.0, 1),
            "fsrs_retrievability_pct": round(ret * 100.0, 1),
            "effective_score_pct": effective_pct,
            "attempts_count": t["attempts_count"],
            "status": status,
            "recommended_action": action,
            "priority_score": priority,
            "days_until_exam": days_until_exam,
        })

    ranked.sort(key=lambda x: x["priority_score"], reverse=True)
    return ranked
