import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, Optional, List, Tuple
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import (
    get_db,
    ensure_utc,
    Notebook,
    Lecture,
    Quiz,
    QuizQuestion,
    FlashcardDeck,
    Flashcard,
    TopicMastery,
)
from services.stage0_pdf import load_subject_chunks
from services.stage2_quiz import generate_study_bundle
from services.stage3_math import (
    bkt_update,
    bkt_update_from_rating,
    normalize_topic_name,
    review_fsrs_card,
    topic_lookup_key,
)

router = APIRouter(tags=["Quizzes & Flashcards (Stage 2 + 3)"])


class GenerateStudyRequest(BaseModel):
    lecture_id: Optional[str] = None
    title: Optional[str] = None
    num_items: int = 5
    source_text: Optional[str] = None
    mode: str = "both"  # "both" | "quiz" | "flashcards"


class QuizAnswerItem(BaseModel):
    question_id: str
    selected_index: int


class QuizSubmitRequest(BaseModel):
    answers: List[QuizAnswerItem]


class FlashcardReviewRequest(BaseModel):
    rating: int = 3  # 1=Again, 2=Hard, 3=Good, 4=Easy


def consolidate_notebook_topics(
    db: Session, notebook_id: str
) -> Tuple[Dict[str, TopicMastery], bool]:
    """
    Merges any legacy duplicate TopicMastery rows sharing the same normalized key
    (e.g., casing differences or prior autoflush=False duplicates).
    Returns (key -> TopicMastery dict, mutated_flag).
    """
    rows = db.query(TopicMastery).filter(TopicMastery.notebook_id == notebook_id).all()
    grouped: Dict[str, List[TopicMastery]] = defaultdict(list)
    for r in rows:
        grouped[topic_lookup_key(r.topic_name)].append(r)

    mutated = False
    result: Dict[str, TopicMastery] = {}

    for key, group in grouped.items():
        # Prefer a row with active attempts and clean casing (not all-lowercase if mixed-case exists)
        group.sort(
            key=lambda x: (
                1 if (x.attempts_count or 0) > 0 else 0,
                0 if str(x.topic_name or "").islower() else 1,
                ensure_utc(x.last_reviewed_at).timestamp() if x.last_reviewed_at else 0.0,
            ),
            reverse=True,
        )
        primary = group[0]
        clean_title = normalize_topic_name(primary.topic_name)
        if primary.topic_name != clean_title:
            primary.topic_name = clean_title
            mutated = True

        if len(group) > 1:
            mutated = True
            total_attempts = sum(max(0, r.attempts_count or 0) for r in group)
            total_correct = sum(max(0, r.correct_count or 0) for r in group)

            attempted_rows = [r for r in group if (r.attempts_count or 0) > 0]
            if attempted_rows and total_attempts > 0:
                weighted_bkt = sum(
                    float(r.bkt_mastery if r.bkt_mastery is not None else 0.35)
                    * max(1, r.attempts_count or 0)
                    for r in attempted_rows
                ) / sum(max(1, r.attempts_count or 0) for r in attempted_rows)
                primary.bkt_mastery = round(max(0.01, min(0.99, weighted_bkt)), 4)

            # Preserve the newest FSRS card state across merged rows
            fsrs_candidates = [r for r in group if r.fsrs_card_json]
            if fsrs_candidates:
                fsrs_candidates.sort(
                    key=lambda r: ensure_utc(r.last_reviewed_at).timestamp()
                    if r.last_reviewed_at
                    else 0.0,
                    reverse=True,
                )
                primary.fsrs_card_json = fsrs_candidates[0].fsrs_card_json

            latest_ts = max(
                (ensure_utc(r.last_reviewed_at) for r in group if r.last_reviewed_at),
                default=datetime.now(timezone.utc),
            )
            primary.attempts_count = total_attempts
            primary.correct_count = min(total_correct, total_attempts)
            primary.last_reviewed_at = latest_ts

            for dup in group[1:]:
                db.delete(dup)

        result[key] = primary

    if mutated:
        db.flush()

    return result, mutated


def _get_or_create_topic(
    db: Session,
    notebook_id: str,
    topic_name: str,
    topic_cache: Optional[Dict[str, TopicMastery]] = None,
) -> TopicMastery:
    clean_name = normalize_topic_name(topic_name)
    key = topic_lookup_key(clean_name)

    if topic_cache is not None and key in topic_cache:
        return topic_cache[key]

    existing_map, _ = consolidate_notebook_topics(db, notebook_id)
    if topic_cache is not None:
        topic_cache.update(existing_map)
    if key in existing_map:
        return existing_map[key]

    tm = TopicMastery(
        notebook_id=notebook_id,
        topic_name=clean_name,
        bkt_mastery=0.35,
        attempts_count=0,
        correct_count=0,
        last_reviewed_at=datetime.now(timezone.utc),
    )
    db.add(tm)
    db.flush()
    if topic_cache is not None:
        topic_cache[key] = tm
    return tm


def _prune_orphaned_topics(db: Session, notebook_id: str) -> None:
    """Removes TopicMastery rows whose topics no longer exist in any completed quiz or reviewed flashcard."""
    active_keys = set()

    completed_quizzes = (
        db.query(Quiz)
        .filter(Quiz.notebook_id == notebook_id, Quiz.status == "completed")
        .all()
    )
    for q in completed_quizzes:
        for item in q.questions:
            active_keys.add(topic_lookup_key(item.topic_name))

    decks = db.query(FlashcardDeck).filter(FlashcardDeck.notebook_id == notebook_id).all()
    for d in decks:
        for c in d.cards:
            if c.fsrs_state_json is not None or c.mastered:
                active_keys.add(topic_lookup_key(c.topic_name))

    rows = db.query(TopicMastery).filter(TopicMastery.notebook_id == notebook_id).all()
    for tm in rows:
        if (tm.attempts_count or 0) <= 0 or topic_lookup_key(tm.topic_name) not in active_keys:
            db.delete(tm)
    db.flush()


def _accuracy_to_fsrs_rating(accuracy: float) -> int:
    if accuracy < 0.60:
        return 1
    if accuracy < 0.75:
        return 2
    if accuracy < 0.90:
        return 3
    return 4


def _serialize_quiz(q: Quiz):
    return {
        "id": q.id,
        "title": q.title,
        "lectureRef": q.lecture_ref,
        "questionCount": len(q.questions),
        "status": q.status,
        "score": q.score,
        "questions": [
            {
                "id": item.id,
                "question": item.question,
                "options": json.loads(item.options_json),
                "correctIndex": item.correct_index,
                "explanation": item.explanation,
                "topicName": normalize_topic_name(item.topic_name),
            }
            for item in q.questions
        ],
    }


def _serialize_deck(d: FlashcardDeck):
    now = datetime.now(timezone.utc)
    due_today = sum(1 for c in d.cards if not c.due_at or ensure_utc(c.due_at) <= now)
    mastered = sum(1 for c in d.cards if c.mastered)
    return {
        "id": d.id,
        "title": d.title,
        "lectureRef": d.lecture_ref,
        "totalCards": len(d.cards),
        "masteredCount": mastered,
        "dueToday": due_today,
        "cards": [
            {
                "id": c.id,
                "front": c.front,
                "back": c.back,
                "topicName": normalize_topic_name(c.topic_name),
                "mastered": c.mastered,
                "dueAt": ensure_utc(c.due_at).isoformat() if c.due_at else None,
            }
            for c in d.cards
        ],
    }


def _gather_context(
    notebook_id: str,
    lecture_id: Optional[str],
    source_text: Optional[str],
    db: Session,
    focus_topic: Optional[str] = None,
):
    if source_text and source_text.strip():
        return source_text.strip(), "Grounded Chat", "Chat Concept"
    chunks = load_subject_chunks(notebook_id)
    if lecture_id:
        chunks = [c for c in chunks if c.get("lecture_id") == lecture_id]
        lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        ref = f"Lec {lec.number}" if lec else "Lecture"
        topic = normalize_topic_name(lec.title if lec else "Lecture Concepts")
    else:
        ref = "All Lectures"
        topic = "Course Concepts"
    if not chunks:
        raise HTTPException(status_code=400, detail="Upload and finish processing a PDF first.")

    # Prioritize chunks matching focus_topic keywords when practicing a specific weak topic
    sampled = []
    if focus_topic and focus_topic.strip():
        keywords = [
            w for w in normalize_topic_name(focus_topic).lower().split() if len(w) >= 3
        ]
        if keywords:
            scored = []
            for idx, ch in enumerate(chunks):
                txt_low = str(ch.get("text", "")).lower()
                hits = sum(1 for kw in keywords if kw in txt_low)
                if hits > 0:
                    scored.append((hits, idx, ch))
            scored.sort(key=lambda x: (-x[0], x[1]))
            sampled = [item[2] for item in scored[:10]]

    if len(sampled) < 10:
        seen_ids = {id(c) for c in sampled}
        step = max(1, len(chunks) // 10)
        for ch in chunks[::step]:
            if id(ch) not in seen_ids:
                sampled.append(ch)
                seen_ids.add(id(ch))
            if len(sampled) >= 10:
                break

    combined = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in sampled[:10])
    return combined, ref, topic


@router.get("/notebooks/{notebook_id}/quizzes")
def list_quizzes(notebook_id: str, db: Session = Depends(get_db)):
    quizzes = (
        db.query(Quiz).filter(Quiz.notebook_id == notebook_id).order_by(Quiz.created_at.desc()).all()
    )
    return [_serialize_quiz(q) for q in quizzes]


@router.get("/notebooks/{notebook_id}/decks")
def list_decks(notebook_id: str, db: Session = Depends(get_db)):
    decks = (
        db.query(FlashcardDeck)
        .filter(FlashcardDeck.notebook_id == notebook_id)
        .order_by(FlashcardDeck.created_at.desc())
        .all()
    )
    return [_serialize_deck(d) for d in decks]


@router.delete("/quizzes/{quiz_id}")
def delete_quiz(quiz_id: str, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    notebook_id = quiz.notebook_id
    db.delete(quiz)
    db.flush()
    _prune_orphaned_topics(db, notebook_id)
    db.commit()
    return {"deleted": True}


@router.delete("/decks/{deck_id}")
def delete_deck(deck_id: str, db: Session = Depends(get_db)):
    deck = db.query(FlashcardDeck).filter(FlashcardDeck.id == deck_id).first()
    if not deck:
        raise HTTPException(status_code=404, detail="Flashcard deck not found")
    notebook_id = deck.notebook_id
    db.delete(deck)
    db.flush()
    _prune_orphaned_topics(db, notebook_id)
    db.commit()
    return {"deleted": True}


@router.post("/notebooks/{notebook_id}/study/generate")
def generate_quiz_and_deck(
    notebook_id: str, payload: GenerateStudyRequest, db: Session = Depends(get_db)
):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")

    mode = payload.mode.strip().lower()
    if mode not in ("both", "quiz", "flashcards"):
        mode = "both"

    custom_title = payload.title.strip() if payload.title and payload.title.strip() else None
    context, ref, default_topic = _gather_context(
        notebook_id, payload.lecture_id, payload.source_text, db, focus_topic=custom_title
    )
    effective_hint = normalize_topic_name(custom_title, fallback=default_topic) if custom_title else default_topic
    items = generate_study_bundle(
        context, num_items=max(1, min(payload.num_items, 10)), topic_hint=effective_hint
    )
    if not items:
        raise HTTPException(
            status_code=500, detail="Model could not parse valid study items. Try again."
        )

    title = custom_title or default_topic
    quiz = None
    deck = None

    if mode in ("both", "quiz"):
        quiz = Quiz(notebook_id=notebook_id, lecture_id=payload.lecture_id, title=title, lecture_ref=ref)
        db.add(quiz)
    if mode in ("both", "flashcards"):
        deck = FlashcardDeck(
            notebook_id=notebook_id, lecture_id=payload.lecture_id, title=title, lecture_ref=ref
        )
        db.add(deck)
    db.flush()

    for it in items:
        clean_topic = normalize_topic_name(it.get("topic_name"), fallback=effective_hint)
        if quiz is not None:
            db.add(
                QuizQuestion(
                    quiz_id=quiz.id,
                    question=it["question"],
                    options_json=json.dumps(it["options"]),
                    correct_index=it["correct_index"],
                    explanation=it["explanation"],
                    topic_name=clean_topic,
                    source_ref=ref,
                )
            )
        if deck is not None:
            db.add(
                Flashcard(
                    deck_id=deck.id,
                    front=it["flashcard_front"],
                    back=it["flashcard_back"],
                    topic_name=clean_topic,
                )
            )

    db.commit()
    if quiz is not None:
        db.refresh(quiz)
    if deck is not None:
        db.refresh(deck)
    return {
        "quiz": _serialize_quiz(quiz) if quiz is not None else None,
        "deck": _serialize_deck(deck) if deck is not None else None,
    }


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(quiz_id: str, payload: QuizSubmitRequest, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    q_map = {q.id: q for q in quiz.questions}

    # Deduplicate answers by question_id (preserving final choice) to prevent double-counting
    dedup_answers: Dict[str, int] = {}
    for ans in payload.answers:
        if ans.question_id in q_map:
            dedup_answers[ans.question_id] = ans.selected_index

    topic_cache, _ = consolidate_notebook_topics(db, quiz.notebook_id)
    now = datetime.now(timezone.utc)
    correct = 0
    total = max(len(quiz.questions), 1)
    topic_results: Dict[str, List[bool]] = defaultdict(list)

    for question_id, selected_index in dedup_answers.items():
        q = q_map[question_id]
        is_right = selected_index == q.correct_index
        if is_right:
            correct += 1

        clean_topic = normalize_topic_name(q.topic_name)
        t_key = topic_lookup_key(clean_topic)
        topic_results[t_key].append(is_right)

        tm = _get_or_create_topic(db, quiz.notebook_id, clean_topic, topic_cache=topic_cache)
        tm.bkt_mastery = bkt_update(tm.bkt_mastery, is_right)
        tm.attempts_count = (tm.attempts_count or 0) + 1
        tm.correct_count = (tm.correct_count or 0) + (1 if is_right else 0)
        tm.last_reviewed_at = now

    for t_key, outcomes in topic_results.items():
        tm = topic_cache[t_key]
        acc = sum(1 for ok in outcomes if ok) / max(len(outcomes), 1)
        tm.fsrs_card_json, _ = review_fsrs_card(tm.fsrs_card_json, _accuracy_to_fsrs_rating(acc))

    quiz.score = max(0, min(100, round((correct / total) * 100)))
    quiz.status = "completed"
    db.commit()
    db.refresh(quiz)
    return _serialize_quiz(quiz)


@router.post("/flashcards/{card_id}/review")
def review_flashcard(card_id: str, payload: FlashcardReviewRequest, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    rating = max(1, min(4, int(payload.rating)))
    card.fsrs_state_json, card.due_at = review_fsrs_card(card.fsrs_state_json, rating)
    card.mastered = rating >= 3

    notebook_id = card.deck.notebook_id
    topic_cache, _ = consolidate_notebook_topics(db, notebook_id)
    tm = _get_or_create_topic(db, notebook_id, card.topic_name, topic_cache=topic_cache)

    tm.bkt_mastery = bkt_update_from_rating(tm.bkt_mastery, rating)
    tm.fsrs_card_json, _ = review_fsrs_card(tm.fsrs_card_json, rating)
    tm.attempts_count = (tm.attempts_count or 0) + 1
    tm.correct_count = (tm.correct_count or 0) + (1 if rating >= 3 else 0)
    tm.last_reviewed_at = datetime.now(timezone.utc)

    db.commit()
    return {
        "id": card.id,
        "mastered": card.mastered,
        "dueAt": ensure_utc(card.due_at).isoformat(),
    }
