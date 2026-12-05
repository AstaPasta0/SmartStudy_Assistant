import uuid
import shutil
from pathlib import Path
from typing import Optional, List
import pymupdf
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import get_db, utcnow, Notebook, Lecture, ChatMessage
from services.stage0_pdf import (
    subject_dir,
    enqueue_lecture,
    pause_lecture,
    cancel_lecture,
    remove_lecture_chunks,
    get_lecture_live_detail,
    get_queue_position,
)

router = APIRouter(prefix="/notebooks", tags=["Notebooks & Lectures"])


class NotebookCreate(BaseModel):
    title: str
    course_code: str = "CS 101"
    semester: str = "Spring 2026"
    description: str = ""
    accent_color: str = "#1d4ed8"
    exam_date: Optional[str] = None


class NotebookUpdate(BaseModel):
    title: Optional[str] = None
    course_code: Optional[str] = None
    semester: Optional[str] = None
    description: Optional[str] = None
    exam_date: Optional[str] = None
    archived: Optional[bool] = None


class AnalyzeBatchRequest(BaseModel):
    lecture_ids: List[str]
    fast_text_only: bool = False
    mode: Optional[str] = None  # "full" | "fast" | "vision_only"


def _serialize_notebook(nb: Notebook, db: Session):
    lectures = (
        db.query(Lecture)
        .filter(Lecture.notebook_id == nb.id)
        .order_by(Lecture.created_at.desc())
        .all()
    )
    last_user_msg = (
        db.query(ChatMessage)
        .filter(ChatMessage.notebook_id == nb.id, ChatMessage.role == "user")
        .order_by(ChatMessage.created_at.desc())
        .first()
    )
    return {
        "id": nb.id,
        "title": nb.title,
        "course_code": nb.course_code,
        "semester": nb.semester,
        "description": nb.description,
        "accent_color": nb.accent_color,
        "exam_date": nb.exam_date,
        "archived": nb.archived,
        "decks_count": len(lectures),
        "ready_decks_count": sum(1 for l in lectures if l.status == "ready"),
        "slides_count": sum(l.slides_count or 0 for l in lectures),
        "last_question": last_user_msg.content if last_user_msg else None,
        "updated_at": nb.updated_at.isoformat() if nb.updated_at else None,
    }


def _serialize_lecture(lec: Lecture):
    return {
        "id": lec.id,
        "notebook_id": lec.notebook_id,
        "number": lec.number,
        "title": lec.title,
        "fileName": lec.file_name,
        "slidesCount": lec.slides_count,
        "processedPages": lec.processed_pages,
        "textPages": lec.text_pages,
        "diagramPages": lec.diagram_pages,
        "pendingVisionPages": lec.pending_vision_pages or 0,
        "status": lec.status,
        "stageDetail": get_lecture_live_detail(lec.id),
        "queuePosition": get_queue_position(lec.id),
        "errorMessage": lec.error_message,
    }


@router.get("")
def list_notebooks(db: Session = Depends(get_db)):
    nbs = db.query(Notebook).order_by(Notebook.updated_at.desc()).all()
    return [_serialize_notebook(nb, db) for nb in nbs]


@router.post("")
def create_notebook(payload: NotebookCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if isinstance(data.get("exam_date"), str):
        data["exam_date"] = data["exam_date"].strip() or None
    nb = Notebook(**data)
    db.add(nb)
    db.commit()
    db.refresh(nb)
    subject_dir(nb.id)
    return _serialize_notebook(nb, db)


@router.get("/lectures/{lecture_id}/status")
def lecture_status(lecture_id: str, db: Session = Depends(get_db)):
    lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")
    return _serialize_lecture(lec)


@router.get("/lectures/{lecture_id}/slide/{page_num}")
def render_lecture_slide_image(
    lecture_id: str,
    page_num: int,
    dpi: int = Query(default=160, ge=96, le=240),
    db: Session = Depends(get_db),
):
    """Renders a single PDF page as a crisp cached PNG image (100% immune to IDM)."""
    lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lec or not Path(lec.file_path).exists():
        raise HTTPException(status_code=404, detail="Lecture file not found")

    cache_dir = subject_dir(lec.notebook_id) / "slides_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached_png = cache_dir / f"{lec.id}_p{page_num}_d{dpi}.png"

    if not cached_png.exists():
        with pymupdf.open(lec.file_path) as doc:
            if page_num < 1 or page_num > len(doc):
                raise HTTPException(status_code=404, detail=f"Slide {page_num} out of range (1-{len(doc)})")
            pix = doc[page_num - 1].get_pixmap(dpi=dpi)
            pix.save(str(cached_png))

    return FileResponse(
        path=str(cached_png),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/lectures/{lecture_id}/source-bytes")
def download_lecture_source(lecture_id: str, db: Session = Depends(get_db)):
    lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lec or not Path(lec.file_path).exists():
        raise HTTPException(status_code=404, detail="Source file not found")
    return FileResponse(
        path=lec.file_path,
        media_type="application/octet-stream",
        filename=lec.file_name,
    )


@router.post("/lectures/{lecture_id}/analyze")
def analyze_single_lecture(
    lecture_id: str,
    fast_text_only: bool = Query(default=False),
    mode: Optional[str] = Query(default=None),  # "full" | "fast" | "vision_only"
    db: Session = Depends(get_db),
):
    """Queues (or resumes, or upgrades with +Vision) ONE lecture into the sequential Stage 0 worker."""
    lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if lec.status in ("queued", "processing"):
        return _serialize_lecture(lec)

    resolved_mode = mode if mode in ("full", "fast", "vision_only") else ("fast" if fast_text_only else "full")

    if lec.status not in ("paused", "ready") and resolved_mode != "vision_only":
        lec.processed_pages = 0
        lec.text_pages = 0
        lec.diagram_pages = 0
    lec.status = "queued"
    lec.error_message = None
    db.commit()
    enqueue_lecture(lec.notebook_id, lec.id, mode=resolved_mode)
    db.refresh(lec)
    return _serialize_lecture(lec)


@router.post("/lectures/{lecture_id}/pause")
def pause_single_lecture(lecture_id: str, db: Session = Depends(get_db)):
    lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if lec.status not in ("queued", "processing"):
        return _serialize_lecture(lec)

    outcome = pause_lecture(lec.id)
    if outcome == "paused_from_queue":
        lec.status = "paused"
        db.commit()
        db.refresh(lec)
    return _serialize_lecture(lec)


@router.post("/lectures/{lecture_id}/cancel")
def cancel_single_lecture(lecture_id: str, db: Session = Depends(get_db)):
    lec = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")

    outcome = cancel_lecture(lec.id)
    if outcome != "cancelling_active":
        # If it already had fast-indexed text (pending_vision_pages > 0 or text_pages > 0), keep it usable or reset cleanly
        if (lec.pending_vision_pages or 0) > 0 and (lec.text_pages or 0) > 0:
            lec.status = "ready"
        else:
            lec.status = "uploaded"
            lec.processed_pages = 0
            lec.text_pages = 0
            lecture_reset_pending = 0
            lec.diagram_pages = 0
            lec.pending_vision_pages = lecture_reset_pending
        lec.error_message = None
        db.commit()
        db.refresh(lec)
    return _serialize_lecture(lec)


@router.get("/{notebook_id}")
def get_notebook(notebook_id: str, db: Session = Depends(get_db)):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")
    data = _serialize_notebook(nb, db)
    lectures = (
        db.query(Lecture)
        .filter(Lecture.notebook_id == notebook_id)
        .order_by(Lecture.created_at.desc())
        .all()
    )
    data["lectures"] = [_serialize_lecture(l) for l in lectures]
    return data


@router.patch("/{notebook_id}")
def update_notebook(notebook_id: str, payload: NotebookUpdate, db: Session = Depends(get_db)):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")
    updates = payload.model_dump(exclude_unset=True)
    if "exam_date" in updates:
        raw_exam = updates["exam_date"]
        updates["exam_date"] = raw_exam.strip() or None if isinstance(raw_exam, str) else None
    for k, v in updates.items():
        if k != "exam_date" and v is None:
            continue
        setattr(nb, k, v)
    nb.updated_at = utcnow()
    db.commit()
    db.refresh(nb)
    return _serialize_notebook(nb, db)


@router.delete("/{notebook_id}")
def delete_notebook(notebook_id: str, db: Session = Depends(get_db)):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")
    # Cancel any active/queued lectures first so Windows releases PDF file handles cleanly
    for lec in nb.lectures:
        cancel_lecture(lec.id)
    db.delete(nb)
    db.commit()
    sdir = subject_dir(notebook_id)
    if sdir.exists():
        shutil.rmtree(sdir, ignore_errors=True)
    return {"deleted": True}


def _save_pdf_without_processing(notebook_id: str, file: UploadFile, db: Session) -> Lecture:
    safe_name = Path(file.filename or "lecture.pdf").name
    if not safe_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail=f"Only PDF files are supported ({safe_name}).")

    existing = db.query(Lecture).filter(Lecture.notebook_id == notebook_id).all()
    max_num = max((int(l.number) for l in existing if str(l.number).isdigit()), default=0)
    lec_num = str(max_num + 1).zfill(2)
    clean_title = Path(safe_name).stem

    pdf_dir = subject_dir(notebook_id) / "pdfs"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    dest_path = pdf_dir / f"{lec_num}_{uuid.uuid4().hex[:6]}_{safe_name}"
    with open(dest_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    page_count = 0
    try:
        with pymupdf.open(str(dest_path)) as doc:
            page_count = len(doc)
    except Exception:
        page_count = 0

    lec = Lecture(
        notebook_id=notebook_id,
        number=lec_num,
        title=clean_title,
        file_name=safe_name,
        file_path=str(dest_path),
        slides_count=page_count,
        processed_pages=0,
        pending_vision_pages=0,
        status="uploaded",
    )
    db.add(lec)
    db.flush()
    return lec


@router.post("/{notebook_id}/lectures")
async def upload_lecture_pdfs(
    notebook_id: str,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")

    created: List[Lecture] = []
    for f in files:
        created.append(_save_pdf_without_processing(notebook_id, f, db))

    nb.updated_at = utcnow()
    db.commit()
    for lec in created:
        db.refresh(lec)
    return [_serialize_lecture(l) for l in created]


@router.post("/{notebook_id}/lectures/analyze-batch")
def analyze_lecture_batch(
    notebook_id: str, payload: AnalyzeBatchRequest, db: Session = Depends(get_db)
):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")

    resolved_mode = (
        payload.mode if payload.mode in ("full", "fast", "vision_only")
        else ("fast" if payload.fast_text_only else "full")
    )

    queued = []
    for lid in payload.lecture_ids:
        lec = db.query(Lecture).filter(Lecture.id == lid, Lecture.notebook_id == notebook_id).first()
        if not lec:
            continue
        if lec.status not in ("queued", "processing"):
            if lec.status != "paused" and resolved_mode != "vision_only":
                lec.processed_pages = 0
            lec.status = "queued"
            lec.error_message = None
            db.commit()
            enqueue_lecture(notebook_id, lec.id, mode=resolved_mode)
        db.refresh(lec)
        queued.append(_serialize_lecture(lec))
    return queued


@router.delete("/{notebook_id}/lectures/{lecture_id}")
def delete_lecture(notebook_id: str, lecture_id: str, db: Session = Depends(get_db)):
    lec = db.query(Lecture).filter(Lecture.id == lecture_id, Lecture.notebook_id == notebook_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")
    cancel_lecture(lec.id)
    file_path = Path(lec.file_path)
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    cache_dir = subject_dir(notebook_id) / "slides_cache"
    if cache_dir.exists():
        for png in cache_dir.glob(f"{lec.id}_p*.png"):
            png.unlink(missing_ok=True)
    db.delete(lec)
    db.commit()
    remove_lecture_chunks(notebook_id, lecture_id)
    return {"deleted": True}
