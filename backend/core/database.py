import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    create_engine,
    event,
    text,
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Text,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from core.config import DATABASE_URL

is_sqlite = DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False, "timeout": 15} if is_sqlite else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


class Notebook(Base):
    __tablename__ = "notebooks"
    id = Column(String, primary_key=True, default=lambda: new_id("nb"))
    title = Column(String, nullable=False)
    course_code = Column(String, default="CS 101")
    semester = Column(String, default="Spring 2026")
    description = Column(Text, default="")
    accent_color = Column(String, default="#1d4ed8")
    exam_date = Column(String, nullable=True)  # ISO YYYY-MM-DD
    archived = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    lectures = relationship("Lecture", back_populates="notebook", cascade="all, delete-orphan")
    messages = relationship("ChatMessage", back_populates="notebook", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="notebook", cascade="all, delete-orphan")
    decks = relationship("FlashcardDeck", back_populates="notebook", cascade="all, delete-orphan")
    topics = relationship("TopicMastery", back_populates="notebook", cascade="all, delete-orphan")


class Lecture(Base):
    __tablename__ = "lectures"
    id = Column(String, primary_key=True, default=lambda: new_id("lec"))
    notebook_id = Column(String, ForeignKey("notebooks.id"), nullable=False)
    number = Column(String, default="01")
    title = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    slides_count = Column(Integer, default=0)
    processed_pages = Column(Integer, default=0)
    text_pages = Column(Integer, default=0)
    diagram_pages = Column(Integer, default=0)
    pending_vision_pages = Column(Integer, default=0)
    status = Column(String, default="uploaded")  # uploaded | queued | processing | paused | ready | error
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    notebook = relationship("Notebook", back_populates="lectures")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(String, primary_key=True, default=lambda: new_id("msg"))
    notebook_id = Column(String, ForeignKey("notebooks.id"), nullable=False)
    role = Column(String, nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    citations_json = Column(Text, default="[]")
    status = Column(String, default="ANSWERED")
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    notebook = relationship("Notebook", back_populates="messages")


class Quiz(Base):
    __tablename__ = "quizzes"
    id = Column(String, primary_key=True, default=lambda: new_id("quiz"))
    notebook_id = Column(String, ForeignKey("notebooks.id"), nullable=False)
    lecture_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    lecture_ref = Column(String, default="All Lectures")
    status = Column(String, default="not_started")  # not_started | in_progress | completed
    score = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    notebook = relationship("Notebook", back_populates="quizzes")
    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id = Column(String, primary_key=True, default=lambda: new_id("q"))
    quiz_id = Column(String, ForeignKey("quizzes.id"), nullable=False)
    question = Column(Text, nullable=False)
    options_json = Column(Text, nullable=False)
    correct_index = Column(Integer, nullable=False)
    explanation = Column(Text, default="")
    topic_name = Column(String, default="General")
    source_ref = Column(String, default="")

    quiz = relationship("Quiz", back_populates="questions")


class FlashcardDeck(Base):
    __tablename__ = "flashcard_decks"
    id = Column(String, primary_key=True, default=lambda: new_id("deck"))
    notebook_id = Column(String, ForeignKey("notebooks.id"), nullable=False)
    lecture_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    lecture_ref = Column(String, default="All Lectures")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    notebook = relationship("Notebook", back_populates="decks")
    cards = relationship("Flashcard", back_populates="deck", cascade="all, delete-orphan")


class Flashcard(Base):
    __tablename__ = "flashcards"
    id = Column(String, primary_key=True, default=lambda: new_id("card"))
    deck_id = Column(String, ForeignKey("flashcard_decks.id"), nullable=False)
    front = Column(Text, nullable=False)
    back = Column(Text, nullable=False)
    topic_name = Column(String, default="General")
    mastered = Column(Boolean, default=False)
    fsrs_state_json = Column(Text, nullable=True)
    due_at = Column(DateTime(timezone=True), default=utcnow)

    deck = relationship("FlashcardDeck", back_populates="cards")


class TopicMastery(Base):
    __tablename__ = "topic_mastery"
    id = Column(String, primary_key=True, default=lambda: new_id("tm"))
    notebook_id = Column(String, ForeignKey("notebooks.id"), nullable=False)
    topic_name = Column(String, nullable=False)
    bkt_mastery = Column(Float, default=0.35)
    fsrs_card_json = Column(Text, nullable=True)
    attempts_count = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    last_reviewed_at = Column(DateTime(timezone=True), default=utcnow)

    notebook = relationship("Notebook", back_populates="topics")


def _run_lightweight_migrations():
    """Safely adds new columns to existing local SQLite databases without losing user data."""
    if not is_sqlite:
        return
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(lectures)")).fetchall()}
        if "pending_vision_pages" not in cols:
            conn.execute(text("ALTER TABLE lectures ADD COLUMN pending_vision_pages INTEGER DEFAULT 0"))
            print("[DB] Migrated lectures table: added pending_vision_pages column.")


def init_db():
    Base.metadata.create_all(bind=engine)
    _run_lightweight_migrations()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
