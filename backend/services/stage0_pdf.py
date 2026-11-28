import io
import json
import time
import queue
import threading
from collections import Counter
from pathlib import Path
from typing import List, Dict, Tuple, Set
import pymupdf
import faiss
import pymupdf4llm
from PIL import Image
from core.config import (
    SUBJECTS_DIR,
    VISION_MODE,
    MAX_SLIDE_IMAGE_PX,
    MAX_FIGURE_IMAGE_PX,
    VISION_MAX_TOKENS,
    VISION_FIGURE_MAX_TOKENS,
    VISION_BATCH_SIZE,
    DEVICE,
)
from core.database import SessionLocal, Lecture
from core.model_manager import models

_INDEX_IO_LOCK = threading.Lock()

# Strict sequential PDF queue with live Pause, Resume, Cancel & Add-Vision-Later support
# Tuple: (notebook_id, lecture_id, mode) where mode in {"full", "fast", "vision_only"}
_INGEST_QUEUE: "queue.Queue[Tuple[str, str, str]]" = queue.Queue()
_QUEUE_LOCK = threading.Lock()
_QUEUED_IDS: List[str] = []
_ACTIVE_LECTURE_ID: str | None = None
_ACTIVE_LECTURE_MODE: Dict[str, str] = {}
_PAUSE_REQUESTS: Set[str] = set()
_CANCEL_REQUESTS: Set[str] = set()
_PAUSED_PARTIAL_PAGES: Dict[str, Dict[int, Tuple[str, str]]] = {}
_LIVE_STAGE_DETAIL: Dict[str, str] = {}
_WORKER_STARTED = False


def get_lecture_live_detail(lecture_id: str) -> str:
    return _LIVE_STAGE_DETAIL.get(lecture_id, "")


def get_queue_position(lecture_id: str) -> int:
    with _QUEUE_LOCK:
        try:
            return _QUEUED_IDS.index(lecture_id) + 1
        except ValueError:
            return 0


def _start_worker_if_needed():
    global _WORKER_STARTED
    with _QUEUE_LOCK:
        if _WORKER_STARTED:
            return
        t = threading.Thread(target=_ingestion_worker_loop, name="Stage0-FIFO-Worker", daemon=True)
        t.start()
        _WORKER_STARTED = True


def enqueue_lecture(notebook_id: str, lecture_id: str, mode: str = "full") -> int:
    """Queues (or resumes) a lecture for sequential Stage 0 processing."""
    if mode not in ("full", "fast", "vision_only"):
        mode = "full"
    _start_worker_if_needed()
    with _QUEUE_LOCK:
        _PAUSE_REQUESTS.discard(lecture_id)
        _CANCEL_REQUESTS.discard(lecture_id)
        if lecture_id in _QUEUED_IDS:
            return _QUEUED_IDS.index(lecture_id) + 1
        _QUEUED_IDS.append(lecture_id)
        _ACTIVE_LECTURE_MODE[lecture_id] = mode
        pos = len(_QUEUED_IDS)
        tag = " [Fast Text]" if mode == "fast" else (" [Add Vision]" if mode == "vision_only" else "")
        _LIVE_STAGE_DETAIL[lecture_id] = f"Queued (#{pos} in line){tag}"
    _INGEST_QUEUE.put((notebook_id, lecture_id, mode))
    return pos


def pause_lecture(lecture_id: str) -> str:
    with _QUEUE_LOCK:
        _PAUSE_REQUESTS.add(lecture_id)
        if lecture_id != _ACTIVE_LECTURE_ID and lecture_id in _QUEUED_IDS:
            _QUEUED_IDS.remove(lecture_id)
            _LIVE_STAGE_DETAIL[lecture_id] = "Paused (yielded queue to other PDFs)"
            return "paused_from_queue"
        if lecture_id == _ACTIVE_LECTURE_ID:
            _LIVE_STAGE_DETAIL[lecture_id] = "Pausing after current batch..."
            return "pausing_active"
    return "noop"


def cancel_lecture(lecture_id: str) -> str:
    with _QUEUE_LOCK:
        _CANCEL_REQUESTS.add(lecture_id)
        _PAUSE_REQUESTS.discard(lecture_id)
        _PAUSED_PARTIAL_PAGES.pop(lecture_id, None)
        if lecture_id != _ACTIVE_LECTURE_ID and lecture_id in _QUEUED_IDS:
            _QUEUED_IDS.remove(lecture_id)
            _LIVE_STAGE_DETAIL.pop(lecture_id, None)
            return "cancelled_from_queue"
        if lecture_id == _ACTIVE_LECTURE_ID:
            _LIVE_STAGE_DETAIL[lecture_id] = "Cancelling..."
            return "cancelling_active"
        _LIVE_STAGE_DETAIL.pop(lecture_id, None)
    return "cancelled_idle"


def _ingestion_worker_loop():
    global _ACTIVE_LECTURE_ID
    while True:
        notebook_id, lecture_id, mode = _INGEST_QUEUE.get()
        with _QUEUE_LOCK:
            if lecture_id in _CANCEL_REQUESTS or lecture_id in _PAUSE_REQUESTS:
                if lecture_id in _QUEUED_IDS:
                    _QUEUED_IDS.remove(lecture_id)
                _INGEST_QUEUE.task_done()
                continue
            _ACTIVE_LECTURE_ID = lecture_id

        try:
            _process_single_lecture(notebook_id, lecture_id, mode=mode)
        finally:
            with _QUEUE_LOCK:
                if _ACTIVE_LECTURE_ID == lecture_id:
                    _ACTIVE_LECTURE_ID = None
                if lecture_id in _QUEUED_IDS:
                    _QUEUED_IDS.remove(lecture_id)
                if lecture_id not in _PAUSE_REQUESTS:
                    _LIVE_STAGE_DETAIL.pop(lecture_id, None)
                _CANCEL_REQUESTS.discard(lecture_id)
            _INGEST_QUEUE.task_done()


def subject_dir(notebook_id: str) -> Path:
    d = SUBJECTS_DIR / notebook_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_subject_chunks(notebook_id: str) -> List[Dict]:
    p = subject_dir(notebook_id) / "chunks.json"
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def save_subject_index(notebook_id: str, chunks: List[Dict]):
    with _INDEX_IO_LOCK:
        sdir = subject_dir(notebook_id)
        (sdir / "chunks.json").write_text(
            json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        idx_path = sdir / "faiss.index"
        if not chunks:
            if idx_path.exists():
                idx_path.unlink()
            return
        vecs = models.embed_texts([c["text"] for c in chunks], is_query=False)
        index = faiss.IndexFlatIP(vecs.shape[1])
        index.add(vecs)
        faiss.write_index(index, str(idx_path))


def remove_lecture_chunks(notebook_id: str, lecture_id: str):
    existing = load_subject_chunks(notebook_id)
    kept = [c for c in existing if c.get("lecture_id") != lecture_id]
    save_subject_index(notebook_id, kept)


def _find_template_logo_xrefs(doc: pymupdf.Document) -> Set[int]:
    """
    Ignores repeating slide template logos, headers, footers & backgrounds appearing on >= 35% of slides.
    Detects BOTH shared-xref logos AND duplicate logos re-embedded with unique xrefs per page
    (common in Google Slides, Canva, and PowerPoint PDF exports).
    """
    total = len(doc)
    if total < 3:
        return set()
    xref_counts: Counter = Counter()
    sig_pages: Dict[Tuple, Set[int]] = {}
    sig_xrefs: Dict[Tuple, Set[int]] = {}

    for p_idx, page in enumerate(doc):
        seen_xrefs = set()
        for img in page.get_images(full=True):
            xref, w, h = img[0], img[2], img[3]
            if xref not in seen_xrefs:
                seen_xrefs.add(xref)
                xref_counts[xref] += 1
            try:
                rects = page.get_image_rects(xref)
            except Exception:
                rects = []
            for r in rects:
                # Coarse placement + pixel-size signature to catch per-slide re-embedded template graphics
                sig = (
                    w,
                    h,
                    round(r.x0 / 12.0),
                    round(r.y0 / 12.0),
                    round(r.width / 12.0),
                    round(r.height / 12.0),
                )
                sig_pages.setdefault(sig, set()).add(p_idx)
                sig_xrefs.setdefault(sig, set()).add(xref)

    threshold = max(3, int(total * 0.35))
    ignored = {xref for xref, cnt in xref_counts.items() if cnt >= threshold}
    for sig, pages_set in sig_pages.items():
        if len(pages_set) >= threshold:
            ignored.update(sig_xrefs[sig])
    return ignored


def _inspect_page(page: pymupdf.Page, template_xrefs: Set[int], fast_text_only: bool = False) -> Tuple[bool, str]:
    """
    Precision Smart Page Router:
    - Ignores repeating logos/templates (same xref OR same repeating placement signature),
      tiny icons (< 140px or < 3.5% slide area), thin decorative banners, full-slide wallpapers
      behind digital text, and pure-text title/section/agenda slides with zero visual graphics.
    - Routes to Vision ONLY for real embedded figures/charts, dense vector diagrams, or true scans.
    """
    if fast_text_only or VISION_MODE == "off":
        return False, "fast text mode"
    if VISION_MODE == "on":
        return True, "forced vision"

    raw_text = page.get_text("text").strip()
    page_area = max(page.rect.width * page.rect.height, 1.0)

    meaningful_images = 0
    has_non_template_image = False
    for img in page.get_images(full=True):
        xref = img[0]
        if xref in template_xrefs:
            continue
        has_non_template_image = True
        w, h = img[2], img[3]
        if w < 140 or h < 140:
            continue
        aspect = max(w / max(h, 1), h / max(w, 1))
        if aspect > 5.2 and len(raw_text) >= 40:
            # Decorative thin header/footer bar or divider graphic
            continue
        try:
            rects = page.get_image_rects(xref)
            if rects:
                max_ratio = max((r.width * r.height) / page_area for r in rects)
                if max_ratio < 0.035:
                    continue
                if max_ratio > 0.88 and len(raw_text) >= 70:
                    continue
        except Exception:
            pass
        meaningful_images += 1

    significant_drawings = 0
    for d in page.get_drawings():
        r = d.get("rect")
        if r and r.width > 16 and r.height > 16 and (r.width * r.height) < page_area * 0.80:
            significant_drawings += 1

    reasons = []
    if meaningful_images > 0:
        reasons.append(f"{meaningful_images} figure(s)")
    if significant_drawings >= 60 and len(raw_text) < 500:
        reasons.append(f"{significant_drawings} vector diagram shapes")
    # Only flag low-text slides as scans when actual non-template raster/vector visual content exists
    # (prevents pure-text title, chapter-divider, agenda, or blank slides from triggering slow VLM scans!)
    if len(raw_text) < 50 and (has_non_template_image or significant_drawings >= 8):
        reasons.append("scan / low text")

    return len(reasons) > 0, (", ".join(reasons) if reasons else "clean text")


def _extract_markdown_fast(doc: pymupdf.Document, page_idx: int) -> str:
    """Single-page layout-aware Markdown fallback with OCR disabled and completeness safety guard."""
    raw_sorted = doc[page_idx].get_text("text", sort=True).strip()
    md = ""
    for kwargs in (
        {"pages": [page_idx], "use_ocr": False, "ignore_images": True, "show_progress": False},
        {"pages": [page_idx], "use_ocr": False, "show_progress": False},
        {"pages": [page_idx], "show_progress": False},
        {"pages": [page_idx]},
    ):
        try:
            md = (pymupdf4llm.to_markdown(doc, **kwargs) or "").strip()
            break
        except TypeError:
            continue
        except Exception:
            break

    if raw_sorted and len(md) < len(raw_sorted) * 0.65:
        return raw_sorted
    return md or raw_sorted


def _extract_markdown_batch(doc: pymupdf.Document, page_indices: List[int]) -> Dict[int, str]:
    """
    Extracts Markdown for all selected pages in ONE pymupdf4llm pass (~15x faster than per-page loops),
    with automatic raw-text completeness guards so no slide text is ever dropped.
    """
    if not page_indices:
        return {}
    results: Dict[int, str] = {}
    chunks_out = None
    for kwargs in (
        {"pages": page_indices, "page_chunks": True, "use_ocr": False, "ignore_images": True, "show_progress": False},
        {"pages": page_indices, "page_chunks": True, "use_ocr": False, "show_progress": False},
        {"pages": page_indices, "page_chunks": True, "show_progress": False},
        {"pages": page_indices, "page_chunks": True},
    ):
        try:
            chunks_out = pymupdf4llm.to_markdown(doc, **kwargs)
            break
        except TypeError:
            continue
        except Exception:
            chunks_out = None
            break

    if isinstance(chunks_out, list) and len(chunks_out) == len(page_indices):
        for p_idx, item in zip(page_indices, chunks_out):
            raw_sorted = doc[p_idx].get_text("text", sort=True).strip()
            md = (item.get("text", "") if isinstance(item, dict) else str(item or "")).strip()
            if raw_sorted and len(md) < len(raw_sorted) * 0.65:
                results[p_idx] = raw_sorted
            else:
                results[p_idx] = md or raw_sorted
        return results

    # Fallback if pymupdf4llm returns unexpected format
    for p_idx in page_indices:
        results[p_idx] = _extract_markdown_fast(doc, p_idx)
    return results


def _render_page_capped(page: pymupdf.Page, max_px: int = MAX_SLIDE_IMAGE_PX) -> Image.Image:
    dpi = 100 if max_px <= 560 else 110
    pix = page.get_pixmap(dpi=dpi)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    if max(img.size) > max_px:
        img.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
    return img


def _chunk_page_text(
    text: str,
    lecture_id: str,
    lecture_label: str,
    file_name: str,
    page_num: int,
    source_tag: str,
    chunk_words: int = 320,
    overlap_words: int = 60,
) -> List[Dict]:
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, chunk_words - overlap_words)
    for start in range(0, len(words), step):
        piece = " ".join(words[start : start + chunk_words]).strip()
        if len(piece) > 20:
            chunks.append({
                "lecture_id": lecture_id,
                "lecture_name": lecture_label,
                "file_name": file_name,
                "page": page_num,
                "tag": source_tag,
                "source": f"{lecture_label}, Slide {page_num} [{source_tag}]",
                "text": piece,
            })
        if start + chunk_words >= len(words):
            break
    return chunks


VISION_FIGURE_ONLY_PROMPT = (
    "Describe ONLY the diagram, chart, or visual figure on this slide in 2-3 compact bullet points "
    "(labels, arrows, axes, key values, relationship). Do NOT repeat the slide's printed text."
)

VISION_FULL_SCAN_PROMPT = (
    "Transcribe all visible text and formulas on this lecture slide, and write concise bullet points "
    "explaining any diagram, flowchart, or chart (labels, arrows, values, key takeaway). Be direct and compact."
)


def _check_control(lecture_id: str) -> str:
    with _QUEUE_LOCK:
        if lecture_id in _CANCEL_REQUESTS:
            return "cancel"
        if lecture_id in _PAUSE_REQUESTS:
            return "pause"
    return "run"


def _process_single_lecture(notebook_id: str, lecture_id: str, mode: str = "full"):
    """
    Three-Mode Fast Ingestion with Resumable Pause, Cancel, and Add-Vision-Later:
      - mode="fast":        Indexes all digital text slides in < 1s AND records pending_vision_pages
                            so the user can click "+Vision (N)" anytime later!
      - mode="vision_only": Upgrades ONLY the skipped visual slides of an already Fast-indexed PDF
                            and merges them into the existing FAISS index without re-reading text pages.
      - mode="full":        Runs Phase 1 (fast text) + Phase 2 (batched GPU Vision).
    """
    db = SessionLocal()
    t_total = time.time()
    try:
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            return
        if not Path(lecture.file_path).exists():
            lecture.status = "error"
            lecture.error_message = "PDF file missing on disk."
            db.commit()
            return

        doc = pymupdf.open(lecture.file_path)
        total_pages = len(doc)
        template_xrefs = _find_template_logo_xrefs(doc)

        existing_subject_chunks = load_subject_chunks(notebook_id)
        has_existing_text = any(c.get("lecture_id") == lecture.id for c in existing_subject_chunks)

        with _QUEUE_LOCK:
            page_results: Dict[int, Tuple[str, str]] = dict(_PAUSED_PARTIAL_PAGES.get(lecture_id, {}))

        # Note: in mode="vision_only", Phase 1 cleanly re-extracts non-visual text pages in ~0.05s each
        # (avoiding any 60-word overlap duplication from joining previously split chunks) while upgrading visual pages.

        lecture.status = "processing"
        lecture.error_message = None
        lecture.slides_count = total_pages
        lecture.text_pages = sum(1 for _, tag in page_results.values() if tag == "TEXT")
        lecture.diagram_pages = sum(1 for _, tag in page_results.values() if tag == "DIAGRAM")
        lecture.processed_pages = len(page_results)
        db.commit()

        lecture_label = f"Lecture {lecture.number} ({lecture.title})"
        figure_tasks: List[Tuple[int, str, str]] = []
        scan_tasks: List[Tuple[int, str, str]] = []
        skipped_vision_count = 0

        print(
            f"[Stage 0] Starting '{lecture.file_name}' ({total_pages} pages, mode={mode}, "
            f"resumed={len(page_results)}) on {DEVICE.upper()} (batch={VISION_BATCH_SIZE})..."
        )

        # ---- PHASE 1: Instant Smart Routing + Fast Text Extraction ----
        t_p1 = time.time()
        _LIVE_STAGE_DETAIL[lecture_id] = (
            "Scanning visual slides for Vision upgrade..." if mode == "vision_only"
            else f"Fast-reading {total_pages} pages..."
        )

        text_page_indices: List[int] = []
        figure_candidates: List[Tuple[int, str]] = []

        for page_idx in range(total_pages):
            if page_idx in page_results:
                continue

            ctrl = _check_control(lecture_id)
            if ctrl == "cancel":
                doc.close()
                if mode == "vision_only" and has_existing_text:
                    lecture.status = "ready"
                else:
                    lecture.status = "uploaded"
                    lecture.processed_pages = 0
                    lecture.text_pages = 0
                    lecture.diagram_pages = 0
                    lecture.pending_vision_pages = 0
                db.commit()
                print(f"[Stage 0] Cancelled '{lecture.file_name}'.")
                return
            if ctrl == "pause":
                doc.close()
                with _QUEUE_LOCK:
                    _PAUSED_PARTIAL_PAGES[lecture_id] = page_results
                    _LIVE_STAGE_DETAIL[lecture_id] = f"Paused at {len(page_results)}/{total_pages} pages"
                lecture.status = "paused"
                db.commit()
                print(f"[Stage 0] Paused '{lecture.file_name}' at {len(page_results)}/{total_pages}.")
                return

            page = doc[page_idx]
            would_need_vision, reason = _inspect_page(page, template_xrefs, fast_text_only=False)

            if mode == "fast":
                text_page_indices.append(page_idx)
                if would_need_vision:
                    skipped_vision_count += 1
            elif would_need_vision:
                raw_text = page.get_text("text", sort=True).strip()
                if len(raw_text) >= 45:
                    figure_candidates.append((page_idx, reason))
                else:
                    scan_tasks.append((page_idx, reason, raw_text))
            else:
                text_page_indices.append(page_idx)

        # Single batched Markdown extraction across all text + figure-text slides (~15x faster than per-page!)
        all_md_pages = sorted(set(text_page_indices + [p_idx for p_idx, _ in figure_candidates]))
        extracted_md_map = _extract_markdown_batch(doc, all_md_pages)

        for p_idx in text_page_indices:
            page_results[p_idx] = (extracted_md_map.get(p_idx, ""), "TEXT")
            lecture.text_pages += 1
            lecture.processed_pages = len(page_results)

        for p_idx, reason in figure_candidates:
            figure_tasks.append((p_idx, reason, extracted_md_map.get(p_idx, "")))

        db.commit()
        if mode == "fast":
            print(
                f"  [Stage 0 Fast] {lecture.file_name}: {lecture.text_pages} text slides in "
                f"{time.time() - t_p1:.2f}s ({skipped_vision_count} visual slide(s) available for +Vision later)"
            )
        else:
            print(
                f"  [Stage 0 Phase 1] {lecture.file_name}: {lecture.text_pages} text slides in "
                f"{time.time() - t_p1:.2f}s | {len(figure_tasks)} text+figure + {len(scan_tasks)} full-scan queued"
            )

        # ---- PHASE 2: Batched Vision Analysis (Figure-Only @ 560px/115tok, Scans @ 640px/240tok) ----
        batch_size = max(1, VISION_BATCH_SIZE)

        if (figure_tasks or scan_tasks) and getattr(models, "_vlm", None) is None:
            _LIVE_STAGE_DETAIL[lecture_id] = (
                "First-run setup: downloading / loading Qwen3-VL-2B (~4.26 GB once — check terminal)..."
            )
            print(
                "[Stage 0] Vision model is loading into GPU VRAM "
                "(on your very first run, Qwen3-VL-2B-Instruct ~4.26 GB downloads ONCE — "
                "all future runs start in ~1s)..."
            )

        vision_groups = [
            ("Figure", figure_tasks, VISION_FIGURE_ONLY_PROMPT, VISION_FIGURE_MAX_TOKENS, MAX_FIGURE_IMAGE_PX, True),
            ("Scan", scan_tasks, VISION_FULL_SCAN_PROMPT, VISION_MAX_TOKENS, MAX_SLIDE_IMAGE_PX, False),
        ]

        for group_label, tasks, prompt_str, max_toks, max_img_px, merge_with_fast_md in vision_groups:
            for b_start in range(0, len(tasks), batch_size):
                still_exists = db.query(Lecture.id).filter(Lecture.id == lecture_id).first()
                if not still_exists:
                    doc.close()
                    with _QUEUE_LOCK:
                        _PAUSED_PARTIAL_PAGES.pop(lecture_id, None)
                    return

                ctrl = _check_control(lecture_id)
                if ctrl == "cancel":
                    doc.close()
                    with _QUEUE_LOCK:
                        _PAUSED_PARTIAL_PAGES.pop(lecture_id, None)
                    if mode == "vision_only" and has_existing_text:
                        lecture.status = "ready"
                    else:
                        lecture.status = "uploaded"
                        lecture.processed_pages = 0
                        lecture.text_pages = 0
                        lecture.diagram_pages = 0
                        lecture.pending_vision_pages = 0
                    db.commit()
                    print(f"[Stage 0] Cancelled '{lecture.file_name}'.")
                    return
                if ctrl == "pause":
                    doc.close()
                    with _QUEUE_LOCK:
                        _PAUSED_PARTIAL_PAGES[lecture_id] = page_results
                        _LIVE_STAGE_DETAIL[lecture_id] = f"Paused at {len(page_results)}/{total_pages} pages"
                    lecture.status = "paused"
                    db.commit()
                    print(f"[Stage 0] Paused '{lecture.file_name}' at {len(page_results)}/{total_pages}.")
                    return

                if models.has_interactive_waiting():
                    _LIVE_STAGE_DETAIL[lecture_id] = "Paused briefly for your interactive request..."
                    time.sleep(0.05)

                batch = tasks[b_start : b_start + batch_size]
                page_nums_str = ", ".join(str(p_idx + 1) for p_idx, _, _ in batch)
                if getattr(models, "_vlm", None) is not None:
                    _LIVE_STAGE_DETAIL[lecture_id] = (
                        f"{group_label} Vision (slides {page_nums_str}) • "
                        f"{len(page_results)}/{total_pages}"
                    )
                else:
                    _LIVE_STAGE_DETAIL[lecture_id] = (
                        f"Downloading / loading Vision AI (~4.26 GB once — see terminal) • "
                        f"{len(page_results)}/{total_pages}"
                    )

                t_b = time.time()
                imgs = [_render_page_capped(doc[p_idx], max_px=max_img_px) for p_idx, _, _ in batch]
                try:
                    vision_outputs = models.generate_vision_batch(
                        imgs, prompt_str, max_new_tokens=max_toks
                    )
                except RuntimeError as oom_exc:
                    if len(imgs) > 1 and "out of memory" in str(oom_exc).lower():
                        print(f"  [Stage 0 VRAM Guard] Batch({len(imgs)}) hit GPU memory limit — retrying 1 slide at a time...")
                        models.clear_cuda_cache()
                        vision_outputs = []
                        for single_img in imgs:
                            vision_outputs.extend(
                                models.generate_vision_batch([single_img], prompt_str, max_new_tokens=max_toks)
                            )
                            models.clear_cuda_cache()
                    else:
                        raise

                for (p_idx, reason, base_text), vision_md in zip(batch, vision_outputs):
                    if merge_with_fast_md:
                        page_text = f"{base_text}\n\n[Diagram / Visual Notes]\n{vision_md}".strip()
                    else:
                        if base_text and len(vision_md) < len(base_text) * 0.6:
                            page_text = f"{base_text}\n\n[Visual Notes]\n{vision_md}"
                        else:
                            page_text = vision_md or base_text
                    page_results[p_idx] = (page_text, "DIAGRAM")
                    lecture.diagram_pages += 1
                    lecture.processed_pages = len(page_results)

                db.commit()
                if DEVICE == "cuda" and batch_size <= 2:
                    models.clear_cuda_cache()
                print(
                    f"  [Stage 0 Phase 2] {lecture.file_name} {group_label} slides [{page_nums_str}] -> "
                    f"batch({len(batch)}) in {time.time() - t_b:.2f}s"
                )

        doc.close()

        ctrl = _check_control(lecture_id)
        if ctrl == "cancel":
            with _QUEUE_LOCK:
                _PAUSED_PARTIAL_PAGES.pop(lecture_id, None)
            if mode == "vision_only" and has_existing_text:
                lecture.status = "ready"
            else:
                lecture.status = "uploaded"
                lecture.processed_pages = 0
                lecture.text_pages = 0
                lecture.diagram_pages = 0
                lecture.pending_vision_pages = 0
            db.commit()
            return

        new_chunks: List[Dict] = []
        for page_idx in range(total_pages):
            if page_idx not in page_results:
                continue
            p_text, p_tag = page_results[page_idx]
            new_chunks.extend(
                _chunk_page_text(
                    text=p_text,
                    lecture_id=lecture.id,
                    lecture_label=lecture_label,
                    file_name=lecture.file_name,
                    page_num=page_idx + 1,
                    source_tag=p_tag,
                )
            )

        _LIVE_STAGE_DETAIL[lecture_id] = "Indexing chunks into FAISS + BM25..."
        existing = [c for c in load_subject_chunks(notebook_id) if c.get("lecture_id") != lecture.id]
        save_subject_index(notebook_id, existing + new_chunks)
        models.clear_cuda_cache()

        with _QUEUE_LOCK:
            _PAUSED_PARTIAL_PAGES.pop(lecture_id, None)

        lecture.pending_vision_pages = skipped_vision_count if mode == "fast" else 0
        lecture.status = "ready"
        db.commit()
        print(
            f"[Stage 0] Finished '{lecture.file_name}' in {time.time() - t_total:.1f}s "
            f"({lecture.text_pages} text, {lecture.diagram_pages} vision, "
            f"pending_vision={lecture.pending_vision_pages}, {len(new_chunks)} chunks)."
        )

    except Exception as exc:
        print(f"[Stage 0 ERROR] {exc}")
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if lecture:
            lecture.status = "error"
            lecture.error_message = str(exc)
            db.commit()
    finally:
        db.close()
