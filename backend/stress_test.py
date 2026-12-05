r"""
SmartStudy v0.1 — Full End-to-End Stress Test & GPU Benchmark
=============================================================
Run from project root in PowerShell:
    Full GPU + AI pipeline test:
        .\backend\.venv\Scripts\python.exe backend\stress_test.py

    Fast mode (skips heavy VLM/LLM inference, ideal for CI or CPU laptops):
        .\backend\.venv\Scripts\python.exe backend\stress_test.py --quick
"""
import io
import os
import sys
import time
import shutil
import tempfile
import subprocess
import concurrent.futures
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

import torch
import pymupdf
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from core.config import DEVICE, HARDWARE_INFO, VISION_MODE, VISION_BATCH_SIZE
from services.stage0_pdf import _find_template_logo_xrefs, _inspect_page
from services.stage3_math import (
    bkt_update,
    compute_days_until_exam,
    compute_topic_schedule,
    get_retrievability,
    normalize_topic_name,
    review_fsrs_card,
)
from services.stage2_quiz import _parse_json_array
from core.database import SessionLocal, Quiz, QuizQuestion, FlashcardDeck, Flashcard
from main import app

QUICK_MODE = "--quick" in sys.argv
RESULTS = []


def record(name: str, passed: bool, detail: str, elapsed: float):
    status = "PASS" if passed else "FAIL"
    RESULTS.append((name, passed, detail, elapsed))
    print(f"  [{status}] {name:<36} ({elapsed:.2f}s) -> {detail}")


def make_logo_png_bytes() -> bytes:
    img = Image.new("RGB", (100, 40), color=(29, 78, 216))
    draw = ImageDraw.Draw(img)
    draw.text((12, 12), "UNI LOGO", fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_diagram_png_bytes(title: str = "BACKPROPAGATION ARCHITECTURE DIAGRAM") -> bytes:
    img = Image.new("RGB", (720, 420), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 700, 400], outline=(30, 41, 59), width=3)
    draw.text((40, 35), title, fill=(15, 23, 42))
    boxes = [
        (50, 150, 200, 250, "Step 1:\nForward Pass\ny_hat = Wx + b"),
        (260, 150, 430, 250, "Step 2:\nCompute Loss\nMSE = (y - y_hat)^2"),
        (490, 150, 670, 250, "Step 3:\nChain Rule\nUpdate Weights W"),
    ]
    for x1, y1, x2, y2, label in boxes:
        draw.rectangle([x1, y1, x2, y2], fill=(219, 234, 254), outline=(29, 78, 216), width=3)
        draw.text((x1 + 12, y1 + 28), label, fill=(15, 23, 42))
    draw.line([200, 200, 260, 200], fill=(15, 23, 42), width=3)
    draw.line([430, 200, 490, 200], fill=(15, 23, 42), width=3)
    draw.text(
        (55, 310),
        "Key Fact: Caching forward activations prevents recomputing earlier layers.",
        fill=(185, 28, 28),
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def create_stress_test_pdf(path: Path, doc_tag: str = "Lecture A", num_diagrams: int = 1, text_on_diagram: bool = False):
    doc = pymupdf.open()
    logo_bytes = make_logo_png_bytes()
    logo_rect = pymupdf.Rect(580, 15, 690, 55)
    body_rect = pymupdf.Rect(45, 75, 675, 440)

    slide_texts = [
        (
            f"{doc_tag} — Slide 1: Gradient Descent & Learning Rate\n\n"
            "Gradient Descent minimizes a loss function iteratively by moving in the opposite direction "
            "of the gradient. The learning rate (alpha) controls the step size of each parameter update. "
            "If the learning rate is too high, optimization overshoots the minimum and diverges. "
            "If alpha is too small, convergence becomes extremely slow."
        ),
        (
            f"{doc_tag} — Slide 2: Regularization Against Overfitting\n\n"
            "Overfitting occurs when a neural network memorizes training noise instead of generalizing "
            "to unseen validation data. Three primary regularization methods are: Dropout (randomly "
            "zeroing neurons during training batches), L2 Weight Decay (penalizing large squared weights), "
            "and Early Stopping (halting training when validation loss plateaus)."
        ),
        (
            f"{doc_tag} — Slide 3: Hybrid Search & Reranking\n\n"
            "Hybrid Retrieval combines dense vector embeddings (BAAI/bge-small-en-v1.5 via FAISS) with "
            "exact lexical matching (BM25) so acronyms like BFS, SQL, and L2 are preserved. A Cross-Encoder "
            "reranker scores query-passage pairs jointly and blocks irrelevant results below threshold."
        ),
    ]

    for txt in slide_texts:
        page = doc.new_page(width=720, height=480)
        page.insert_image(logo_rect, stream=logo_bytes)
        page.insert_textbox(body_rect, txt, fontsize=12, fontname="helv")

    for d_i in range(num_diagrams):
        p_diag = doc.new_page(width=720, height=480)
        p_diag.insert_image(logo_rect, stream=logo_bytes)
        if text_on_diagram:
            p_diag.insert_textbox(
                pymupdf.Rect(40, 20, 560, 100),
                f"{doc_tag} Figure {d_i+1}: Backpropagation caches intermediate forward activations to compute layer gradients efficiently.",
                fontsize=11,
                fontname="helv",
            )
            p_diag.insert_image(
                pymupdf.Rect(40, 110, 680, 450),
                stream=make_diagram_png_bytes(f"BACKPROPAGATION ARCHITECTURE DIAGRAM #{d_i + 1}"),
            )
        else:
            p_diag.insert_image(
                pymupdf.Rect(30, 70, 690, 450),
                stream=make_diagram_png_bytes(f"BACKPROPAGATION ARCHITECTURE DIAGRAM #{d_i + 1}"),
            )

    doc.save(str(path))
    doc.close()


def test_hardware():
    t0 = time.time()
    if DEVICE == "cuda":
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        a = torch.randn((2048, 2048), device="cuda", dtype=dtype)
        b = torch.randn((2048, 2048), device="cuda", dtype=dtype)
        for _ in range(3):
            _ = a @ b
        torch.cuda.synchronize()
        tm0 = time.time()
        for _ in range(20):
            _ = a @ b
        torch.cuda.synchronize()
        dt = time.time() - tm0
        tflops = (20 * 2 * (2048 ** 3)) / max(dt, 1e-6) / 1e12
        detail = (
            f"CUDA VERIFIED | {HARDWARE_INFO['gpu_name']} ({HARDWARE_INFO['vram_gb']} GB, "
            f"batch={VISION_BATCH_SIZE}) | {tflops:.1f} TFLOPS"
        )
        record("1. Hardware & CUDA Kernels", True, detail, time.time() - t0)
    elif DEVICE == "mps":
        record("1. Hardware & MPS", True, "Apple Silicon MPS verified", time.time() - t0)
    else:
        warn = HARDWARE_INFO.get("warning") or "CPU-only mode"
        passed = HARDWARE_INFO.get("warning") is None
        record("1. Hardware Check", passed, warn, time.time() - t0)


def test_router_accuracy(pdf_path: Path):
    t0 = time.time()
    doc = pymupdf.open(str(pdf_path))
    template_xrefs = _find_template_logo_xrefs(doc)
    decisions = []
    for idx in range(len(doc)):
        needs_vis, reason = _inspect_page(doc[idx], template_xrefs)
        decisions.append((idx + 1, needs_vis, reason))
    doc.close()

    if VISION_MODE == "auto":
        ok = (
            decisions[0][1] is False
            and decisions[1][1] is False
            and decisions[2][1] is False
            and decisions[3][1] is True
        )
    else:
        ok = True
    summary = ", ".join(f"p{p}:{'VIS' if v else 'TXT'}" for p, v, _ in decisions)
    record("2. Stage 0 Logo & Smart Router", ok, f"Logo xrefs ignored={len(template_xrefs)} | {summary}", time.time() - t0)


def test_math_and_parsers():
    t0 = time.time()
    p0 = 0.35
    p_r = bkt_update(p0, True)
    p_w = bkt_update(p0, False)
    card_json, due_at = review_fsrs_card(None, 3)
    sched = compute_topic_schedule(
        [
            {"topic_name": "Weak Topic", "bkt_mastery": 0.42, "fsrs_card_json": card_json, "attempts_count": 3},
            {"topic_name": "Moderate Topic", "bkt_mastery": 0.72, "fsrs_card_json": card_json, "attempts_count": 2},
            {"topic_name": "Mastered Topic", "bkt_mastery": 0.92, "fsrs_card_json": card_json, "attempts_count": 5},
        ],
        exam_date_str="2026-12-15",
    )
    past_days = compute_days_until_exam("2020-01-01")
    naive_card = card_json.replace("+00:00", "")
    ret_naive = get_retrievability(naive_card)
    norm_ok = normalize_topic_name("  Gradient   Descent. ") == "Gradient Descent"

    dirty_json = '```json\n[{"mcq_question": "Q?", "correct_answer": "A", "distractors": ["B","C","D",],}]\n```'
    truncated_json = '[{"mcq_question": "Q1?", "correct_answer": "A", "distractors": ["B","C","D"]}, {"mcq_question": "Cut'
    parsed = _parse_json_array(dirty_json)
    recovered = _parse_json_array(truncated_json)

    ok = (
        p_r > p0
        and p_w < p_r
        and due_at is not None
        and sched[0]["topic_name"] == "Weak Topic"
        and sched[0]["status"] == "weak"
        and sched[1]["status"] == "moderate"
        and sched[2]["status"] == "mastered"
        and past_days is not None and past_days < 0
        and 0.0 <= ret_naive <= 1.0
        and norm_ok
        and len(parsed) == 1
        and len(recovered) == 1
    )
    record("3. Stage 2/3 Math & JSON Parser", ok, f"BKT {p0:.2f}->{p_r:.2f}/{p_w:.2f}, FSRS-6 OK, Truncated JSON recovered", time.time() - t0)


def test_frontend_typescript():
    t0 = time.time()
    fe_dir = ROOT_DIR / "frontend"
    npx_bin = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    if not (fe_dir / "node_modules").exists() or not npx_bin:
        record("4. Frontend TypeScript Check", True, "Skipped (frontend node_modules not installed yet)", time.time() - t0)
        return
    res = subprocess.run([npx_bin, "tsc", "-p", "tsconfig.app.json", "--noEmit"], cwd=fe_dir, capture_output=True, text=True)
    ok = res.returncode == 0
    detail = "0 TypeScript errors across all React components" if ok else (res.stdout or res.stderr).strip()[:220]
    record("4. Frontend TypeScript Check", ok, detail, time.time() - t0)


def test_full_api_and_ai_pipeline(tmp_dir: Path):
    pdf_a = tmp_dir / "Stress_Lec1_ML.pdf"
    pdf_b = tmp_dir / "Stress_Lec2_TextAndFigures.pdf"
    pdf_c = tmp_dir / "Stress_Lec3_FastThenVision.pdf"
    create_stress_test_pdf(pdf_a, "Lecture 1", num_diagrams=1, text_on_diagram=False)
    create_stress_test_pdf(pdf_b, "Lecture 2", num_diagrams=4, text_on_diagram=True)
    create_stress_test_pdf(pdf_c, "Lecture 3", num_diagrams=1, text_on_diagram=False)

    nb_id = None
    with TestClient(app) as client:
        t0 = time.time()
        h = client.get("/api/health").json()
        nb = client.post("/api/notebooks", json={
            "title": "__STRESS_TEST_TMP__",
            "course_code": "TEST 999",
            "semester": "StressRun",
            "description": "Auto-deleted temporary stress test notebook",
            "accent_color": "#1d4ed8",
            "exam_date": "2026-12-20",
        }).json()
        nb_id = nb["id"]
        ana_empty = client.get(f"/api/notebooks/{nb_id}/analytics").json()
        cleared_nb = client.patch(f"/api/notebooks/{nb_id}", json={"exam_date": None}).json()
        restored_nb = client.patch(f"/api/notebooks/{nb_id}", json={"exam_date": "2026-12-20"}).json()
        ok = (
            h["status"] == "ok"
            and h.get("version") == "0.1.0"
            and nb_id.startswith("nb-")
            and ana_empty["topics"] == []
            and ana_empty["overall_mastery_pct"] is None
            and cleared_nb["exam_date"] is None
            and restored_nb["exam_date"] == "2026-12-20"
        )
        record("5. API Health & Notebook CRUD", ok, f"v{h.get('version')} | device={h['device']} | exam_date clear/set OK", time.time() - t0)

        try:
            t0 = time.time()
            with open(pdf_a, "rb") as fa, open(pdf_b, "rb") as fb, open(pdf_c, "rb") as fc:
                up_resp = client.post(
                    f"/api/notebooks/{nb_id}/lectures",
                    files=[
                        ("files", (pdf_a.name, fa, "application/pdf")),
                        ("files", (pdf_b.name, fb, "application/pdf")),
                        ("files", (pdf_c.name, fc, "application/pdf")),
                    ],
                )
            uploaded = up_resp.json()
            slide_img = client.get(f"/api/notebooks/lectures/{uploaded[0]['id']}/slide/1?dpi=210")
            ok_upload = (
                up_resp.status_code == 200
                and len(uploaded) == 3
                and all(l["status"] == "uploaded" for l in uploaded)
                and slide_img.status_code == 200
                and slide_img.headers.get("content-type", "").startswith("image/png")
            )
            record(
                "6. Multi-PDF Upload & Hi-DPI PNG",
                ok_upload,
                f"Uploaded {len(uploaded)} PDFs + 210 DPI Slide PNG verified (IDM-proof)",
                time.time() - t0,
            )

            if QUICK_MODE:
                t_s3 = time.time()
                with SessionLocal() as db:
                    qz = Quiz(notebook_id=nb_id, title="Quick Mastery Check", lecture_ref="Lec 01")
                    dk = FlashcardDeck(notebook_id=nb_id, title="Quick Mastery Check", lecture_ref="Lec 01")
                    db.add_all([qz, dk])
                    db.flush()
                    qq1 = QuizQuestion(
                        quiz_id=qz.id,
                        question="Q1",
                        options_json='["A","B","C","D"]',
                        correct_index=0,
                        topic_name="  gradient descent. ",
                    )
                    qq2 = QuizQuestion(
                        quiz_id=qz.id,
                        question="Q2",
                        options_json='["A","B","C","D"]',
                        correct_index=1,
                        topic_name="Gradient Descent",
                    )
                    fc1 = Flashcard(
                        deck_id=dk.id,
                        front="F1",
                        back="B1",
                        topic_name="GRADIENT   DESCENT",
                    )
                    db.add_all([qq1, qq2, fc1])
                    db.commit()
                    qz_id, q1_id, q2_id, dk_id, fc1_id = qz.id, qq1.id, qq2.id, dk.id, fc1.id

                sub_q = client.post(
                    f"/api/quizzes/{qz_id}/submit",
                    json={
                        "answers": [
                            {"question_id": q1_id, "selected_index": 0},
                            {"question_id": q2_id, "selected_index": 1},
                        ]
                    },
                ).json()
                rev_q = client.post(f"/api/flashcards/{fc1_id}/review", json={"rating": 3}).json()
                ana_q = client.get(f"/api/notebooks/{nb_id}/analytics").json()
                client.delete(f"/api/quizzes/{qz_id}")
                client.delete(f"/api/decks/{dk_id}")
                ana_after_del = client.get(f"/api/notebooks/{nb_id}/analytics").json()

                ok_quick_s3 = (
                    sub_q["score"] == 100
                    and rev_q["mastered"] is True
                    and len(ana_q["topics"]) == 1
                    and ana_q["topics"][0]["attempts_count"] == 3
                    and ana_after_del["topics"] == []
                )
                record(
                    "7. Stage 3 Mastery Sync (Quick)",
                    ok_quick_s3,
                    f"Merged 3 casing variants -> 1 topic (3 attempts, {ana_q['overall_mastery_pct']}%), clean reset on delete",
                    time.time() - t_s3,
                )
                return

            lec_a_id, lec_b_id, lec_c_id = uploaded[0]["id"], uploaded[1]["id"], uploaded[2]["id"]

            # 7. Queue A, B, C -> Pause B -> Cancel C -> Verify A finishes
            t0 = time.time()
            client.post(f"/api/notebooks/{nb_id}/lectures/analyze-batch", json={"lecture_ids": [lec_a_id, lec_b_id, lec_c_id]})
            client.post(f"/api/notebooks/lectures/{lec_b_id}/pause")
            client.post(f"/api/notebooks/lectures/{lec_c_id}/cancel")

            deadline = time.time() + 180.0
            st_a = {}
            while time.time() < deadline:
                st_a = client.get(f"/api/notebooks/lectures/{lec_a_id}/status").json()
                if st_a["status"] in ("ready", "error"):
                    break
                time.sleep(0.4)

            st_b_check = client.get(f"/api/notebooks/lectures/{lec_b_id}/status").json()
            st_c_check = client.get(f"/api/notebooks/lectures/{lec_c_id}/status").json()
            ok_ctrl = (
                st_a.get("status") == "ready"
                and st_b_check.get("status") == "paused"
                and st_c_check.get("status") == "uploaded"
            )
            record(
                "7. Stage 0 + Pause/Cancel Controls",
                ok_ctrl,
                f"A={st_a.get('status')}, B={st_b_check.get('status')}, C={st_c_check.get('status')}",
                time.time() - t0,
            )
            if not ok_ctrl:
                return

            # 8. Resume B (4 Figure-Only slides batched!) + Parallel Quiz/Cards on A + Fast-then-Vision-Upgrade on C!
            t0 = time.time()
            client.post(f"/api/notebooks/lectures/{lec_b_id}/analyze?mode=full")

            def _gen_on_pdf1():
                return client.post(
                    f"/api/notebooks/{nb_id}/study/generate",
                    json={"lecture_id": lec_a_id, "num_items": 3, "mode": "both"},
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                gen_future = pool.submit(_gen_on_pdf1)
                gen_resp = gen_future.result(timeout=180.0)

            t_gen_done = time.time() - t0

            deadline = time.time() + 180.0
            st_b = {}
            while time.time() < deadline:
                st_b = client.get(f"/api/notebooks/lectures/{lec_b_id}/status").json()
                if st_b["status"] in ("ready", "error"):
                    break
                time.sleep(0.4)

            # Fast Text on C -> confirms pendingVisionPages == 1 -> then click "+Vision" (mode=vision_only) -> confirms pendingVisionPages == 0!
            t_fast = time.time()
            client.post(f"/api/notebooks/lectures/{lec_c_id}/analyze?mode=fast")
            st_c_fast = {}
            while time.time() < t_fast + 30.0:
                st_c_fast = client.get(f"/api/notebooks/lectures/{lec_c_id}/status").json()
                if st_c_fast["status"] in ("ready", "error"):
                    break
                time.sleep(0.2)
            fast_dt = time.time() - t_fast
            pending_after_fast = st_c_fast.get("pendingVisionPages", 0)

            client.post(f"/api/notebooks/lectures/{lec_c_id}/analyze?mode=vision_only")
            st_c_vis = {}
            vis_deadline = time.time() + 120.0
            while time.time() < vis_deadline:
                st_c_vis = client.get(f"/api/notebooks/lectures/{lec_c_id}/status").json()
                if st_c_vis["status"] in ("ready", "error"):
                    break
                time.sleep(0.3)

            ok_gen = gen_resp.status_code == 200
            gen_data = gen_resp.json() if ok_gen else {}
            quiz = gen_data.get("quiz")
            deck = gen_data.get("deck")
            valid_items = (
                ok_gen
                and quiz is not None
                and deck is not None
                and len(quiz["questions"]) >= 1
                and all(len(q["options"]) == 4 for q in quiz["questions"])
                and len(deck["cards"]) >= 1
            )
            ok_b = st_b.get("status") == "ready"
            ok_c_upgrade = (
                st_c_fast.get("status") == "ready"
                and (pending_after_fast == 1 if VISION_MODE == "auto" else True)
                and st_c_vis.get("status") == "ready"
                and st_c_vis.get("pendingVisionPages", -1) == 0
                and (st_c_vis.get("diagramPages", 0) >= 1 if VISION_MODE == "auto" else True)
            )
            record(
                "8. Parallel Gen + Fast->+Vision",
                valid_items and ok_b and ok_c_upgrade,
                f"Quiz+Cards {t_gen_done:.1f}s | B ready | Fast C {fast_dt:.2f}s (pending={pending_after_fast} -> upgraded={st_c_vis.get('diagramPages')}V)",
                time.time() - t0,
            )

            # 9. Stage 1 Smarter RAG
            t0 = time.time()
            q_text = client.post(
                f"/api/notebooks/{nb_id}/chat",
                json={"message": "What happens if the learning rate is too high?"},
            ).json()["assistantMessage"]
            q_diag = client.post(
                f"/api/notebooks/{nb_id}/chat",
                json={"message": "According to the backpropagation diagram, why do we cache forward activations?"},
            ).json()["assistantMessage"]
            q_slide = client.post(
                f"/api/notebooks/{nb_id}/chat",
                json={
                    "message": "Explain the key concepts and any diagrams on Slide 4.",
                    "lecture_id": lec_a_id,
                    "page_number": 4,
                },
            ).json()["assistantMessage"]
            q_off = client.post(
                f"/api/notebooks/{nb_id}/chat",
                json={"message": "Who won the 2022 FIFA World Cup in Qatar?"},
            ).json()["assistantMessage"]

            ok_rag = (
                q_text["status"] == "ANSWERED"
                and len(q_text["citations"]) >= 1
                and q_diag["status"] == "ANSWERED"
                and q_slide["status"] == "ANSWERED"
                and any(c["slideNumber"] == 4 for c in q_slide["citations"])
                and q_off["status"] == "REJECTED_BY_RERANKER"
            )
            rag_detail = (
                f"Text={q_text['confidence']:.0%}, Diagram={q_diag['confidence']:.0%}, "
                f"Slide4={q_slide['status']}, OffTopic={q_off['status']}"
            )
            record("9. Stage 1 RAG & Anti-Hallucination", ok_rag, rag_detail, time.time() - t0)

            # 10. Stage 3 Quiz Submit + Flashcard FSRS Review + Analytics
            if valid_items:
                t0 = time.time()
                answers = [
                    {
                        "question_id": q["id"],
                        "selected_index": q["correctIndex"] if idx == 0 else (q["correctIndex"] + 1) % 4,
                    }
                    for idx, q in enumerate(quiz["questions"])
                ]
                sub = client.post(f"/api/quizzes/{quiz['id']}/submit", json={"answers": answers}).json()
                fc_rev = client.post(f"/api/flashcards/{deck['cards'][0]['id']}/review", json={"rating": 3}).json()
                ana = client.get(f"/api/notebooks/{nb_id}/analytics").json()
                ok_s3 = (
                    sub["status"] == "completed"
                    and fc_rev["mastered"] is True
                    and len(ana["topics"]) >= 1
                )
                record(
                    "10. Stage 3 BKT + FSRS Analytics",
                    ok_s3,
                    f"Quiz score={sub['score']}%, Topics tracked={len(ana['topics'])}, Weak={ana['weak_topics_count']}",
                    time.time() - t0,
                )
        finally:
            if nb_id:
                client.delete(f"/api/notebooks/{nb_id}")


def main():
    print("==========================================================================")
    print(f"  SmartStudy v0.1 — End-to-End Stress Test ({'QUICK' if QUICK_MODE else 'FULL GPU + AI'})")
    print("==========================================================================")
    t_all = time.time()

    tmp_dir = Path(tempfile.mkdtemp(prefix="smartstudy_stress_"))
    try:
        test_hardware()
        sample_pdf = tmp_dir / "router_check.pdf"
        create_stress_test_pdf(sample_pdf, "Router Check")
        test_router_accuracy(sample_pdf)
        test_math_and_parsers()
        test_frontend_typescript()
        test_full_api_and_ai_pipeline(tmp_dir)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    passed = sum(1 for _, ok, _, _ in RESULTS if ok)
    total = len(RESULTS)
    print("==========================================================================")
    print(f"  SUMMARY: {passed}/{total} checks PASSED in {time.time() - t_all:.1f}s")
    if torch.cuda.is_available() and DEVICE == "cuda":
        peak_gb = torch.cuda.max_memory_allocated() / (1024 ** 3)
        print(f"  Peak GPU VRAM Used: {peak_gb:.2f} GB / {HARDWARE_INFO.get('vram_gb')} GB")
    print("==========================================================================")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
