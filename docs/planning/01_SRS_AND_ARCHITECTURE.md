# SmartStudy Cloud AI Platform — Software Requirements Specification (SRS) & System Architecture

**Document ID:** `SS-PLAN-01`  
**Version:** `1.0 (Pass 1 — Formal Systems Analysis & Presentation Baseline)`  
**System:** SmartStudy Cloud AI Platform (`$0` Cloud-Native, Multi-User, Model-Agnostic Personalized AI Learning OS)  
**Baseline Heritage:** Pivoted from `v0.1` Local Single-User Feasibility Prototype  

---

## 1. Introduction

### 1.1 Motivation & Academic Context
University students in STEM and data-intensive disciplines routinely manage five to seven concurrent courses per semester, each distributed across hundreds of multimodal lecture slides containing dense prose, mathematical notation, system architecture diagrams, and experimental tables. Effective academic mastery requires three tightly coupled cognitive processes: **comprehension** of multimodal source material, **active retrieval practice** calibrated to cognitive depth and memory decay, and **metacognitive self-regulation** across competing exam deadlines and prerequisite chains.

In practice, today's AI study tools fragment this workflow. Document Q&A assistants answer isolated prompts without tracking whether the student actually retains the concept; flashcard apps optimize spaced repetition in isolation from lecture context and conceptual prerequisites; and general-purpose conversational Large Language Models (LLMs) frequently hallucinate out-of-syllabus methods while knowing nothing about a student's cross-course exam schedule or recurring reasoning errors.

### 1.2 High-Level Value Proposition
The **SmartStudy Cloud AI Platform** unifies grounded multimodal comprehension, adaptive active recall, explainable knowledge tracing, and cross-curriculum coaching inside a **Two-Tier Interlocked AI Learning Operating System** built strictly on a **`$0` student cloud stack**:

1. **Level 1 — Personalized Global Student Dashboard:** A curriculum-wide control center backed by a living student profile (`user_profiles`), an action-capable **Global AI Study Coach** with visibility across every enrolled notebook, and an event-driven **Proactive Triage & Notification Engine** that flags exam danger, memory decay, and prerequisite bottlenecks before exams occur.
2. **Level 2 — Per-Course Subject Workspace:** A dedicated 3-column academic workspace per course pairing an **Overhauled Layout-Aware Vision & Document Pipeline**, a **Hybrid Search & Cross-Encoder Hallucination-Gated RAG Tutor** with clickable `[Lecture, Slide]` and figure citations, a **Unified Bloom's Taxonomy Quiz & FSRS-6 Flashcard Studio**, and a **Two-Tier Explainable Weak-Topic Predictor** (Bayesian Knowledge Tracing cold start transitioning to a SHAP-explained Gradient Boosted Decision Tree model with prerequisite risk propagation).

---

## 2. Problem Definition

University learners face four concrete, empirically verifiable technical and pedagogical breakdowns across existing study workflows:

| ID | Problem Statement | Root Technical / Pedagogical Cause | Verifiable Impact on Students |
| :--- | :--- | :--- | :--- |
| **P1** | **Multimodal Slide Blindness & Template Noise** | Conventional PDF text extractors flatten multi-column layouts, mangle mathematical formulas, ignore embedded block diagrams/charts, and index repeating university header/footer logos as hundreds of duplicate artefacts. | Critical STEM concepts conveyed visually (state machines, neural architectures, circuit/timing plots) become invisible to search, while noisy chunks degrade retrieval precision. |
| **P2** | **Ungrounded LLM Hallucinations & Missing Provenance** | General-purpose LLMs rely on parametric memory rather than closed-syllabus evidence, answering course-specific prompts with external notation, unverified claims, or fabricated slide references. | Students study material that conflicts with their instructor's syllabus and cannot audit answers back to an exact `[Lecture, Slide]` or diagram prior to closed-book exams. |
| **P3** | **Static Practice Disconnected from Memory Decay & Cognitive Depth** | Standard AI quiz generators emit one-off recall questions without tagging cognitive complexity (Bloom's Taxonomy), measuring response latency (`response_time_ms`), capturing misconception patterns (`error_context`), or scheduling reviews along individual forgetting curves. | Students fall into the illusion of competence—mastering shallow recognition while failing application-level exam problems and forgetting earlier lectures before finals. |
| **P4** | **Siloed Course Tools & Opaque Study Prioritization** | Existing notebooks and flashcard decks operate in strict per-course isolation with zero awareness of cross-subject exam dates, prerequisite dependencies between topics, or explainable reasons *why* a topic is at risk. | Students misallocate limited daily study minutes across 5–7 courses, discovering foundational prerequisite gaps too late to recover before high-weight exams. |

---

## 3. Main Objectives (SMART Framework)

All system design, AI benchmarking, and engineering milestones align to five Specific, Measurable, Achievable, Relevant, and Time-bound (SMART) objectives:

| ID | Objective Title | Specific & Measurable Engineering Target | Verification Method & Timeline |
| :--- | :--- | :--- | :--- |
| **O1** | **Zero-Cost Multi-User Cloud Architecture** | Deploy a multi-tenant web platform on a `$0.00/month` student cloud stack (Vercel/Cloudflare Pages + FastAPI CPU tier + Supabase Auth/PostgreSQL/`pgvector`/Storage) enforcing 100% Row-Level Security (`auth.uid() = user_id`) across all 14 tables and zero client-side GPU installation. | Multi-account penetration/isolation tests and resource quota audit (<500 MB DB, <1 GB Storage) completed by **Phase 3**. |
| **O2** | **Layout-Aware Vision & Document Ingestion** | Achieve **≥90% structural text/table/formula fidelity** and **≥95% repeating template logo suppression** on university STEM PDFs (≤20 MB) while extracting WebP figure crops, `concept_tags`, and `topic_dependencies` via a swappable VLM (`api` or QLoRA `custom_finetuned`). | Automated benchmark on curated multi-course university slide test pack completed in **Phase 4**. |
| **O3** | **Hallucination-Gated Hybrid Subject RAG Tutor** | Achieve **≥0.85 Retrieval Recall@5** and **<5% unsupported factual claim rate** using conversational query rewriting, user-scoped Hybrid Search (`halfvec(384)` + Postgres `tsvector`), Cross-Encoder reranking, an Anti-Hallucination Gate, clickable `[Lecture, Slide]` + figure citations, and Two-Layer Conversational Memory. | Retrieval & faithfulness evaluation on annotated Q&A + unanswerable adversarial queries in **Phase 4–5**. |
| **O4** | **Adaptive Study Studio & Explainable Two-Tier Mastery Engine** | Generate single-pass Bloom-leveled MCQs (`recall`, `understanding`, `application`) and FSRS-6 flashcards while predicting topic weakness in **<50 ms CPU latency**—using BKT+FSRS for cold start (<5 attempts) and a trained LightGBM/XGBoost model (**ROC-AUC ≥ 0.78** on EdNet/ASSISTments) with top-3 SHAP explanations and prerequisite risk propagation. | Offline benchmark against DKT/LSTM baselines plus live closed-loop latency & calibration audit in **Phase 4–5**. |
| **O5** | **Interlocked Global AI Coach & Proactive Triage** | Connect subject-level mastery, exam countdowns, and living `user_profiles` into a cross-subject **Global AI Study Coach** (capable of live profile updates and deep action links) and an event-driven notification engine with **0% duplicate alert spam** via `UNIQUE(user_id, dedupe_key)`. | End-to-end integration validation across login, quiz submission, and flashcard review triggers in **Phase 5**. |

---

## 4. Prototype Post-Mortem (`v0.1` Local $\rightarrow$ Cloud-Native Pivot Justification)

### 4.1 What `v0.1` Successfully Validated
Prior to formalizing this cloud architecture, our team built and stress-tested the **`v0.1` Local Visual Prototype** (`SQLite` in WAL mode + `FAISS`/`BM25` + `BAAI/bge-small-en-v1.5` + `cross-encoder/ms-marco-MiniLM-L-6-v2` + local `Qwen/Qwen3-VL-2B-Instruct` + `pymupdf4llm` + BKT/FSRS-6 math). The `v0.1` baseline remains intact in the repository as our proof-of-concept reference and proved three critical hypotheses:
1. **Ergonomic Validation:** The locked 3-column workspace with an integrated, IDM-proof slide viewer and clickable `[Lecture, Slide]` citations dramatically reduced tab-switching friction during study sessions.
2. **Retrieval & Grounding Validation:** Combining dense embeddings (`bge-small-en-v1.5`) with lexical search and a Cross-Encoder relevance threshold reliably blocked off-syllabus hallucinations.
3. **Workflow Validation:** Unifying PDF ingestion, grounded Q&A, single-pass MCQ/flashcard generation, and spaced-repetition mastery tracking inside one coherent flow resonated strongly during student walkthroughs.

### 4.2 Empirical Failure Modes Uncovered in `v0.1`
Testing `v0.1` across our 9 teammates' heterogeneous laptops exposed four structural blockers that make a purely local architecture unviable for real student adoption:

1. **8 GB Laptop VRAM Spillover & Thermal Throttling:** Co-locating `Qwen3-VL-2B-Instruct` (~4.3 GB in FP16/BF16 plus vision tower activations and KV cache) alongside `bge-small-en-v1.5` and the Cross-Encoder caused shared system-RAM spillover on mainstream 4 GB–8 GB student GPUs during batched diagram extraction, multiplying latency by 4x–10x.
2. **Severe CUDA Driver & Wheel Friction:** Supporting RTX 20/30/40/50-series (`sm_120`), Apple Silicon (`MPS`), and CPU-only Windows machines required nearly 20 KB of custom environment self-healing logic (`launch.py`) and still excluded students using thin-and-light laptops, Chromebooks, or tablets.
3. **4.26 GB First-Run Model Download Barrier:** Forcing every end user to download `Qwen3-VL-2B` (~4.26 GB), `bge-small` (~133 MB), and `MiniLM` (~91 MB) before their first chat created an unacceptable onboarding barrier on metered or campus Wi-Fi networks.
4. **Single-User SQLite Isolation & Stateless Pedagogy:** Local `data/*.db` files prevented multi-user authentication, cross-device synchronization, persistent learner profiling, telemetry-trained ML knowledge tracing, and cross-subject curriculum coaching.

### 4.3 Architectural Pivot Matrix (`v0.1` Local vs. Cloud-Native Final System)

| Subsystem | `v0.1` Local Prototype Baseline | Final SmartStudy Cloud AI Platform | Engineering & Pedagogical Gain (`$0` Cost) |
| :--- | :--- | :--- | :--- |
| **Access & Onboarding** | Local Python/Node install + 4.5 GB model download | Browser-native React SPA on **Vercel / Cloudflare Pages** + **Supabase Auth** (Email + Google OAuth) | Zero install; instant multi-device access; 60-second first-login onboarding quiz. |
| **Database & Vector Index** | Single-user local `SQLite` + in-memory/file `FAISS` & `BM25` | Multi-tenant **Supabase PostgreSQL** + `pgvector` (`halfvec(384)` HNSW) + native `tsvector` GIN + strict RLS | Unified ACID transactional + hybrid search store with strict `auth.uid() = user_id` isolation. |
| **PDF & Asset Storage** | Full local filesystem (`data/`) + server-rendered slide caches | **Supabase Private Storage (`lecture-assets`)** + client-side `pdf.js` rendering + WebP figure crops only | Eliminates redundant page PNG storage; keeps 100s of lectures comfortably under 1 GB free limit. |
| **Document Parsing** | `pymupdf4llm` basic text + basic xref filter | Benchmarked layout-aware parser (**Docling / Marker / PyMuPDF**) + dual xref & position-signature logo filter + VLM figure/dependency extraction | Preserves multi-column reading order, tables, formulas, high-res WebP figures, and prerequisite edges. |
| **Heavy Generative AI** | Hardcoded local `Qwen3-VL-2B-Instruct` on student GPU | Swappable `AI_PROVIDER=api \| custom_finetuned` (Free cloud APIs daily + Kaggle/Colab GPU tunnel for QLoRA models with auto-fallback) | Zero local VRAM required; enables larger context windows daily plus custom fine-tuned models on demand. |
| **Mastery & Coaching** | Per-notebook BKT + FSRS formula only; no cross-course view | **Two-Tier BKT $\rightarrow$ LightGBM/XGBoost + TreeSHAP** + prerequisite propagation + **Level-1 Global AI Study Coach & Triage Alerts** | Explainable ML predictions (<50 ms on CPU) driving proactive curriculum-wide prioritization. |

---

## 5. Related Works & Gap Analysis

### 5.1 Honest Comparative Feature Matrix

| Capability / Dimension | Google NotebookLM | ChatPDF | Anki (with FSRS) | Quizlet Plus (Q-Chat) | ChatGPT / Claude | **SmartStudy Cloud AI** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Multi-Document Course Notebooks** | Yes (Strong) | Limited (Folder basic) | No (Card decks only) | Set-based | Projects / GPTs | **Yes (Per-Course Workspaces)** |
| **Layout-Aware Slide Diagram & Formula Cropping** | Partial (Internal multimodal) | Text-centric | Manual image paste | Manual / OCR basic | Per-upload attachment | **Yes (Logo-filtered WebP crops + VLM tags)** |
| **Hybrid Vector+Lexical Search with Slide Citations** | Yes (Inline citations) | Yes (Page citations) | No | No | Weak (No persistent index) | **Yes (`halfvec` + FTS + Cross-Encoder Gate + Figure/Slide jump)** |
| **Living Student Profile & Adaptive Depth** | Minimal (Prompt-level) | No | No | Partial | Memory (Unstructured) | **Yes (Structured `user_profiles` + live Coach updates)** |
| **Bloom-Tagged Quiz + Grounded Distractor Engine** | Basic study guide | Basic questions | No | Yes (Generic difficulty) | Ad-hoc via prompting | **Yes (Single-pass `recall`/`understanding`/`application`)** |
| **Native FSRS-6 Spaced Repetition Scheduling** | No | No | **Yes (Gold standard)** | Custom scheduled review | No | **Yes (Integrated `py-fsrs` FSRS-6 state per card)** |
| **Trained ML Weak-Topic Predictor + XAI (SHAP)** | No | No | Retention stats only | Basic mastery buckets | No | **Yes (BKT cold-start $\rightarrow$ LightGBM + SHAP reasons)** |
| **Prerequisite Graph Risk Propagation** | No | No | No | No | No | **Yes (`topic_dependencies` cascade scoring)** |
| **Cross-Subject Global AI Coach & Triage Alerts** | No (Notebook-siloed) | No | No | No | No automated telemetry | **Yes (Exam danger, decay & imbalance alerts)** |
| **Pluggable Custom Fine-Tuned Academic Adapters** | No (Closed proprietary) | No (Closed) | N/A | No (Closed) | No | **Yes (`AI_PROVIDER=api \| custom_finetuned` QLoRA)** |
| **Cost for Full Student Feature Set** | Free / Paid Plus tier | Freemium (Strict caps) | Free (Desktop/Android), \$25 iOS | Paid Subscription | Freemium / \$20/mo | **`$0.00` Student Cloud Architecture** |

### 5.2 Concise Academic Gap Analysis
Existing platforms excel within isolated quadrants of the learning lifecycle: **Google NotebookLM** sets an industry benchmark for long-context multi-document synthesis, **Anki** provides state-of-the-art FSRS spaced-repetition scheduling once cards are manually authored, and **ChatGPT/Claude** deliver broad conversational reasoning. However, three critical academic gaps remain unsolved across all surveyed systems:

1. **No Closed Pedagogical Telemetry Loop:** Document-grounded RAG platforms (NotebookLM, ChatPDF) are stateless with respect to assessment outcomes—they do not log question-level latency, Bloom-level failure rates, or forgetting curves to adapt future tutoring responses. Conversely, spaced-repetition engines (Anki) lack automated multimodal slide ingestion and conversational remediation.
2. **Absence of Explainable Knowledge Tracing (XAI) & Prerequisite Propagation:** Existing ed-tech dashboards display raw percentage scores without modeling latent mastery trajectories, temporal memory decay, prerequisite bottlenecks, or human-readable feature attributions (SHAP) explaining *why* a student is predicted to struggle on an upcoming exam topic.
3. **Siloed Course Contexts vs. Curriculum Reality:** Even advanced notebook tools isolate each notebook completely. No surveyed free platform aggregates mastery, mistake logs (`error_context`), and exam dates across a student's entire semester into a proactive, cross-subject coaching and triage layer.

---

## 6. Proposed System & Two-Tier Interlocked Architecture

### 6.1 Two-Tier Interlocked Functional Design & Shared Student Brain
SmartStudy Cloud eliminates course silos by connecting **Level 1 (Global Student Dashboard)** and **Level 2 (Per-Course Subject Workspaces)** through a centralized PostgreSQL state layer termed the **Shared Student Brain**:

- **Downward Personalization Flow (Level 1 $\rightarrow$ Level 2):** First-login onboarding and ongoing Global AI Study Coach conversations populate `user_profiles` (`learning_style`, `explanation_depth`, `preferred_difficulty`, `daily_study_minutes`, `custom_ai_notes`). Every Subject RAG Tutor session and Study Studio generation call automatically reads these parameters to calibrate analogies, mathematical rigor, and question difficulty without repetitive prompting.
- **Upward Telemetry & Triage Flow (Level 2 $\rightarrow$ Level 1):** Every lecture ingestion (`document_chunks`, `topic_dependencies`), Subject Tutor struggle signal (`chat_struggle`), quiz attempt (`quiz_questions`), and flashcard review (`flashcards`) writes structured telemetry into `interaction_logs`. This immediately triggers the Two-Tier Weak-Topic Predictor to update `topic_mastery` (including `shap_reasons_json` and prerequisite-adjusted `priority_score`) and emit deduplicated alerts into `notifications`, which surface on the Level-1 Dashboard and inform the Global AI Study Coach's next study plan.

### 6.2 Four-Layer `$0` Cloud-Native Technical Architecture

```mermaid
flowchart TB
    subgraph L1["Layer 1: Client Presentation & PDF Rendering ($0 Vercel / Cloudflare Pages)"]
        UI1["Level 1 UI: Onboarding, Global Dashboard,<br/>Notification Center & Global AI Coach"]
        UI2["Level 2 UI: 3-Column Subject Workspace,<br/>Client pdf.js Slide Viewer & Study Studio"]
    end

    subgraph L2["Layer 2: Orchestration & Fast CPU ML ($0 Primary: HF Spaces 16GB CPU | Fallback: Render 512MB API-Embed Mode)"]
        API["FastAPI Stateless Gateway & JWT Auth Verifier"]
        CPUML["Fast CPU ML Engine (<50ms on HF Spaces 16GB):<br/>bge-small-en-v1.5 (384d) + MiniLM Cross-Encoder<br/>BKT + FSRS-6 + LightGBM/XGBoost + TreeSHAP"]
        ROUTER["Swappable Heavy AI Router<br/>(AI_PROVIDER = api | custom_finetuned + 3s Circuit Breaker)"]
    end

    subgraph L3["Layer 3: Multi-Tenant Data, Auth & Storage ($0 Supabase Free Tier)"]
        AUTH["Supabase Auth<br/>(Email/Password + Google OAuth)"]
        PG["PostgreSQL 15+ Shared Student Brain (14 RLS Tables)<br/>pgvector halfvec(384) HNSW + tsvector GIN FTS"]
        STORE["Private Storage Bucket: lecture-assets<br/>Raw PDFs (<=20MB) + Cropped WebP Figures Only"]
    end

    subgraph L4["Layer 4: Swappable Heavy AI Compute ($0 Free APIs + On-Demand Kaggle/Colab)"]
        CLOUDAPI["Free-Tier Cloud AI APIs<br/>(Gemini API / Groq / OpenRouter)"]
        GPUWORK["On-Demand Kaggle (30h/wk) / Colab GPU Worker Tunnel<br/>Custom QLoRA Fine-Tuned Vision & Quiz Adapters"]
    end

    UI1 <-->|"HTTPS / JWT"| AUTH
    UI1 <-->|"REST JSON"| API
    UI2 <-->|"REST JSON"| API
    UI2 <-->|"Signed URLs (pdf.js & WebP)"| STORE
    API <--> CPUML
    API <-->|"User-Scoped RLS Queries"| PG
    API <-->|"Asset Upload & Cascade Cleanup"| STORE
    API --> ROUTER
    ROUTER -->|"Primary in api mode /<br/>Auto-Fallback if tunnel offline"| CLOUDAPI
    ROUTER -->|"Primary in custom_finetuned mode"| GPUWORK
```

1. **Layer 1 — Frontend & Client-Side Rendering (`$0` Vercel or Cloudflare Pages):** React 18 + TypeScript + Vite + Tailwind CSS single-page application. Renders uploaded PDFs directly in the browser via `pdf.js` using short-lived Supabase signed URLs, completely eliminating server-side full-page PNG generation and bandwidth bloat.
2. **Layer 2 — Stateless API & Fast CPU ML Engine (`$0` Primary: Hugging Face Spaces Free CPU [16 GB RAM, 2 vCPU]; Fallback: Render Free Tier [512 MB RAM]):** **Hugging Face Spaces Free CPU (16 GB RAM, 2 vCPU)** serves as the **primary host**, running the FastAPI gateway alongside in-memory CPU ML inference (`BAAI/bge-small-en-v1.5` 384-d embeddings, `cross-encoder/ms-marco-MiniLM-L-6-v2` reranking, FSRS-6, BKT, and LightGBM + TreeSHAP in `<50 ms`). **Render Free Tier (512 MB RAM)** is designated strictly as a **lightweight fallback host** operating with externalized embedding and reranking APIs (keeping container RSS `<450 MB` in alignment with `NFR-3`).
3. **Layer 3 — All-in-One Auth, Relational/Vector DB & Object Storage (`$0` Supabase Free Tier):** Manages Email/Password + Google OAuth authentication, stores all 14 multi-tenant tables in PostgreSQL with `pgvector` `halfvec(384)` HNSW and native `tsvector` GIN full-text search, enforces `auth.uid() = user_id` Row-Level Security on every table, and hosts raw PDFs plus cropped WebP diagrams inside the private `lecture-assets` Storage bucket.
4. **Layer 4 — Swappable Heavy AI Layer (`AI_PROVIDER=api | custom_finetuned`):** Decouples heavy VLM/LLM inference behind a unified internal provider interface:
   - **`AI_PROVIDER=api` (Everyday Multi-User Mode):** Routes Vision extraction, RAG synthesis, Global Coach reasoning, and Studio generation to free-tier cloud endpoints (Google Gemini API free tier, Groq, or OpenRouter free models).
   - **`AI_PROVIDER=custom_finetuned` (Research & Defense Evaluation Mode):** Connects via HTTPS tunnel to an on-demand GPU worker running on **Kaggle Notebooks (30 hr/week free T4/P100 GPUs)** or **Google Colab** serving our custom QLoRA fine-tuned Vision and Quiz adapters. *(Note: Hugging Face ZeroGPU requires a paid PRO subscription and is strictly excluded from our `$0` architecture.)*

### 6.3 `$0` Free-Tier Engineering Guardrails

To guarantee reliable operation within strict free-tier quotas across multi-user evaluation and thesis defense demos, six hard architectural guardrails are enforced:

| Free-Tier Constraint | Hard Quota / Behavior | Concrete Architectural Guardrail in SmartStudy Cloud | Capacity & Headroom Math |
| :--- | :--- | :--- | :--- |
| **Supabase PostgreSQL Database Size** | **500 MB** max database size | 1. Store 384-d embeddings as `halfvec(384)` (16-bit float = **768 B/vector**) instead of `vector(1536)` float32 (6,144 B/vector — **8x memory reduction**).<br/>2. Compress old chat turns into `chat_sessions.rolling_summary`.<br/>3. Enforce `ON DELETE CASCADE` across all child entities. | ~2.2 KB/chunk (text + `tsvector` + `halfvec(384)` + HNSW/GIN overhead) supports **>150,000 chunks (~3,500+ full 40-slide lectures)** in <350 MB, leaving >150 MB for telemetry logs. |
| **Supabase Private Storage (`lecture-assets`)** | **1 GB** max object storage | 1. Enforce **20 MB max PDF upload** (`file_size_bytes <= 20971520`).<br/>2. **Zero server-side slide PNGs**—browser renders pages via `pdf.js`.<br/>3. Filter repeating university logos (by PDF `xref` + normalized bounding-box signature) and encode only genuine diagrams as **WebP (`q=80`, ~35 KB/crop)**.<br/>4. Mandatory backend Storage cleanup when deleting lectures/notebooks. | Average 4 MB PDF + 12 WebP figures (~0.42 MB) = **~4.42 MB/lecture**, supporting **~220+ full STEM lectures** concurrently within 1 GB. |
| **Backend Free-Tier Cold Starts** | Sleep after idle window (HF Spaces ~48 hr / Render ~15 min) | 1. Frontend fires an immediate non-blocking `GET /api/v1/health` wake-up probe on initial app mount (even before login completes).<br/>2. Displays an honest, non-intrusive **"Waking up cloud AI engine (~10–25s on idle cold start)..."** status banner if latency exceeds 1.5s.<br/>3. Lazy-loads CPU ONNX/quantized models with cached weights inside container image. | Warm requests respond in **<150 ms**; idle cold starts recover transparently during login without silent UI freezes or failed fetches. |
| **On-Demand Kaggle / Colab GPU Worker Availability** | Ephemeral sessions (max 9–12 hr session, 30 hr/wk quota) | 1. FastAPI AI Router wraps `custom_finetuned` tunnel calls in a **3-second health/connect circuit breaker**.<br/>2. If the GPU tunnel is offline, timed out, or returns HTTP 5xx, the router **automatically falls back to `AI_PROVIDER=api`** for that request and logs `"fallback_triggered": true`. | **0% user-facing downtime** when Kaggle/Colab notebooks are stopped outside scheduled live fine-tuned demos or benchmarks. |
| **Free Cloud AI API Rate Limits (`HTTP 429`)** | Burst RPM/TPM throttling during multi-figure `C1` ingestion | Sequential/throttled VLM figure batching with exponential backoff + jitter and automatic provider rotation across free-tier pools (`Gemini` $\rightarrow$ `Groq` $\rightarrow$ `OpenRouter`). | Prevents mid-lecture `C1` ingestion failures on figure-dense STEM slide decks without manual retries. |
| **Supabase 7-Day Inactivity Auto-Pause** | Free-tier Supabase projects pause after 7 days of zero DB traffic | Operational pre-demo and pre-sprint readiness verification via `GET /api/v1/health` (probing DB liveness so any paused instance is resumed ahead of scheduled testing or defense demos). | Eliminates surprise database pause errors during live evaluations, usability sessions, and thesis defense. |

---

## 7. Software Process Model

### 7.1 Agile Iterative Model with 2-Week Sprints
SmartStudy Cloud adopts an **Agile Iterative & Incremental Process Model** structured around **2-week sprints** across two coordinated engineering pods (**4 AI/ML Engineers** and **5 Web/Backend/Cloud Engineers**). Pure Waterfall is unsuitable because multimodal PDF parsing heuristics, Cross-Encoder thresholds, and QLoRA/LightGBM hyperparameters require empirical benchmarking iterations; conversely, undisciplined ad-hoc coding causes severe integration bottlenecks in a 9-person team.

### 7.2 Spec-First "Vibe Coding" & Contract-Driven Workflow
To allow all 9 teammates to build, fine-tune, and test in parallel with zero blocking dependencies, every sprint follows a strict **5-Step Spec-First Lifecycle**:

1. **Step 1 — Specification & Schema Freeze (Pass 1 & Pass 2 Docs):** Before writing production code for any module, database tables (`02_SUPABASE_SCHEMA.sql`), JSON request/response payloads (`03_API_AND_AI_CONTRACTS.md`), and UML/DFD flows are reviewed and frozen in `docs/planning/`.
2. **Step 2 — Deterministic Mock Scaffolding:** The Backend Pod ships lightweight FastAPI routes returning schema-valid deterministic mock payloads for Contracts `C1`–`C5` within the first 48 hours of Phase 3. Frontend engineers immediately build complete React UI flows against live HTTP endpoints while AI engineers train models independently in Kaggle/Colab notebooks.
3. **Step 3 — Guarded AI-Assisted Implementation ("Spec-First Vibe Coding"):** Teammates use AI coding assistants strictly bounded by the frozen Markdown contracts, TypeScript interfaces, and Pydantic schemas—preventing field-name drift, scope creep, or cross-folder merge conflicts.
4. **Step 4 — Automated Contract & Isolation Gate:** Every Pull Request into protected `main` must pass Pydantic schema validation for `C1`–`C5`, TypeScript strict compilation (`tsc --noEmit`), and Supabase RLS user-isolation checks.
5. **Step 5 — Incremental Swap & Empirical Evaluation:** As each AI module (`C1` Vision, `C2` Hybrid RAG, `C3` Global Coach, `C4` Studio, `C5` Mastery Predictor) passes its quantitative benchmark target, it replaces its corresponding mock service behind the frozen contract with zero frontend refactoring.

---

## 8. Functional Requirements (`FR-1` through `FR-8`)

Every functional requirement is uniquely numbered and mapped to formal Use Cases (`UC-01` through `UC-16`, modeled visually in Pass 2 `docs/planning/diagrams/`).

### FR-1: Authentication, First-Login Onboarding & Living Student Profile (`UC-01`, `UC-02`)
- **FR-1.1:** The system shall authenticate users via Supabase Auth supporting both Email/Password credentials and Google OAuth 2.0 sign-in (`UC-01`).
- **FR-1.2:** Upon new user registration in `auth.users`, a database trigger (`handle_new_user`) shall automatically provision a default `user_profiles` record with `onboarding_completed = FALSE` (`UC-01`).
- **FR-1.3:** On first login (`onboarding_completed = FALSE`), the application shall guide the user through a 4-step Onboarding Wizard capturing `full_name`, `major`, `timezone`, `learning_style` (`visual`, `conceptual`, `example_driven`, `concise`), `explanation_depth` (`introductory`, `standard`, `rigorous`), `daily_study_minutes`, `preferred_difficulty`, and optional `custom_ai_notes`, marking `onboarding_completed = TRUE` upon submission (`UC-02`).
- **FR-1.4:** Users shall be able to inspect and manually edit any field in `user_profiles` at any time from their Profile Settings drawer (`UC-02`).

### FR-2: Multi-Course Notebook & Lecture Asset Management (`UC-03`, `UC-04`)
- **FR-2.1:** Authenticated users shall be able to create, update, and delete per-course `notebooks` specifying `title`, `course_code`, optional `exam_date`, `priority_weight`, and UI accent `color` (`UC-03`).
- **FR-2.2:** Users shall be able to upload PDF lecture files up to **20 MB** (`20,971,520 bytes`) per file into a selected notebook, storing the raw file in Supabase private Storage bucket `lecture-assets` under `{user_id}/{notebook_id}/{lecture_id}/source.pdf` (`UC-04`).
- **FR-2.3:** Users shall select an ingestion mode (`fast` text-first with deferred `+Vision` upgrade, or `full_vision` multimodal analysis) and monitor real-time per-lecture progress (`status`, `processed_pages`, `slides_count`, `pending_vision_pages`, `figure_count`, `stage_detail`) (`UC-04`).
- **FR-2.4:** When a user deletes a lecture or notebook, the backend shall delete all associated Storage objects (raw PDF and cropped WebP figures) from `lecture-assets` prior to or alongside cascading PostgreSQL deletion (`UC-03`, `UC-04`).

### FR-3: Overhauled Layout-Aware Vision & Document Ingestion Pipeline (`UC-05`, `UC-06`)
- **FR-3.1:** The ingestion pipeline (`C1`) shall parse uploaded PDFs using a layout-aware document engine preserving multi-column reading order, section headers, markdown tables, and mathematical LaTeX formulas (`UC-05`).
- **FR-3.2:** The pipeline shall detect and discard repeating university template logos, watermarks, and decorative header/footer banners using dual filtering: repeated PDF image object `xref` frequency and normalized bounding-box/aspect-ratio position signatures across slides (`UC-05`).
- **FR-3.3:** Non-trivial visual regions (diagrams, charts, architectures, scanned slides) shall be cropped at high resolution, encoded as compressed **WebP** images, uploaded to `lecture-assets`, and linked via `document_chunks.figure_storage_path` (`UC-05`).
- **FR-3.4:** For pages routed to VLM inspection (immediately in `full_vision` mode or on demand when clicking `+Vision` on a `fast`-indexed lecture), the swappable VLM (`api` or `custom_finetuned`) shall extract structured visual explanations, `concept_tags`, and inferred `topic_dependencies` (`prerequisite_topic_key` $\rightarrow$ `dependent_topic_key` with `confidence`) (`UC-06`).
- **FR-3.5:** Every extracted chunk shall be indexed in `document_chunks` with a `[Lecture N, Slide M]` `source_tag`, a 384-dimensional `halfvec(384)` embedding (`BAAI/bge-small-en-v1.5`), and a generated PostgreSQL `tsvector` column for hybrid retrieval (`UC-05`).

### FR-4: Smart Subject Hybrid RAG Tutor & Two-Layer Memory (`UC-07`, `UC-08`)
- **FR-4.1:** Within a Subject Workspace (`scope = 'subject'`), follow-up conversational queries containing pronouns or ellipsis shall be rewritten into standalone retrieval queries using recent turn context before executing search (`UC-07`).
- **FR-4.2:** The retrieval engine (`C2`) shall execute user- and notebook-scoped **Hybrid Search** combining `pgvector` cosine similarity (`halfvec_cosine_ops`) and PostgreSQL Full-Text Search (`ts_rank_cd` on `tsv`) via Reciprocal Rank Fusion (RRF), followed by Cross-Encoder reranking (`UC-07`).
- **FR-4.3:** An **Anti-Hallucination Gate** shall evaluate the top Cross-Encoder relevance score (`grounding_score`); if retrieved evidence falls below the configured grounding threshold, the tutor shall explicitly state that the uploaded course materials do not cover the query rather than fabricating an answer (`UC-07`).
- **FR-4.4:** Every grounded tutor response shall include structured `citations_json` mapping inline `[Lecture N, Slide M]` badges and cropped WebP figure thumbnails directly to jump actions in the client-side `pdf.js` Slide Viewer (`UC-07`).
- **FR-4.5:** Subject chat sessions shall maintain **Two-Layer Memory**: (a) verbatim recent turns plus an automatically compressed `rolling_summary` (`summary_up_to_msg_id`) for older turns, and (b) dynamic system-prompt injection of the user's `user_profiles`, subject weak topics from `topic_mastery`, and recent misconceptions (`error_context`) from `interaction_logs` (`UC-08`).

### FR-5: Unified Adaptive Study Studio — Bloom MCQs & FSRS-6 Flashcards (`UC-09`, `UC-10`)
- **FR-5.1:** Users shall generate practice assessments (`C4`) scoped either to specific lectures or to weak/high-priority topics, producing a single-pass grounded 4-option MCQ `quiz` and/or an FSRS-6 `flashcard_deck` (`UC-09`).
- **FR-5.2:** Every generated `quiz_question` shall carry an explicit `topic_key`, a `source_ref` (`[Lecture N, Slide M]`), a detailed `explanation`, plausible syllabus-grounded distractors, and a cognitive `bloom_level` (`recall`, `understanding`, or `application`) calibrated to the learner's mastery and `preferred_difficulty` (`UC-09`).
- **FR-5.3:** Upon quiz answer submission, the system shall record `user_selected_index`, per-question `response_time_ms`, `score_pct`, and write an `interaction_logs` entry containing `error_context` (capturing the chosen distractor misconception when incorrect) (`UC-09`).
- **FR-5.4:** Flashcard review sessions shall accept 4-point FSRS ratings (`Again=1`, `Hard=2`, `Good=3`, `Easy=4`), update `fsrs_state_json`, `stability`, `difficulty`, `reps`, `lapses`, and `due_at` via FSRS-6, and write a corresponding `interaction_logs` entry (`UC-10`).

### FR-6: Two-Tier Explainable Weak-Topic Predictor & Prerequisite Propagation (`UC-11`, `UC-12`)
- **FR-6.1:** After any new `interaction_logs` event, the Mastery Engine (`C5`) shall recompute `topic_mastery` for affected topics using a **Two-Tier Predictor**:
  - **Cold-Start Tier (`attempts_count < 5`):** Combines Bayesian Knowledge Tracing (`bkt_mastery`) with mean FSRS retrievability (`fsrs_avg_retrievability`) (`predictor_source = 'bkt_coldstart'`) (`UC-11`).
  - **Trained ML Tier (`attempts_count >= 5`):** Runs CPU inference on a trained Gradient Boosted Decision Tree model (LightGBM/XGBoost) over engineered behavioral features (rolling accuracy by Bloom level, normalized `response_time_ms` z-score, FSRS stability/lapses, time-since-practice, and prerequisite mastery) to output `ml_weakness_prob` (`predictor_source = 'ml_model'`) (`UC-11`).
  - **Smooth Handoff Blending (`attempts_count` 4–6):** Linearly interpolates `effective_mastery_pct` between the BKT/FSRS estimate and the LightGBM prediction across attempts `4–6` (paired with an explicit UI model-transition badge) so a student's displayed mastery percentage never jumps abruptly at `attempts_count = 5`.
- **FR-6.2:** Every topic prediction shall generate human-readable feature attributions stored in `shap_reasons_json` (e.g., *"High lapse rate on application-level questions (+24% risk)"*, *"11 days since last practice causing memory decay (+18% risk)"*) and classify `status` into `'unassessed'`, `'weak'`, `'building'`, or `'strong'` (`UC-11`).
- **FR-6.3:** Using `topic_dependencies`, when a `prerequisite_topic_key` is classified as `'weak'`, the engine shall propagate a weighted risk penalty (`confidence`-scaled) to dependent downstream topics' `priority_score` and surface foundational remediation first (`UC-12`).

### FR-7: Global AI Study Coach & Live Profile Action Execution (`UC-13`, `UC-14`)
- **FR-7.1:** On the Level-1 Global Dashboard (`scope = 'global'`), the **Global AI Study Coach** (`C3`) shall synthesize all user `notebooks`, `exam_date` countdowns, curriculum-wide `topic_mastery` rankings, `shap_reasons_json`, and recent `error_context` summaries to answer cross-subject planning questions and build daily minute-budgeted schedules (`UC-13`).
- **FR-7.2:** When a student expresses durable preference changes in natural language (e.g., *"I only have 45 minutes a day this week and prefer step-by-step visual analogies"*), the Coach shall execute validated structured profile mutations updating `user_profiles` and record the applied mutation in `chat_messages.actions_json` (`UC-14`).
- **FR-7.3:** Coach responses shall emit clickable action cards in `actions_json` (e.g., `open_notebook`, `generate_targeted_quiz`, `start_due_flashcards`) linking directly into the target Subject Workspace and pre-selected weak topic (`UC-13`).

### FR-8: Event-Driven Curriculum Triage & Deduplicated Notification Engine (`UC-15`, `UC-16`)
- **FR-8.1:** On deterministic lifecycle events (**user login**, **quiz submission**, and **flashcard review completion**), the backend shall evaluate curriculum triage rules without requiring paid background cron infrastructure (`UC-15`).
- **FR-8.2:** The triage engine shall generate prioritized alerts across four categories: `exam_danger` (exam within $\le 7$ days with weak high-priority topics), `memory_decay` (FSRS retrievability drop or overdue cards cluster), `curriculum_imbalance` (neglected course relative to exam weight/date), and `milestone` (topic promoted from `'weak'` to `'strong'`) (`UC-15`).
- **FR-8.3:** Every alert shall carry a deterministic `dedupe_key` (e.g., `exam_danger:{notebook_id}:{topic_key}:{iso_week}`) enforced by `UNIQUE(user_id, dedupe_key)` so repeated logins or reviews never spam duplicate unread notifications (`UC-15`).
- **FR-8.4:** Users shall view unread badge counts, filter notifications by severity, click `action_url` deep links to jump directly into remediation, and mark notifications as read (`UC-16`).

---

## 9. Non-Functional Requirements (`NFR-1` through `NFR-7`)

| ID | Category | Measurable Specification & Target Threshold | Verification Mechanism |
| :--- | :--- | :--- | :--- |
| **NFR-1** | **Performance & Latency** | • CPU ML Mastery + TreeSHAP inference (`C5`): **< 50 ms (p95)** per topic batch.<br/>• User-scoped Hybrid Search (`halfvec` + FTS) + Cross-Encoder reranking: **< 600 ms (p95)**.<br/>• Grounded RAG / Coach response (`C2`/`C3` in `api` mode): **< 4.0 s (p95)** end-to-end.<br/>• Client-side `pdf.js` slide page navigation & citation jump: **< 150 ms**. | FastAPI middleware timing headers (`X-Process-Time-Ms`) and automated load/latency benchmark scripts. |
| **NFR-2** | **Multi-Tenant Security & Privacy** | • **100% Row-Level Security (RLS)** enabled across all 14 PostgreSQL tables enforcing `auth.uid() = user_id`.<br/>• Private `lecture-assets` bucket accessible strictly via user-scoped RLS policies or short-lived signed URLs ($\le 3600\text{ s}$).<br/>• Zero AI API keys or service-role secrets exposed in client bundle (`VITE_*` limited to public Supabase URL & anon key). | Automated two-user cross-tenant access test suite attempting unauthorized UUID reads/writes across all endpoints. |
| **NFR-3** | **Free-Tier Quota & `$0` Cost Ceiling** | • Monthly cloud infrastructure spend: **`$0.00/month`** across hosting, DB, auth, storage, and AI layers.<br/>• Database footprint per 1,000 indexed slides: **< 3.5 MB** via `halfvec(384)`.<br/>• Peak FastAPI container memory usage: **< 10 GB** (comfortably within 16 GB HF Spaces CPU limit, or lightweight profile < 450 MB when deployed on Render Free Tier via externalized embedding API mode). | Supabase quota telemetry dashboard + container RSS memory profiling during concurrent ingestion & RAG. |
| **NFR-4** | **Reliability & Graceful AI Fallback** | • Automatic circuit-breaker fallback from `custom_finetuned` GPU worker tunnel to `api` mode within **$\le 3.0\text{ s}$** upon connection error, timeout, or HTTP 5xx, achieving **$\ge 99.5\%$** logical request completion independent of Kaggle/Colab session uptime.<br/>• Idempotent notification insertion guaranteeing **0 duplicate alerts** per `dedupe_key`. | Chaos test shutting down the Kaggle/Colab tunnel mid-session during live RAG and Quiz requests. |
| **NFR-5** | **AI Grounding & Explainability** | • Unsupported factual claim rate in Subject RAG Tutor: **< 5%** on closed-syllabus evaluation benchmarks (enforced by Cross-Encoder Anti-Hallucination Gate).<br/>• **100%** of `'weak'` and `'building'` topic predictions accompanied by at least top-3 structured human-readable SHAP factors. | Human + LLM-as-a-Judge faithfulness rubric audit and contract schema assertion on `shap_reasons_json`. |
| **NFR-6** | **Modularity & Model Agnosticism** | • Switching `AI_PROVIDER` between `api` (Gemini / Groq / OpenRouter) and `custom_finetuned` (QLoRA GPU tunnel) shall require **zero frontend changes** and **zero database migrations**, configured solely via environment variables. | Automated contract test running identical `C1`–`C4` test payloads against Mock, API, and Custom Tunnel adapters. |
| **NFR-7** | **Usability & HCI Responsiveness** | • First-time user registration + 4-step onboarding completion: **< 90 seconds**.<br/>• Free-tier backend wake-up feedback banner displayed automatically if initial `GET /api/v1/health` exceeds **1.5 seconds**.<br/>• Desktop-first 3-column workspace (`1280px+`) with responsive collapsible drawers on tablets/laptops (`768px–1279px`) and WCAG 2.1 AA text contrast ($\ge 4.5:1$). | Timed usability walkthrough with 10+ university students outside the development team. |

---

## 10. Verified Seed References (IEEE Style)

> **Editorial Integrity Note:** Only verified foundational references underpinning SmartStudy Cloud's retrieval, embedding, fine-tuning, spaced-repetition, knowledge-tracing, and explainable-ML modules are included below.

[1] P. Lewis, E. Perez, A. Piktus, F. Petroni, V. Karpukhin, N. Goyal, H. Küttler, M. Lewis, W.-t. Yih, T. Rocktäschel, S. Riedel, and D. Kiela, "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 33, pp. 9459–9474, 2020.

[2] S. Robertson and H. Zaragoza, "The probabilistic relevance framework: BM25 and beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009.

[3] S. Xiao, Z. Liu, P. Zhang, and N. Muennighoff, "C-Pack: Packaged resources to advance general Chinese embedding," *arXiv preprint arXiv:2309.07597*, 2023.

[4] J. Johnson, M. Douze, and H. Jégou, "Billion-scale similarity search with GPUs," *IEEE Transactions on Big Data*, vol. 7, no. 3, pp. 535–547, 2021 (early access 2019).

[5] R. Nogueira and K. Cho, "Passage re-ranking with BERT," *arXiv preprint arXiv:1901.04085*, 2019.

[6] E. J. Hu, Y. Shen, P. Wallis, Z. Allen-Zhu, Y. Li, S. Wang, L. Wang, and W. Chen, "LoRA: Low-rank adaptation of large language models," in *Proc. International Conference on Learning Representations (ICLR)*, 2022 (preprint *arXiv:2106.09685*, 2021).

[7] A. T. Corbett and J. R. Anderson, "Knowledge tracing: Modeling the acquisition of procedural knowledge," *User Modeling and User-Adapted Interaction*, vol. 4, no. 4, pp. 253–278, 1994.

[8] C. Piech, J. Bassen, J. Huang, S. Ganguli, M. Sahami, L. J. Guibas, and J. Sohl-Dickstein, "Deep knowledge tracing," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 28, pp. 505–513, 2015.

[9] J. Ye, J. Su, and Y. Cao, "A stochastic shortest path algorithm for optimizing spaced repetition scheduling," in *Proc. 28th ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD)*, pp. 4381–4390, 2022.

[10] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 30, pp. 4765–4774, 2017.

[11] G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye, and T.-Y. Liu, "LightGBM: A highly efficient gradient boosting decision tree," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 30, pp. 3146–3154, 2017.

[12] Y. Choi, Y. Lee, D. Shin, J. Cho, S. Park, S. Lee, J. Baek, C. Bae, B. Kim, and J. Heo, "EdNet: A large-scale hierarchical dataset in education," in *Proc. Artificial Intelligence in Education (AIED)*, Cham, Switzerland: Springer, 2020 (preprint *arXiv:1912.03072*).

[13] M. Feng, N. Heffernan, and K. Koedinger, "Addressing the assessment challenge with an online system that tutors as it assesses," *User Modeling and User-Adapted Interaction*, vol. 19, no. 3, pp. 243–266, 2009.
