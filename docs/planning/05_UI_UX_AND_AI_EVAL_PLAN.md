# SmartStudy Cloud AI Platform — UI/UX Design Plan, AI/ML Evaluation Blueprint, Presentation Map & Preliminary Results

**Document ID:** `SS-PLAN-05`  
**Version:** `1.0 (Pass 1 — Presentation Section 11, Section 12 Preliminary Results & Master Cross-Reference)`  
**Stack Context:** React 18 + TypeScript + Vite + Tailwind CSS (`$0` Vercel/Cloudflare Pages) • Client-Side `pdf.js` • Kaggle 30 hr/wk Free GPU Training  

---

## 1. UI/UX Design Plan (Presentation Section 11)

### 1.1 Human-Computer Interaction (HCI) Design Principles
SmartStudy Cloud's interface is engineered around five cognitive ergonomics and systems transparency rules:

1. **Zero Split-Attention Ergonomics (Sweller's Cognitive Load Theory):** In the Level-2 Subject Workspace, the viewport locks to `100vh` with three independently scrollable panels so students read AI explanations, click `[Lecture 4, Slide 7]` or figure citations, and inspect the exact slide via client-side `pdf.js` side-by-side without browser tab switching.
2. **Honest Free-Tier System Status (Nielsen's Heuristic #1):** Rather than hiding `$0` cloud constraints behind frozen spinners, the UI surfaces three transparent status indicators:
   - **Cold-Start Wake-Up Banner:** Fired immediately on app load via `GET /api/v1/health`; if the free-tier FastAPI container takes $>1.5\text{ s}$ to respond after idle sleep, a calm top banner reads: *"Waking up SmartStudy Cloud AI Engine (~15s after idle period) — your workspace will sync automatically."*
   - **AI Compute Mode Pill:** Displays `Cloud API Mode` or `Custom Fine-Tuned GPU Mode` (and gracefully notes `Auto-Fallback to Cloud API` if the Kaggle/Colab tunnel goes offline).
   - **Granular Slide Progress:** Live per-lecture counters (`18/28 slides • 4 WebP figures • +Vision (6) available`).
3. **Progressive Explainability (XAI without Clutter):** Mastery cards display clean color-coded status pills (`Unassessed`, `Weak`, `Building`, `Strong`) at a glance and expand on click to reveal top-3 human-readable **SHAP attribution bars** and prerequisite bottlenecks.
4. **Student Agency & Deferred Compute (`Fast` $\rightarrow$ `+Vision`):** Students studying under tight pre-exam deadlines can index text in seconds using `⚡ Fast` mode and selectively trigger `+Vision` VLM diagram analysis on complex lectures without blocking chat or quiz practice.
5. **Accessibility & Visual Hierarchy:** Enforces WCAG 2.1 AA contrast ratios ($\ge 4.5:1$), semantic keyboard navigation (`1–4` keys for MCQs and FSRS ratings, `Ctrl+Wheel` slide zoom), and responsive collapsible drawers for `<1280px` laptop screens.

---

### 1.2 Screen 1 — Authentication & First-Login Onboarding Quiz

```text
+-----------------------------------------------------------------------------------+
| [i] Waking up Cloud AI Engine (~12s cold start)... Ready! [Green Dot: API Active] |
+-----------------------------------------+-----------------------------------------+
|  SmartStudy Cloud AI                    |  Step 2 of 4: How Do You Learn Best?    |
|  Your Personalized AI Learning OS       |  [=====>..........] 50%                 |
|                                         |                                         |
|  • Grounded Slide & Diagram RAG         |  Learning Style:                        |
|  • Bloom MCQs + FSRS-6 Spaced Recall    |  (o) Visual (Diagrams & Concrete Maps)  |
|  • SHAP Weak-Topic & Exam Triage        |  ( ) Conceptual (Intuition & Theory)    |
|                                         |  ( ) Example-Driven   ( ) Concise       |
|  [Sign In with Google OAuth]            |                                         |
|  — or Email / Password —                |  Explanation Depth:                     |
|                                         |  [Introductory] [Standard*] [Rigorous]  |
|                                         |                                         |
|                                         |             [Back]   [Continue ->]      |
+-----------------------------------------+-----------------------------------------+
```

| Sub-Component | Backing Data / Endpoint | Functional & UX Behavior |
| :--- | :--- | :--- |
| **Pre-Auth Health Wake-Up Hook** | `GET /api/v1/health` | Fires asynchronously on page mount so an idle free-tier backend wakes up *while* the user enters credentials. |
| **Supabase Auth Card** | Supabase Auth SDK | Supports Email/Password signup/login + 1-click **Google OAuth**; `handle_new_user()` trigger creates default `user_profiles` row. |
| **4-Step Onboarding Wizard** | `PATCH /api/v1/profile` (`user_profiles`) | Triggered automatically when `onboarding_completed = false`. Captures: **(1)** `full_name`, `major`, auto-detected `timezone`; **(2)** `learning_style` & `explanation_depth`; **(3)** `daily_study_minutes` slider (15–240 min) & `preferred_difficulty`; **(4)** `custom_ai_notes`. Completes in **<90 seconds** (includes *"Use Recommended Defaults"* skip shortcut). |

---

### 1.3 Screen 2 — Level-1 Personalized Global Student Dashboard

```text
+-----------------------------------------------------------------------------------+
| SmartStudy OS   [Profile: Visual • 45m/day]          [Bell: 2 Unread] [AI Coach]  |
+----------------------------------------------------+------------------------------+
| PROACTIVE TRIAGE ALERTS (Deduplicated)             | GLOBAL AI STUDY COACH (C3)   |
| [CRITICAL • EXAM DANGER] CSE482 Exam in 4 Days!    | "I have 45m tonight—plan it" |
| Receptive Field Math is at 21.6% & blocks Dilated  |                              |
| Convolutions.            [Start Recovery Quiz ->]  | Coach: Updated budget -> 45m |
+----------------------------------------------------+ [Chip: Profile Updated]      |
| MY CURRICULUM NOTEBOOKS            [+ New Course]  | 1. 0-15m: 14 Due Cards       |
| +-----------------------+ +----------------------+ | 2. 15-30m: Lec 4 Slide 7     |
| | CSE482 Deep Learning  | | CSE351 Operating Sys | | 3. 30-45m: 5-Q App Quiz      |
| | Exam: 4d  Mastery:58% | | Exam: 26d Mastery:76%| |                              |
| | 14 Due Cards • 2 Weak | | 5 Due Cards • 0 Weak | | [Btn: Review 14 CSE482 Cards]|
| +-----------------------+ +----------------------+ | [Btn: Start 5-Q Recovery]    |
+----------------------------------------------------+------------------------------+
```

| Sub-Component | Backing Data / Contract | Functional & Honest Empty-State Behavior |
| :--- | :--- | :--- |
| **Top Status & Profile Bar** | `user_profiles`, `/api/v1/ai/provider-status` | Shows active personalization summary (`Visual • 45m/day`), AI provider status badge, unread notification bell, and quick-edit Profile Settings drawer. |
| **Proactive Notification Center** | `notifications`, `C5` (`dedupe_key`) | Displays severity-sorted cards (`exam_danger`, `memory_decay`, `curriculum_imbalance`, `milestone`) with 1-click `action_url` jump. **Empty State:** *"No urgent exam dangers or memory decay spikes right now — your schedule is balanced."* |
| **Curriculum Notebook Grid** | `notebooks`, `topic_mastery`, `flashcards` | Responsive course cards with accent color strip, exam countdown pill, effective mastery ring, due FSRS count, and top weak topic. **Empty State:** First-time welcome card with 1-click *"Create Your First Course Workspace"* modal. |
| **Global AI Study Coach Drawer** | `chat_sessions (scope='global')`, `C3` | Cross-subject conversational planner reading all courses, SHAP reasons, and exam dates. Renders confirmation chips when mutating `user_profiles` and clickable action cards jumping straight into target courses. |

---

### 1.4 Screen 3 — Level-2 Locked 3-Column Subject Workspace

```text
+-----------------------------------------------------------------------------------+
| <- Dashboard | CSE482: Deep Learning (Exam: 4d) | [Provider: Custom QLoRA Active] |
+----------------------+-----------------------------------+------------------------+
| COL 1: SOURCES       | COL 2: TUTOR CHAT | PDF.JS VIEWER | COL 3: STUDY STUDIO    |
| [+ Upload PDF <=20M] | [Tab: AI Tutor*] [Tab: Slide PDF] | [Quiz] [Flashcards(14)]|
| Mode: [Fast] [Vision]|                                   |                        |
|                      | Q: Why still 9 weights at 5x5?    | Scope: [Weak Topic v]  |
| Lec 1: Intro (Ready) | A: Gaps are fixed zeros (d=2)...  | Receptive Field Math   |
| 22/22 slides • 3 fig | [Cite: Lec 4, Slide 7] [G: 0.91]  | Bloom: 1R • 2U • 2App  |
|                      | +-------------------------------+ | [Generate Practice]    |
| Lec 4: CNNs (Ready)  | | [WebP Diagram Crop Preview]   | | ---------------------- |
| 28/28 slides • 6 fig | | Click to open Slide 7 in PDF  | | Q1 [Application]:      |
|                      | +-------------------------------+ | Input W=32, k=3, d=2...|
| Lec 5: RNNs (Fast)   |                                   | (o) 32  ( ) 34         |
| 30/30 text           | [Ask follow-up or "Slide 7"... ]  | ( ) 30  ( ) 28         |
| [+Vision (8 slides)] |                                   | [Submit & Log Time]    |
+----------------------+-----------------------------------+------------------------+
```

| Column & Component | Backing Data / Contract | Functional & Honest Empty-State Behavior |
| :--- | :--- | :--- |
| **Column 1: Sources & Ingestion Queue** | `lectures`, Storage `lecture-assets`, `C1` | Drag-and-drop PDF uploader enforcing client-side **$\le 20\text{ MB}$** check before upload; `Fast` vs. `Full Vision` selector; live progress bars; **`+Vision (N)`** upgrade trigger; delete confirmation modal noting Storage cleanup. **Empty State:** *"Upload your first lecture PDF ($\le 20\text{ MB}$) to unlock grounded tutoring and adaptive practice."* |
| **Column 2A: Grounded Subject RAG Tutor** | `chat_sessions (scope='subject')`, `C2` | Streaming/markdown LaTeX chat with `grounding_score` badge, inline `[Lecture N, Slide M]` buttons, cropped WebP diagram cards (with zoom lightbox), and **Anti-Hallucination Gate banner** when queries fall outside uploaded slides. |
| **Column 2B: Client-Side `pdf.js` Slide Viewer** | Signed PDF URL (`/signed-url`) | Renders PDF pages directly in-browser via `pdf.js` (Linear Scroll or Single-Slide mode, `50%–300%` zoom, Expand Center toggle). Clicking any citation in Chat or Studio scrolls smoothly to that exact page in **<150 ms**. |
| **Column 3: Unified Adaptive Study Studio** | `quizzes`, `flashcards`, `interaction_logs`, `C4`, `C5` | Single-pass generator targeting lectures or weak topics. **MCQ Runner** tracks per-item `response_time_ms`, grades answers, highlights misconceptions, and links to source slides. **FSRS-6 Reviewer** captures `Again / Hard / Good / Easy` ratings with next-review intervals. |

---

### 1.5 Screen 4 — Explainable Mastery & Curriculum Analytics View

| Sub-Component | Backing Data / Contract | Functional & Honest Empty-State Behavior |
| :--- | :--- | :--- |
| **Two-Tier Topic Triage Table** | `topic_mastery` (`C5`) | Ranks topics by `priority_score` (`0–100`), displaying `status` pill, `effective_mastery_pct`, FSRS retrievability %, and an explicit **Model Transparency Badge**: `Cold-Start BKT (3/5 attempts)` or `Trained ML Predictor (LightGBM)`. |
| **SHAP Explainability Drawer** | `topic_mastery.shap_reasons_json` | Visualizes top-3 positive/negative feature attributions as horizontal bars in plain academic English (e.g., *"+24% Risk: 25% accuracy on Application-level problems"*) paired with a 1-click **"Fix This Topic Now"** Studio launcher. |
| **Prerequisite Risk DAG & Bloom Radar** | `topic_dependencies`, `interaction_logs` | Interactive node-link graph highlighting `'weak'` foundational topics propagating risk arrows to dependent topics, alongside a 3-axis Bloom accuracy breakdown (`Recall`, `Understanding`, `Application`) and 14-day FSRS due forecast. **Empty State:** *"Topics are discovered automatically during lecture ingestion. Complete 1 quiz to initialize BKT mastery and 5 attempts per topic to unlock full LightGBM + SHAP diagnostics."* |

---

## 2. AI/ML Fine-Tuning & Quantitative Evaluation Blueprint (Presentation Sections 3 & 5)

### 2.1 Methodological Rigor & Zero-Leakage Protocol
All machine learning and retrieval experiments enforce four scientific controls before reporting results in our thesis book:
1. **Strict Split-Before-Preprocessing Rule:** Datasets are partitioned into fixed **Train / Validation / Held-Out Test** splits *prior* to fitting any feature scalers, imputers, thresholds, or vocabulary statistics. For Knowledge Tracing (`C5`), splits are strictly **grouped by `student_id` and ordered chronologically** to prevent student or temporal leakage.
2. **Explicit Missing-Value & Cold-Start Handling:** Missing behavioral features (e.g., `fsrs_avg_retrievability` when a student has taken quizzes but reviewed zero flashcards) are analyzed by frequency, preserved with explicit missingness indicator flags where informative, or handled natively via LightGBM split rules and the `<5` attempt BKT cold-start tier.
3. **Statistical Significance & Calibration:** Key classification and retrieval metrics report **95% bootstrap confidence intervals** ($B = 1,000$ resamples), confusion matrices, calibration curves (Brier score / ECE), and slice-based error analysis (by Bloom level, slide visual density, and attempt count bucket).
4. **`$0` Reproducible Compute Budget:** All QLoRA fine-tuning and GBDT/LSTM training scripts run within **Kaggle Notebooks (30 hr/week free T4x2 / P100 GPUs)** or **Google Colab Free Tier**, exporting lightweight adapters to Hugging Face Hub and CPU-ready LightGBM models (`<50 ms` inference).

---

### 2.2 Baseline vs. Fine-Tuned / Upgraded Experiment Matrix (All 4 AI Modules)

| AI Module | Evaluation Dataset(s) | Baselines Compared | Proposed / Fine-Tuned Candidates | Quantitative Metrics & Target Acceptance Thresholds |
| :--- | :--- | :--- | :--- | :--- |
| **1. Vision & Document Pipeline (`C1`)** | • **University STEM Slide Benchmark Pack** (200+ manually annotated slides: multi-column CS, Math LaTeX, tables, diagrams, repeating university logos)<br/>• **AI2D + ChartQA + DocVQA** academic subsets (training) | • **B0:** Raw PyMuPDF text<br/>• **B1 (`v0.1`):** `pymupdf4llm` + `xref`-only logo filter + unadapted `Qwen3-VL-2B` | • **P1:** Benchmarked Layout Parser (**Docling vs. Marker vs. PyMuPDF**) + Dual `xref` & position-signature logo filter + WebP cropper<br/>• **P2:** 4-bit **QLoRA Fine-Tuned VLM** (`r=16, alpha=32`) on academic diagrams & slide formulas | • Structural Text/Formula Fidelity (1 - CER / BLEU): **$\ge 90\%$**<br/>• Table Structure TEDS Score: **$\ge 0.88$**<br/>• Repeating Logo Suppression Recall: **$\ge 95\%$** ($\ge 98\%$ figure precision)<br/>• Concept-Tag & Prerequisite Edge F1: **$\ge 0.80$** |
| **2. Hybrid Subject RAG & Gate (`C2`)** | • **Multi-Turn University Course Q&A Benchmark** (300 annotated queries across 6 real courses: 220 answerable single/follow-up turns + 80 out-of-syllabus adversarial traps) | • **B0:** Lexical FTS only (`tsvector`)<br/>• **B1:** Dense vector only (`halfvec(384)`)<br/>• **B2:** Hybrid RRF without Query Rewriter or Reranker Gate | • **P1:** Conversational Query Rewriter + Hybrid RRF (`halfvec(384)` + `tsvector`) + `ms-marco-MiniLM-L-6-v2` Cross-Encoder Gate + Two-Layer Memory | • Retrieval **Recall@5**: **$\ge 0.85$** (`MRR@10` $\ge 0.78$)<br/>• Unsupported Factual Claim Rate: **$< 5.0\%$**<br/>• Out-of-Syllabus Trap Rejection F1: **$\ge 0.88$**<br/>• Slide Citation Exact-Match: **$\ge 90\%$**<br/>• p95 Retrieval + Rerank Latency: **$< 600\text{ ms}$** |
| **3. Adaptive Study Studio & Coach (`C3`, `C4`)** | • **SciQ + RACE + OpenBookQA** STEM subsets reformatted with Bloom tags (`recall`, `understanding`, `application`) & misconception distractors<br/>• **100 Multi-Course Coach Scenarios** | • **B0:** Zero-shot free cloud LLM prompt<br/>• **B1 (`v0.1`):** Base `Qwen3-VL-2B` single-pass prompt without Bloom calibration | • **P1:** 4-bit **QLoRA Fine-Tuned Quiz Model** (`Qwen2.5-7B-Instruct` / `Llama-3.1-8B` QLoRA) + semantic distractor similarity filter ($0.55\text{–}0.88$)<br/>• **P2:** Structured Coach Action & Profile Mutator (`C3`) | • Strict JSON Contract Validity: **$\ge 99.0\%$**<br/>• Syllabus Grounded Answerability: **$\ge 95.0\%$**<br/>• Blind Human Distractor Plausibility (1–5 scale): **$\ge 4.2 / 5.0$**<br/>• Bloom Level Agreement (Cohen's $\kappa$): **$\ge 0.75$**<br/>• Coach Profile Mutation & Deep-Action F1: **$\ge 0.92$** |
| **4. Two-Tier Weak-Topic Predictor (`C5`)** | • **EdNet (KT1 / KT3)** (Choi et al., 2020)<br/>• **ASSISTments 2009 / 2017** (Feng et al., 2009)<br/>*(Strict student-grouped chronological Train/Val/Test split)* | • **B0:** Majority / Rolling Accuracy heuristic<br/>• **B1 (`v0.1`):** Standalone BKT<br/>• **B2:** Logistic Regression<br/>• **B3:** **Deep Knowledge Tracing (DKT / LSTM)** (Piech et al., 2015) | • **P1:** **Two-Tier Hybrid Engine:** BKT + FSRS-6 cold start ($<5$ attempts) $\rightarrow$ **LightGBM / XGBoost** ($\ge 5$ attempts) with latency z-scores, Bloom error rates, FSRS lapses & **TreeSHAP** + prerequisite propagation | • Held-Out **ROC-AUC**: **$\ge 0.78$** (95% CI logged)<br/>• Weak-Class **PR-AUC** & **Macro F1** reported vs. DKT/LSTM<br/>• Calibration **Brier Score**: **$\le 0.18$**<br/>• CPU Inference + TreeSHAP Latency: **$< 50\text{ ms}$ (p95)**<br/>• Slice proof justifying $N=5$ cold-start handoff |

### 2.3 Why LightGBM + TreeSHAP Over Pure DKT/LSTM for Production Deployment
Benchmarking **LightGBM/XGBoost** directly against **Deep Knowledge Tracing (LSTM)** on EdNet and ASSISTments serves both academic rigor and `$0` cloud engineering:
1. **Superior Tabular Behavioral Fusion & Speed:** On engineered tabular educational features (FSRS stability/retrievability, response-time z-scores, Bloom-stratified error counts, and prerequisite graph risk), GBDTs match or outperform recurrent neural models while running in **5–20 ms on a 2-vCPU free-tier container** without PyTorch sequence-padding overhead.
2. **Exact Local Explainability:** `TreeSHAP` (Lundberg & Lee, 2017) computes exact, deterministic feature attributions in milliseconds—directly powering `topic_mastery.shap_reasons_json` so students see actionable study advice rather than an opaque neural probability.

---

## 3. Master 14-Section Graduation Presentation & Thesis Map (39 Slides)

Our team's presentation slides and thesis chapters pull directly from the 5 core planning documents in `docs/planning/` and the 19 rendered high-resolution figures in [`docs/figures/`](../figures/). The deck [`SmartStudy_Project1_Presentation.pptx`](../presentation/SmartStudy_Project1_Presentation.pptx) has **39 slides**: the title, team and agenda slides (1–3), the 14 sections below (4–38), and the official MUST `THANK YOU` slide (39).

| Sec # | Required Presentation Section | Slides | Primary Source File(s) in `docs/` | Exact Section / Content Reference | Status |
| :---: | :--- | :---: | :--- | :--- | :---: |
| **1** | **Introduction** | 4 | `01_SRS_AND_ARCHITECTURE.md` | **§1** (Academic motivation, STEM multimodal context, Two-Tier Personalized AI Learning OS value proposition) | **Complete** |
| **2** | **Problem Definition** | 5 | `01_SRS_AND_ARCHITECTURE.md` | **§2** (4 verifiable student problems `P1`–`P4`: slide blindness, hallucinations, static practice, course silos) | **Complete** |
| **3** | **Main Objectives** | 6 | `01_SRS_AND_ARCHITECTURE.md`<br/>`05_UI_UX_AND_AI_EVAL_PLAN.md` | **§3** (SMART objectives `O1`–`O5`) + **§2** (Quantitative AI/ML benchmark thresholds across `C1`–`C5`) | **Complete** |
| **4** | **Related Works** | 7–9 | `01_SRS_AND_ARCHITECTURE.md` | **§4** (`v0.1` Local $\rightarrow$ `$0` Cloud Pivot Post-Mortem) + **§5** (NotebookLM/ChatPDF/Anki/Quizlet/ChatGPT matrix & gap analysis) | **Complete** |
| **5** | **Proposed System** | 10–11 | `01_SRS_AND_ARCHITECTURE.md`<br/>[`docs/figures/00_proposed_system.png`](../figures/00_proposed_system.png)<br/>`03_API_AND_AI_CONTRACTS.md`<br/>`05_UI_UX_AND_AI_EVAL_PLAN.md` | **§6.1** (Level-1/Level-2 Shared Student Brain + [`00_proposed_system.png`](../figures/00_proposed_system.png)) + **§1–§2** (5 Interlocked AI Contracts `C1`–`C5`) + **§2** (AI Fine-Tuning & Eval Plan) | **Complete** |
| **6** | **System Architecture** | 12 | `01_SRS_AND_ARCHITECTURE.md`<br/>[`docs/figures/01_system_architecture.png`](../figures/01_system_architecture.png)<br/>`02_SUPABASE_SCHEMA.sql` | **§6.2–§6.3** (4-Layer `$0` Cloud Stack & 500MB/1GB/Cold-Start/3s-Fallback guardrails) + **14-Table PostgreSQL/`pgvector` RLS Schema** | **Complete** |
| **7** | **Software Process Model** | 13 | `01_SRS_AND_ARCHITECTURE.md`<br/>[`docs/figures/02_process_model.png`](../figures/02_process_model.png)<br/>`04_TEAM_WORKFLOW_AND_GANTT.md` | **§7** (Agile Iterative 2-Week Sprints + 5-Step Spec-First Vibe Coding workflow) + **§1–§2** (9-Person Pod Charter, PR rules & DoD) | **Complete** |
| **8** | **Functional Requirements** | 14 | `01_SRS_AND_ARCHITECTURE.md` | **§8** (`FR-1` through `FR-8` with numbered sub-requirements traceable to `UC-01`..`UC-16`) | **Complete** |
| **9** | **Non-Functional Requirements** | 15 | `01_SRS_AND_ARCHITECTURE.md` | **§9** (`NFR-1` through `NFR-7`: `<50ms` CPU ML, 100% RLS, `$0` quotas, `<=3s` auto-fallback, `<5%` hallucination rate) | **Complete** |
| **10** | **UML & Structured Analysis Diagrams** | 16–29 | [`docs/figures/03_use_case.png`](../figures/03_use_case.png) through [`docs/figures/10f_dfd_l1_mastery.png`](../figures/10f_dfd_l1_mastery.png) | **All 14 UML/ERD/DFD Figures:** [`03_use_case.png`](../figures/03_use_case.png), [`04a_sequence_tutor.png`](../figures/04a_sequence_tutor.png), [`04b_sequence_mastery.png`](../figures/04b_sequence_mastery.png), [`05_activity_diagram.png`](../figures/05_activity_diagram.png), [`06_class_diagram.png`](../figures/06_class_diagram.png), [`07_erd.png`](../figures/07_erd.png), [`08_context_diagram.png`](../figures/08_context_diagram.png), [`09_dfd_l0.png`](../figures/09_dfd_l0.png), [`10a_dfd_l1_auth.png`](../figures/10a_dfd_l1_auth.png), [`10b_dfd_l1_vision.png`](../figures/10b_dfd_l1_vision.png), [`10c_dfd_l1_rag.png`](../figures/10c_dfd_l1_rag.png), [`10d_dfd_l1_coach.png`](../figures/10d_dfd_l1_coach.png), [`10e_dfd_l1_studio.png`](../figures/10e_dfd_l1_studio.png), [`10f_dfd_l1_mastery.png`](../figures/10f_dfd_l1_mastery.png) | **Complete** |
| **11** | **UI/UX Design** | 30 | `05_UI_UX_AND_AI_EVAL_PLAN.md`<br/>[`docs/figures/12_ui_wireframes.png`](../figures/12_ui_wireframes.png) | **§1** (HCI principles, 4-Screen layout & component breakdown, [`12_ui_wireframes.png`](../figures/12_ui_wireframes.png), honest empty states, free-tier cold-start wake-up banner) | **Complete** |
| **12** | **Preliminary Results (`v0.1` Prototype)** | 31–36 | `05_UI_UX_AND_AI_EVAL_PLAN.md`<br/>`01_SRS_AND_ARCHITECTURE.md` | **§4** (how `v0.1` worked, 4 Q&A success cases, 2 failure cases with planned fixes, 2 quiz and 2 flashcard cases) + `01_SRS` **§4** (`v0.1` post-mortem) | **Screenshots and 7 sample cases pending** |
| **13** | **Gantt Chart** | 37 | `04_TEAM_WORKFLOW_AND_GANTT.md`<br/>[`docs/figures/11_gantt_chart.png`](../figures/11_gantt_chart.png) | **§3** (Master 6-Phase Schedule in Markdown Table, Mermaid `gantt`, and rendered [`11_gantt_chart.png`](../figures/11_gantt_chart.png)) | **Complete** |
| **14** | **References** | 38 | `01_SRS_AND_ARCHITECTURE.md` | **§10** (13 verified foundational IEEE references: Lewis, Robertson, Xiao, Johnson, Nogueira, Hu, Corbett, Piech, Ye, Lundberg, Ke, Choi, Feng) | **Complete** |

**Preliminary Results slides (Section 12):**

| Slide | Title | Cases Shown |
| :---: | :--- | :--- |
| **31** | Preliminary Results — v0.1 Prototype & Shift to Cloud | How `v0.1` worked, and 4 limitations with their Cloud v2.0 solutions |
| **32** | Preliminary Results — Q&A Success Cases (I: ML & Robotics) | Case 1 (Machine Learning), Case 2 (Robotics) |
| **33** | Preliminary Results — Q&A Success Cases (II: Compiler Design & OS) | Case 3 (Compiler Design), Case 4 (Operating Systems) |
| **34** | Preliminary Results — Q&A Failure Cases & Cloud Improvements | Failure 1 (Machine Learning), Failure 2 (Robotics) |
| **35** | Preliminary Results — Quiz Generation Cases (ML & Compiler Design) | Quiz 1 (Machine Learning), Quiz 2 (Compiler Design) |
| **36** | Preliminary Results — Flashcard Generation Cases (Robotics & OS) | Flashcard 1 (Robotics), Flashcard 2 (Operating Systems) |

---

## 4. Preliminary Results (`v0.1` Local Prototype & Transition to Cloud)

### 4.1 Evidence Status: What Is Recorded and What Is a Sample

The archived `v0.1` database holds one real course, **Machine Learning**. Every Robotics, Compiler Design and Operating Systems case below is a placeholder written by hand to fix the layout. **Run each sample question in `v0.1` and replace the text and screenshot before presenting it as a result.**

| Case | Course | Slide | Evidence |
| :--- | :--- | :---: | :--- |
| Q&A Success 1 | Machine Learning | 32 | **Recorded `v0.1` output** (shortened) |
| Q&A Success 2 | Robotics | 32 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |
| Q&A Success 3 | Compiler Design | 33 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |
| Q&A Success 4 | Operating Systems | 33 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |
| Q&A Failure 1 | Machine Learning | 34 | **Recorded `v0.1` output** (shortened) |
| Q&A Failure 2 | Robotics | 34 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |
| Quiz 1 | Machine Learning | 35 | **Recorded `v0.1` output** |
| Quiz 2 | Compiler Design | 35 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |
| Flashcard 1 | Robotics | 36 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |
| Flashcard 2 | Operating Systems | 36 | `[Editable Sample — Replace with Live v0.1 Output & Screenshot]` |

### 4.2 How `v0.1` Worked

`v0.1` was a desktop prototype that ran fully on one laptop: a React interface, a local FastAPI server, a SQLite database, and AI models running on the student's own GPU. Four parts worked well enough to keep in the cloud design:

1. **Three-column workspace:** lecture sources on the left, grounded chat and the slide viewer in the centre, and the study studio on the right. Clicking a citation opened the cited slide.
2. **Local hybrid retrieval:** FAISS vector search (70% weight) combined with BM25 keyword search (30%), then a Cross-Encoder reranker. Questions scoring below a relevance threshold of 0.20 were refused instead of guessed.
3. **Quiz and flashcard studio:** `Qwen3-VL-2B-Instruct`, the same model that read slide diagrams and answered questions, generated four-option questions and flashcards.
4. **Early mastery tracking:** Bayesian Knowledge Tracing estimated mastery per topic, and FSRS-6 set review dates.

**Recorded test data (Machine Learning course):** 8 lecture decks uploaded, of which 7 were processed (347 slides); 6 chat questions, of which 4 were answered and 2 refused by the relevance gate; 3 quizzes (15 questions, 10 of them distinct); 9 flashcards; and 5 tracked topics. This is a feasibility check on one course, not a benchmark. Quantitative evaluation follows the plan in Section 2.

> *[Insert Figure: v0.1 Prototype — Local Workspace Overview Screenshot]*

### 4.3 Why We Are Shifting to Cloud v2.0

| `v0.1` Limitation on Student Laptops | Effect on Students | Cloud v2.0 Solution |
| :--- | :--- | :--- |
| **GPU memory:** the vision model, embeddings and reranker shared one 4–8 GB laptop GPU | Memory spilled into system RAM and slowed diagram analysis by 4x–10x | AI models run as cloud services behind a swappable provider, so no student GPU is needed |
| **Setup friction:** CUDA, driver and PyTorch versions had to match each laptop | Students with thin laptops, Chromebooks or tablets were excluded | A web app that opens in any browser, with nothing to install |
| **Large downloads:** about 4.5 GB of models before the first question | Slow first use, especially on campus or metered Wi-Fi | Models are hosted once and shared by every student |
| **Single user:** data lived in one local SQLite file | No accounts, no sync between devices, and no view across courses | Multi-user PostgreSQL with row-level security, available on any device, and a shared learning profile across courses |

The full post-mortem is in [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) §4.

### 4.4 Q&A Success Cases

#### Case 1 — Machine Learning (recorded output)
- **Course & lecture:** Machine Learning, Lecture 4, Slide 6 (K-fold cross-validation)
- **Question:** "Explain the key concepts and any diagrams on Slide 6."
- **Model response (shortened):** "The process involves splitting the dataset into K equal parts (folds) … with each fold serving as the validation set once. The average error across all K folds is computed: CV(λ) = (1/K) Σ errorₖ. The optimal hyperparameter λ* is chosen as the one that minimizes this average error."
- **Citation:** Lecture 4, Slide 6
- **Why it is good:** the steps, the formula and the role of λ* all match the source slide.

> *[Insert Figure: v0.1 Prototype — ML Q&A Success Case Screenshot]*

#### Case 2 — Robotics
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`
- **Course & lecture:** Robotics, Forward Kinematics (Denavit–Hartenberg convention)
- **Question:** "What do the four DH parameters describe for each joint?"
- **Model response:** "They describe each link-to-link transform: link length a, link twist α, link offset d and joint angle θ. For a revolute joint θ is the variable; for a prismatic joint it is d. Multiplying the joint transforms in order gives the end-effector pose."
- **What a good answer needs:** all four parameters, and which one varies for each joint type.

> *[Insert Figure: v0.1 Prototype — Robotics Q&A Success Case Screenshot]*

#### Case 3 — Compiler Design
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`
- **Course & lecture:** Compiler Design, Lexical Analysis
- **Question:** "How does a scanner use regular expressions and automata?"
- **Model response:** "Each token pattern is written as a regular expression, converted to an NFA and then to an equivalent DFA. The scanner runs the DFA over the input and keeps the longest match. If two patterns match the same text, rule priority decides, so keywords are not read as identifiers."
- **What a good answer needs:** the full chain from regular expression to DFA, plus the longest-match rule.

> *[Insert Figure: v0.1 Prototype — Compiler Design Q&A Success Case Screenshot]*

#### Case 4 — Operating Systems
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`
- **Course & lecture:** Operating Systems, Deadlocks
- **Question:** "What four conditions must hold for a deadlock to occur?"
- **Model response:** "Mutual exclusion, hold and wait, no preemption, and circular wait must all hold at the same time. Breaking any one of them prevents deadlock. For example, making every process request resources in a fixed order removes circular wait."
- **What a good answer needs:** all four conditions, and the point that they must hold together.

> *[Insert Figure: v0.1 Prototype — Operating Systems Q&A Success Case Screenshot]*

### 4.5 Q&A Failure Cases and Planned Cloud v2.0 Fixes

#### Failure 1 — Machine Learning: invented diagram (recorded output)
- **Course & lecture:** Machine Learning, Lecture 1, Slide 6 (course prerequisites)
- **Question:** "Explain the key concepts and any diagrams on Slide 6."
- **Weak output (shortened):** "Slide 6 typically includes a diagram or flowchart … the diagram likely illustrates … a flowchart or tree diagram."
- **What went wrong:** the slide is a plain list of three prerequisites with no diagram. The model listed them correctly, then guessed a figure because the question mentioned diagrams.
- **Planned Cloud v2.0 fix:** the vision pipeline stores a cropped image for each real figure. The tutor describes only stored figures and shows the crop beside the answer; if a slide has none, it says so.

> *[Insert Figure: v0.1 Prototype — ML Q&A Failure Case Screenshot]*

#### Failure 2 — Robotics: misread formula
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`
- **Course & lecture:** Robotics, Forward Kinematics
- **Question:** "Write the first row of the DH matrix on this slide."
- **Weak output:** "[cos θ, sin θ cos α, sin θ sin α, a cos θ]"
- **What went wrong:** the correct second entry is −sin θ cos α. The minus sign was lost when the formula was read from the slide image, which makes the whole transform wrong.
- **Planned Cloud v2.0 fix:** layout-aware parsing keeps formulas as LaTeX, and a stronger cloud vision model reads the cropped matrix.

> *[Insert Figure: v0.1 Prototype — Robotics Q&A Failure Case Screenshot]*

#### Other weaknesses recorded in the Machine Learning data
These are real outputs that are not on the slides. The first one can replace Failure 2 if the team cannot reproduce a Robotics failure, although both failures would then come from one course.

| Recorded Behaviour | Why It Matters | Planned Cloud v2.0 Fix |
| :--- | :--- | :--- |
| "what gradient?" was refused with a relevance score of 0.10, although the uploaded Lecture 2 covers gradient descent | Short questions could be refused even when the answer is in the slides | Query rewriting turns a short question into a full one before searching |
| "Which algorithm is used for classification in supervised learning?" offered Random Forest, K-Nearest Neighbor, Support Vector Machine and Naive Bayes, and accepted only Naive Bayes | All four are valid classifiers, so a correct student is marked wrong | Distractor filtering, plus the answerability check in Section 2.2 |
| Two long answers stopped in the middle of a sentence | The 512-token answer limit cut off the explanation | Cloud models allow longer answers |

### 4.6 Quiz Generation Cases

#### Quiz 1 — Machine Learning, Lecture 3 (recorded output)
**Which scenario describes underfitting?**
- A. A model that uses a large number of features
- B. A model that fits the data perfectly
- C. A model that overfits the training data
- **D. A model that is too simple to represent the true relationship between features and target values** (correct)

**Rationale:** "Underfitting happens when the model lacks the capacity to learn the underlying patterns in the data."

> *[Insert Figure: v0.1 Prototype — ML Quiz Case Screenshot]*

#### Quiz 2 — Compiler Design, Top-Down Parsing
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`

**What must be removed from a grammar before building an LL(1) parser?**
- A. Right recursion
- **B. Left recursion** (correct)
- C. Terminal symbols
- D. The start symbol

**Rationale:** A left-recursive rule makes a top-down parser expand the same rule forever without reading any input.

> *[Insert Figure: v0.1 Prototype — Compiler Design Quiz Case Screenshot]*

### 4.7 Flashcard Generation Cases

#### Flashcard 1 — Robotics, Kinematics
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`
- **Front:** What is the difference between forward and inverse kinematics?
- **Back:** Forward kinematics finds the end-effector pose from known joint values. Inverse kinematics finds the joint values that reach a desired pose, and it can have several solutions or none.
- **Review focus:** recall the direction of each problem, and why inverse kinematics may not have a single answer.

> *[Insert Figure: v0.1 Prototype — Robotics Flashcard Case Screenshot]*

#### Flashcard 2 — Operating Systems, Virtual Memory
`[Editable Sample — Replace with Live v0.1 Output & Screenshot]`
- **Front:** What happens when a page fault occurs?
- **Back:** The process accessed a page that is not in main memory. The operating system loads the page from disk, updates the page table, and restarts the interrupted instruction.
- **Review focus:** recall the steps in order; a missed step brings the card back sooner.

> *[Insert Figure: v0.1 Prototype — Operating Systems Flashcard Case Screenshot]*

**Recorded scheduling behaviour (Machine Learning deck):** after one review, FSRS-6 scheduled the card "What is machine learning?" ten days later, and brought "What is simple linear regression?" back after one minute. The scheduler therefore already separated known cards from forgotten ones in `v0.1`.
