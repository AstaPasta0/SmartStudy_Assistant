import re
from typing import List, Dict, Optional
import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from core.config import RERANK_THRESHOLD, TOP_K_RETRIEVAL, TOP_K_CONTEXT
from core.model_manager import models
from services.stage0_pdf import subject_dir, load_subject_chunks

_INDEX_CACHE: Dict[str, Dict] = {}
_SLIDE_REF_RE = re.compile(r"\b(?:slide|page)\s*#?\s*(\d+)\b", re.IGNORECASE)
_SUMMARY_INTENT_RE = re.compile(
    r"\b(?:summarize|summary|overview|key concepts|main points|explain.*(?:lecture|slides|diagrams|formulas))\b",
    re.IGNORECASE,
)


def _tokenize(text: str) -> List[str]:
    return re.findall(r"\w+", text.lower())


def _get_subject_searcher(notebook_id: str) -> Optional[Dict]:
    sdir = subject_dir(notebook_id)
    chunks_path = sdir / "chunks.json"
    idx_path = sdir / "faiss.index"
    if not chunks_path.exists() or not idx_path.exists():
        _INDEX_CACHE.pop(notebook_id, None)
        return None

    mtime = chunks_path.stat().st_mtime
    cached = _INDEX_CACHE.get(notebook_id)
    if cached and cached["mtime"] == mtime:
        return cached

    chunks = load_subject_chunks(notebook_id)
    if not chunks:
        _INDEX_CACHE.pop(notebook_id, None)
        return None
    faiss_index = faiss.read_index(str(idx_path))
    bm25 = BM25Okapi([_tokenize(c["text"]) for c in chunks])
    entry = {"mtime": mtime, "chunks": chunks, "faiss": faiss_index, "bm25": bm25}
    _INDEX_CACHE[notebook_id] = entry
    return entry


def retrieve_and_rerank(
    notebook_id: str,
    query: str,
    lecture_id: Optional[str] = None,
    top_k: int = TOP_K_RETRIEVAL,
) -> List[Dict]:
    """Hybrid FAISS (70%) + BM25 (30%) -> Cross-Encoder Reranker."""
    store = _get_subject_searcher(notebook_id)
    if not store:
        return []

    chunks = store["chunks"]
    q_vec = models.embed_texts([query], is_query=True)
    search_k = len(chunks) if lecture_id else min(len(chunks), max(top_k * 2, 20))
    vec_scores, vec_ids = store["faiss"].search(q_vec, search_k)
    bm25_scores = store["bm25"].get_scores(_tokenize(query))
    bm25_max = float(np.max(bm25_scores)) if len(bm25_scores) and np.max(bm25_scores) > 0 else 1.0
    vec_map = {int(i): float(s) for i, s in zip(vec_ids[0], vec_scores[0]) if i >= 0}

    candidates = []
    for i, ch in enumerate(chunks):
        if lecture_id and ch.get("lecture_id") != lecture_id:
            continue
        v_sc = max(0.0, vec_map.get(i, 0.0))
        b_sc = float(bm25_scores[i]) / bm25_max
        hybrid = 0.70 * v_sc + 0.30 * b_sc
        candidates.append({**ch, "vec_score": v_sc, "bm25_score": b_sc, "hybrid_score": hybrid})

    if not candidates:
        return []

    candidates.sort(key=lambda x: x["hybrid_score"], reverse=True)
    shortlist = candidates[:top_k]

    rr_probs = models.rerank(query, [c["text"] for c in shortlist])
    for c, prob in zip(shortlist, rr_probs):
        c["rerank_prob"] = float(prob)

    shortlist.sort(key=lambda x: x["rerank_prob"], reverse=True)
    return shortlist


RAG_SYSTEM_PROMPT = (
    "You are SmartStudy, a strict academic study copilot grounded ONLY in the student's uploaded lecture slides. "
    "Answer the student's question clearly, thoroughly, and accurately using ONLY the provided slide excerpts below. "
    "Include any relevant formulas or diagram details from the excerpts. "
    "Always cite the exact slide reference(s) like (Lecture 01, Slide 4). "
    "If the excerpts do not contain enough information to answer, clearly state that it is not covered in the uploaded slides."
)


def answer_question(
    notebook_id: str,
    question: str,
    history: Optional[List[Dict[str, str]]] = None,
    lecture_id: Optional[str] = None,
    page_number: Optional[int] = None,
) -> Dict:
    store = _get_subject_searcher(notebook_id)
    if not store:
        return {
            "status": "NO_SOURCES",
            "content": "No lecture PDFs have been indexed in this subject notebook yet. Upload and analyze a lecture PDF on the left to start asking grounded questions.",
            "citations": [],
            "confidence": 0.0,
        }

    chunks = store["chunks"]
    scoped_chunks = [c for c in chunks if not lecture_id or c.get("lecture_id") == lecture_id]

    # 1. Direct Slide/Page Targeting (e.g. clicking "Explain Slide 4" in PDF Viewer or typing "explain slide 4")
    target_page = page_number
    if target_page is None:
        m = _SLIDE_REF_RE.search(question)
        if m:
            target_page = int(m.group(1))

    verified: List[Dict] = []
    if target_page is not None:
        page_hits = [dict(c, rerank_prob=1.0) for c in scoped_chunks if int(c.get("page", -1)) == target_page]
        if page_hits:
            verified = page_hits[:TOP_K_CONTEXT]

    # 2. Normal Hybrid RAG + Cross-Encoder Anti-Hallucination Gate
    if not verified:
        retrieval_query = question
        if history and len(question.split()) <= 6:
            last_user = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
            if last_user:
                retrieval_query = f"{last_user} {question}"

        reranked = retrieve_and_rerank(notebook_id, retrieval_query, lecture_id=lecture_id)
        if reranked and reranked[0]["rerank_prob"] >= RERANK_THRESHOLD:
            verified = [c for c in reranked[:TOP_K_CONTEXT] if c["rerank_prob"] >= RERANK_THRESHOLD * 0.6]
            if not verified:
                verified = reranked[:1]
        elif scoped_chunks and _SUMMARY_INTENT_RE.search(question):
            # Broad summary request ("Summarize the key concepts from this lecture") -> sample evenly across slides
            step = max(1, len(scoped_chunks) // TOP_K_CONTEXT)
            verified = [dict(c, rerank_prob=0.95) for c in scoped_chunks[::step][:TOP_K_CONTEXT]]
        else:
            top_prob = reranked[0]["rerank_prob"] if reranked else 0.0
            return {
                "status": "REJECTED_BY_RERANKER",
                "content": "I couldn't find a grounded answer to that in your uploaded course slides (blocked by the relevance gate so I don't guess). Try rephrasing or analyzing the relevant lecture deck.",
                "citations": [],
                "confidence": round(top_prob, 3),
            }

    context_blocks = []
    citations = []
    seen_cites = set()
    for i, c in enumerate(verified, 1):
        context_blocks.append(f"[Excerpt {i} — {c['source']}]\n{c['text']}")
        cite_key = (c.get("lecture_id"), c["page"])
        if cite_key not in seen_cites:
            seen_cites.add(cite_key)
            citations.append({
                "lectureId": c.get("lecture_id"),
                "lectureName": c["lecture_name"],
                "slideNumber": c["page"],
                "tag": c["tag"],
                "relevance": round(c["rerank_prob"], 3),
            })

    user_prompt = (
        "Uploaded Lecture Excerpts:\n\n"
        + "\n\n---\n\n".join(context_blocks)
        + f"\n\nStudent Question: {question}"
    )

    answer_text = models.generate_text(
        prompt=user_prompt,
        system_prompt=RAG_SYSTEM_PROMPT,
        history=history,
        max_new_tokens=512,
    )

    return {
        "status": "ANSWERED",
        "content": answer_text,
        "citations": citations,
        "confidence": round(verified[0]["rerank_prob"], 3),
    }
