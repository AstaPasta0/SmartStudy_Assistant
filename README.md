# SmartStudy AI Assistant (`v0.1` Prototype)

A local-first, 100% open-source, NotebookLM-style AI study platform built with a visual React workspace and a 4-stage local PyTorch pipeline. Each course lives in an isolated **Subject Notebook** with its own private vector index, lecture PDFs, grounded Q&A, quizzes, flashcards, and spaced-repetition mastery tracker — with **zero commercial AI APIs**.

---

## 1. Quick Start (Run on Any Device in 1 Click)

**Prerequisites:** [Python 3.11+](https://www.python.org/downloads/), [Node.js 18+](https://nodejs.org/), and [Git](https://git-scm.com/).

```bash
git clone https://github.com/AstaPasta0/SmartStudy_Assistant.git
cd SmartStudy_Assistant
```

- **Windows:** Double-click **`start.bat`**
- **macOS / Linux:** Run **`python3 launch.py`**

### What Happens Automatically on First Run
1. Creates an isolated virtual environment inside `backend/.venv/`.
2. Detects your hardware automatically:
   - **NVIDIA GPU (RTX 50-series `sm_120`, RTX 20/30/40):** Queries GPU compute capability & driver CUDA version, installs the matching PyTorch CUDA build, runs a live GPU kernel self-test, and auto-scales Vision batch size by VRAM.
   - **Apple Silicon Mac (M1/M2/M3/M4):** Installs PyTorch with Metal (`MPS`) acceleration and safe op fallback.
   - **CPU-Only Laptops:** Installs standard PyTorch cleanly (use the **⚡ Fast** button in the UI or set `VISION_MODE=off` in `.env` for instant text-only indexing).
3. Installs Python (`backend/requirements.txt`) and Frontend (`frontend/package.json`) packages — and auto-syncs whenever teammates add new dependencies.
4. Boots FastAPI (`http://127.0.0.1:8000`) + Vite (`http://localhost:5173`) and opens the app in your browser.
5. Clicking **Shut Down** in the top bar (or closing all SmartStudy browser tabs) cleanly stops both servers and closes the terminal window.

> **First-Run Model Download:** The first time you run Vision analysis or Chat, Hugging Face downloads `Qwen/Qwen3-VL-2B-Instruct` (~4.26 GB), `BAAI/bge-small-en-v1.5` (~133 MB), and `cross-encoder/ms-marco-MiniLM-L-6-v2` (~91 MB) **once** into your local cache. Every run after that starts in ~1 second.

---

## 2. What Is Included in the `v0.1` Visual Prototype

- **Visual Notebook Library & Locked 3-Column Workspace:** Manage isolated course notebooks, switch smoothly between **Grounded Chat** and the built-in **IDM-Proof Slide Viewer** (Linear Scroll + Single Page toggle, 50%–300% zoom, `Ctrl+Wheel`, **Expand Center**, and **Fullscreen**), and keep all panels independently scrollable.
- **On-Demand Multi-PDF Queue (`Fast` + `+Vision` Later):** Upload multiple PDFs without auto-processing; choose **⚡ Fast** (<1s text indexing with a **`+Vision (N)`** upgrade button kept available for skipped diagram slides) or full **Analyze**, with **Pause / Resume / Cancel** controls.
- **Priority GPU Concurrency:** Interactive **Chat Q&A** and **Quiz / Flashcard Generation** automatically preempt background PDF Vision batches so you can study already-indexed lectures while another PDF analyzes.

### 4-Stage AI Pipeline

| Stage | Module | Models & Tools | Responsibility |
| :--- | :--- | :--- | :--- |
| **Stage 0: Smart PDF Router** | `backend/services/stage0_pdf.py` | `pymupdf4llm` + Logo/Banner Filter + Batched `Qwen/Qwen3-VL-2B-Instruct` | Extracts digital text in milliseconds; batches visual figures & scans on GPU; supports Pause/Resume/Cancel and `Fast -> +Vision` upgrades. |
| **Stage 1: Smarter RAG** | `backend/services/stage1_rag.py` | `BAAI/bge-small-en-v1.5` (`FAISS`) + `BM25` + `cross-encoder/ms-marco-MiniLM-L-6-v2` + `Qwen3-VL-2B` | Hybrid search + Cross-Encoder Anti-Hallucination Gate + direct slide-targeted Q&A (`Explain Slide N`) + clickable citations jumping to the exact slide. |
| **Stage 2: Study Generator** | `backend/services/stage2_quiz.py` | Shared `Qwen/Qwen3-VL-2B-Instruct` + semantic dedup & distractor filters | Single-pass 4-option MCQ + Flashcard generator with explanations and truncated-JSON recovery. |
| **Stage 3: Mastery & Plan** | `backend/services/stage3_math.py` | Bayesian Knowledge Tracing (BKT) + `py-fsrs` (FSRS-6) + Exam Countdown | Tracks weak topics (<60%), memory decay, and daily study priorities per notebook. |

---

## 3. Repository Structure (Where Everything Lives)

```text
SmartStudy_Assistant/
├── start.bat / launch.py          # 1-click cross-platform setup, GPU self-heal & launcher
├── sync.bat / git_sync.py         # Safe GitHub pull/push/branch/backup helper
├── .env.example                   # Config template (copied to .env automatically)
├── TEAM_WORKFLOW.md               # Protected-main PR workflow & safe syncing guide
├── backend/
│   ├── main.py                    # FastAPI app, startup recovery & /api/health
│   ├── requirements.txt           # Python dependencies (auto-synced by launch.py)
│   ├── stress_test.py             # 10-point full GPU + AI stress test (or --quick)
│   ├── core/
│   │   ├── config.py              # Hardware probe, TF32, VRAM batch auto-sizing
│   │   ├── database.py            # SQLAlchemy models + SQLite WAL + safe migrations
│   │   └── model_manager.py       # Lazy GPU loader, PriorityGPULock, batched Vision, LoRA hook
│   ├── services/
│   │   ├── stage0_pdf.py          # Smart Page Router + sequential FIFO queue
│   │   ├── stage1_rag.py          # Hybrid FAISS/BM25 + Cross-Encoder gate
│   │   ├── stage2_quiz.py         # 4-option MCQ + Flashcard generation & filtering
│   │   └── stage3_math.py         # BKT + FSRS-6 + Exam Countdown math
│   ├── routers/                   # REST endpoints (notebooks, chat, study_tools, analytics, system)
│   └── adapters/                  # Drop-in folders for future LoRA weights (Stage 0 & Stage 2)
└── frontend/
    ├── package.json               # React 18, Vite 6, TypeScript, Tailwind CSS v4, Lucide
    └── src/
        ├── api/client.ts          # Typed REST client
        ├── types/study.ts         # Shared TypeScript interfaces
        ├── pages/                 # NotebookLibrary.tsx & SubjectWorkspace.tsx
        └── components/            # Navbar, CourseSourcesSidebar, ChatWorkspace, PdfViewerPanel, Modals, ...
```

---

## 4. Verification & Automated Testing

Before opening a Pull Request or pushing changes, run the verification checks from the project root:

```powershell
# Fast ~2-second verification (hardware probe, router, BKT/FSRS math, JSON recovery, API, TypeScript)
.\backend\.venv\Scripts\python.exe backend\stress_test.py --quick

# Full 10-point GPU + AI end-to-end stress test (Batched Vision, Pause/Cancel, Fast->+Vision, RAG & MCQs)
.\backend\.venv\Scripts\python.exe backend\stress_test.py

# Production frontend TypeScript + Vite build check
npm --prefix frontend run build
```

*(macOS / Linux: replace `.\backend\.venv\Scripts\python.exe` with `./backend/.venv/bin/python`.)*

---

## 5. How to Continue Development (Next Milestones)

`main` is protected by a Pull Request ruleset (`protect-main`) so every milestone stays cleanly reviewable. Create a feature branch via **`sync.bat`** (Windows) or **`python3 git_sync.py`** (macOS / Linux) and see [`TEAM_WORKFLOW.md`](TEAM_WORKFLOW.md):

1. **Fine-Tune Stage 0 Vision LoRA (`feat/stage0-vision-lora`):** Train a QLoRA adapter on `AI2D` / `ChartQA` for sharper diagram & chart extraction, then drop the adapter folder into `backend/adapters/stage0_vision_lora/`. `ModelManager` automatically detects `adapter_config.json` and hot-swaps it on startup.
2. **Fine-Tune Stage 2 Quiz LoRA (`feat/stage2-quiz-lora`):** Train a QLoRA adapter on `SciQ` / `RACE` for tougher exam distractors, and drop it into `backend/adapters/stage2_quiz_lora/`.
3. **Evaluate Stage 1 RAG (`feat/stage1-eval`):** Benchmark Retrieval Recall@5 and tune `RERANK_THRESHOLD` in `.env` against real university slides.
4. **Upgrade Storage or Frontend:**
   - **Database:** Change `DATABASE_URL` in `.env` from SQLite to `postgresql://user:pass@host/db` (SQLAlchemy handles the rest).
   - **UI Extensions:** Add slide annotation/highlighting tools inside `frontend/src/components/PdfViewerPanel.tsx`, cross-subject exam calendars, or dark mode.

> Your uploaded PDFs, SQLite database (`data/`), and local `.env` are permanently excluded by `.gitignore` and are **never** overwritten by Git pulls.
