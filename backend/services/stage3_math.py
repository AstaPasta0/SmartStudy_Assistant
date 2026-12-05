import json
import math
import re
from datetime import date, datetime, timezone
from typing import Optional, Dict, Tuple, List
from fsrs import Scheduler, Card, Rating

_scheduler = Scheduler()


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_topic_name(name: Optional[str], fallback: str = "Core Concepts") -> str:
    """Normalizes topic names so quizzes and flashcards map to the same mastery entry."""
    cleaned = " ".join(str(name or "").strip().split())
    cleaned = cleaned.strip("\"'`")
    cleaned = re.sub(r"[.:;,\-]+$", "", cleaned).strip()
    return cleaned if cleaned else fallback


def topic_lookup_key(name: Optional[str]) -> str:
    return normalize_topic_name(name).lower()


def bkt_update(
    p_known: float,
    is_correct: bool,
    p_learn: float = 0.20,
    p_guess: float = 0.25,
    p_slip: float = 0.10,
) -> float:
    """Bayesian Knowledge Tracing (Corbett & Anderson, 1995) tuned for 4-option MCQs."""
    try:
        pk = float(p_known)
        if not math.isfinite(pk):
            pk = 0.35
    except (TypeError, ValueError):
        pk = 0.35

    pk = max(0.01, min(0.99, pk))
    p_learn = max(0.0, min(0.95, float(p_learn)))
    p_guess = max(0.01, min(0.95, float(p_guess)))
    p_slip = max(0.01, min(0.95, float(p_slip)))

    if is_correct:
        p_obs = pk * (1.0 - p_slip) + (1.0 - pk) * p_guess
        p_post = (pk * (1.0 - p_slip)) / max(p_obs, 1e-9)
    else:
        p_obs = pk * p_slip + (1.0 - pk) * (1.0 - p_guess)
        p_post = (pk * p_slip) / max(p_obs, 1e-9)
    updated = p_post + (1.0 - p_post) * p_learn
    return round(max(0.01, min(0.99, updated)), 4)


def bkt_update_from_rating(p_known: float, rating_value: int) -> float:
    """Maps FSRS 1-4 recall ratings to nuanced BKT updates."""
    r = max(1, min(4, int(rating_value)))
    if r == 1:  # Again (forgot)
        return bkt_update(p_known, False)
    if r == 2:  # Hard (recalled with effort)
        return bkt_update(p_known, True, p_learn=0.12, p_guess=0.40, p_slip=0.15)
    if r == 3:  # Good (solid recall)
        return bkt_update(p_known, True)
    # Easy (instant confident recall)
    return bkt_update(p_known, True, p_learn=0.30, p_guess=0.15, p_slip=0.05)


def load_fsrs_card(card_json: Optional[str]) -> Card:
    if not card_json:
        return Card()
    try:
        card = Card.from_dict(json.loads(card_json))
        card.due = _ensure_utc(card.due) or datetime.now(timezone.utc)
        card.last_review = _ensure_utc(card.last_review)
        return card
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
    due_at = _ensure_utc(getattr(updated_card, "due", now)) or now
    return json.dumps(updated_card.to_dict()), due_at


def get_retrievability(card_json: Optional[str], now: Optional[datetime] = None) -> float:
    if not card_json:
        return 1.0
    now_utc = _ensure_utc(now) or datetime.now(timezone.utc)
    card = load_fsrs_card(card_json)
    if card.last_review is None or card.stability is None or card.stability <= 0:
        return 1.0
    try:
        if hasattr(_scheduler, "get_card_retrievability"):
            val = float(_scheduler.get_card_retrievability(card, now_utc))
        else:
            val = float(card.get_retrievability(now_utc))
    except Exception:
        stab = float(getattr(card, "stability", None) or 1.0)
        last_rev = _ensure_utc(getattr(card, "last_review", None)) or now_utc
        elapsed_days = max(0.0, (now_utc - last_rev).total_seconds() / 86400.0)
        val = float((1.0 + elapsed_days / (9.0 * max(stab, 0.1))) ** -1)

    if not math.isfinite(val):
        return 1.0
    return max(0.0, min(1.0, val))


def compute_days_until_exam(
    exam_date_str: Optional[str], now: Optional[datetime] = None
) -> Optional[int]:
    """Computes whole calendar days until exam (negative if past, 0 if today, None if unset)."""
    if not exam_date_str or not str(exam_date_str).strip():
        return None
    now_utc = _ensure_utc(now) or datetime.now(timezone.utc)
    raw = str(exam_date_str).strip()
    try:
        if len(raw) == 10:
            exam_day = date.fromisoformat(raw)
        else:
            exam_dt = datetime.fromisoformat(raw)
            exam_day = (_ensure_utc(exam_dt) or now_utc).date()
        return (exam_day - now_utc.date()).days
    except Exception:
        return None


def compute_topic_schedule(topics: List[Dict], exam_date_str: Optional[str] = None) -> List[Dict]:
    """Combines BKT mastery + FSRS retrievability + Exam-Countdown urgency."""
    now = datetime.now(timezone.utc)
    days_until_exam = compute_days_until_exam(exam_date_str, now)

    if days_until_exam is None or days_until_exam < 0:
        exam_urgency = 1.0
    elif days_until_exam == 0:
        exam_urgency = 1.0 + (10.0 / 0.5)
    else:
        exam_urgency = 1.0 + (10.0 / days_until_exam)

    ranked = []
    for t in topics:
        try:
            raw_bkt = float(t.get("bkt_mastery", 0.35))
            if not math.isfinite(raw_bkt):
                raw_bkt = 0.35
        except (TypeError, ValueError):
            raw_bkt = 0.35

        bkt = max(0.0, min(1.0, raw_bkt))
        ret = get_retrievability(t.get("fsrs_card_json"), now)
        bkt_pct = round(max(0.0, min(100.0, bkt * 100.0)), 1)
        ret_pct = round(max(0.0, min(100.0, ret * 100.0)), 1)
        effective_pct = round(max(0.0, min(100.0, bkt * ret * 100.0)), 1)
        priority = round(max(0.0, (100.0 - effective_pct) * exam_urgency), 2)
        attempts = max(0, int(t.get("attempts_count") or 0))
        clean_name = normalize_topic_name(t.get("topic_name"))

        if effective_pct < 60.0:
            status = "weak"
            action = (
                "Exam Today — Urgent Review"
                if days_until_exam == 0
                else "Review Today (Priority)"
            )
        elif effective_pct < 80.0:
            status = "moderate"
            action = (
                "Brush Up Before Exam"
                if days_until_exam is not None and 0 <= days_until_exam <= 2
                else "Review in 2 Days"
            )
        else:
            status = "mastered"
            action = "Scheduled Maintenance"

        ranked.append({
            "topic_name": clean_name,
            "bkt_mastery_pct": bkt_pct,
            "fsrs_retrievability_pct": ret_pct,
            "effective_score_pct": effective_pct,
            "attempts_count": attempts,
            "status": status,
            "recommended_action": action,
            "priority_score": priority,
            "days_until_exam": days_until_exam,
        })

    ranked.sort(
        key=lambda x: (-x["priority_score"], x["effective_score_pct"], x["topic_name"].lower())
    )
    return ranked
