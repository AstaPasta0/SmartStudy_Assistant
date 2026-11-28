import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import get_db, utcnow, Notebook, ChatMessage
from services.stage1_rag import answer_question

router = APIRouter(prefix="/notebooks", tags=["Grounded Chat (Stage 1)"])


class ChatRequest(BaseModel):
    message: str
    lecture_id: Optional[str] = None
    page_number: Optional[int] = None


def _serialize_msg(m: ChatMessage):
    citations = json.loads(m.citations_json or "[]")
    return {
        "id": m.id,
        "role": m.role,
        "content": m.content,
        "citations": citations,
        "citation": citations[0] if citations else None,
        "status": m.status,
        "confidence": m.confidence,
        "timestamp": m.created_at.strftime("%I:%M %p") if m.created_at else "",
    }


@router.get("/{notebook_id}/chat")
def get_chat_history(notebook_id: str, db: Session = Depends(get_db)):
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.notebook_id == notebook_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [_serialize_msg(m) for m in msgs]


@router.post("/{notebook_id}/chat")
def send_chat_message(notebook_id: str, payload: ChatRequest, db: Session = Depends(get_db)):
    nb = db.query(Notebook).filter(Notebook.id == notebook_id).first()
    if not nb:
        raise HTTPException(status_code=404, detail="Notebook not found")

    prior_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.notebook_id == notebook_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    clean_history = [
        {"role": m.role, "content": m.content}
        for m in prior_msgs
        if m.role == "user" or m.status == "ANSWERED"
    ][-6:]

    user_msg = ChatMessage(notebook_id=notebook_id, role="user", content=payload.message.strip())
    nb.updated_at = utcnow()
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    rag_res = answer_question(
        notebook_id=notebook_id,
        question=payload.message.strip(),
        history=clean_history,
        lecture_id=payload.lecture_id,
        page_number=payload.page_number,
    )

    ai_msg = ChatMessage(
        notebook_id=notebook_id,
        role="assistant",
        content=rag_res["content"],
        citations_json=json.dumps(rag_res["citations"]),
        status=rag_res["status"],
        confidence=rag_res["confidence"],
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return {"userMessage": _serialize_msg(user_msg), "assistantMessage": _serialize_msg(ai_msg)}


@router.delete("/{notebook_id}/chat")
def reset_chat(notebook_id: str, db: Session = Depends(get_db)):
    db.query(ChatMessage).filter(ChatMessage.notebook_id == notebook_id).delete()
    db.commit()
    return {"reset": True}
