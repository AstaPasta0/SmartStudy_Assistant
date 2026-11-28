import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional, List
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
from services.stage3_math import bkt_update, review_fsrs_card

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


def _get_or_create_topic(db: Session, notebook_id: str, topic_name: str) -> TopicMastery:
    tm = (
        db.query(TopicMastery)
        .filter(TopicMastery.notebook_id == notebook_id, TopicMastery.topic_name == topic_name)
        .first()
    )
    if not tm:
        tm = TopicMastery(notebook_id=notebook_id, topic_name=topic_name, bkt_mastery=0.35)
        db.add(tm)
    return tm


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
                "topicName": item.topic_name,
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
                "topicName": c.topic_name,
                "mastered": c.mastered,
                "dueAt": c.due_at.isoformat() if c.due_at else None,
            }
            for c in d.cards
        ],
    }


def _gather_context(
    notebook_id: str, lecture_id: Optional[str], source_text: Optional[str], db: Session
):
    if source_text and source_text.strip():
        return source_text.strip(), "Grounded Chat", "Chat Concept"
    chunks = load_subject_chunks(notebook_id)
    if lecture_id:
        chunks = [c for c in chunks if c.get("lecture_id") == lecture_id]
        lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        ref = f"Lec {lec.number}" if lec else "Lecture"
        topic = lec.title if lec else "Lecture Concepts"
    else:
        ref = "All Lectures"
        topic = "Course Concepts"
    if not chunks:
        raise HTTPException(status_code=400, detail="Upload and finish processing a PDF first.")
    step = max(1, len(chunks) // 10)
    sampled = chunks[::step][:10]
    combined = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in sampled)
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
    db.delete(quiz)
    db.commit()
    return {"deleted": True}


@router.delete("/decks/{deck_id}")
def delete_deck(deck_id: str, db: Session = Depends(get_db)):
    deck = db.query(FlashcardDeck).filter(FlashcardDeck.id == deck_id).first()
    if not deck:
        raise HTTPException(status_code=404, detail="Flashcard deck not found")
    db.delete(deck)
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

    context, ref, default_topic = _gather_context(
        notebook_id, payload.lecture_id, payload.source_text, db
    )
    items = generate_study_bundle(
        context, num_items=max(1, min(payload.num_items, 10)), topic_hint=default_topic
    )
    if not items:
        raise HTTPException(
            status_code=500, detail="Model could not parse valid study items. Try again."
        )

    title = payload.title or default_topic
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
        if quiz is not None:
            db.add(
                QuizQuestion(
                    quiz_id=quiz.id,
                    question=it["question"],
                    options_json=json.dumps(it["options"]),
                    correct_index=it["correct_index"],
                    explanation=it["explanation"],
                    topic_name=it["topic_name"] or default_topic,
                    source_ref=ref,
                )
            )
        if deck is not None:
            db.add(
                Flashcard(
                    deck_id=deck.id,
                    front=it["flashcard_front"],
                    back=it["flashcard_back"],
                    topic_name=it["topic_name"] or default_topic,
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
    correct = 0
    total = max(len(quiz.questions), len(payload.answers), 1)
    topic_results = defaultdict(list)

    for ans in payload.answers:
        q = q_map.get(ans.question_id)
        if not q:
            continue
        is_right = ans.selected_index == q.correct_index
        if is_right:
            correct += 1
        topic_results[q.topic_name].append(is_right)

        tm = _get_or_create_topic(db, quiz.notebook_id, q.topic_name)
        tm.bkt_mastery = bkt_update(tm.bkt_mastery, is_right)
        tm.attempts_count = (tm.attempts_count or 0) + 1
        tm.correct_count = (tm.correct_count or 0) + (1 if is_right else 0)
        tm.last_reviewed_at = datetime.now(timezone.utc)

    for topic_name, outcomes in topic_results.items():
        tm = _get_or_create_topic(db, quiz.notebook_id, topic_name)
        acc = sum(1 for ok in outcomes if ok) / max(len(outcomes), 1)
        tm.fsrs_card_json, _ = review_fsrs_card(tm.fsrs_card_json, _accuracy_to_fsrs_rating(acc))

    quiz.score = round((correct / total) * 100)
    quiz.status = "completed"
    db.commit()
    db.refresh(quiz)
    return _serialize_quiz(quiz)


@router.post("/flashcards/{card_id}/review")
def review_flashcard(card_id: str, payload: FlashcardReviewRequest, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    card.fsrs_state_json, card.due_at = review_fsrs_card(card.fsrs_state_json, payload.rating)
    card.mastered = payload.rating >= 3

    tm = _get_or_create_topic(db, card.deck.notebook_id, card.topic_name)
    is_right = payload.rating >= 3
    tm.bkt_mastery = bkt_update(tm.bkt_mastery, is_right)
    tm.fsrs_card_json, _ = review_fsrs_card(tm.fsrs_card_json, payload.rating)
    tm.attempts_count = (tm.attempts_count or 0) + 1
    tm.correct_count = (tm.correct_count or 0) + (1 if is_right else 0)
    tm.last_reviewed_at = datetime.now(timezone.utc)

    db.commit()
    return {"id": card.id, "mastered": card.mastered, "dueAt": card.due_at.isoformat()}
