# SmartStudy Cloud AI Platform — 9-Person Team Charter, Engineering Workflow & Multi-Phase Gantt Plan

**Document ID:** `SS-PLAN-04`  
**Version:** `1.0 (Pass 1 — Team Governance & Master Schedule)`  
**Team Composition:** 9 Senior Graduation Engineers — **Pod A: AI/ML Research & Modeling (4)** + **Pod B: Web, Backend & Cloud Platform (5)**  

---

## 1. Nine-Person Pod Structure & Ownership Charter

To prevent coordination bottlenecks and ensure every member defends a distinct, measurable engineering contribution during our graduation presentation, the team operates in **two interlocked pods** decoupled by the frozen database blueprint (`02_SUPABASE_SCHEMA.sql`) and JSON contracts (`03_API_AND_AI_CONTRACTS.md`).

> **Baseline Preservation & Phase-3 Greenfield Rebuild Rule:** Existing `v0.1` local prototype files (`backend/`, `frontend/`, `launch.py`, `git_sync.py`, `start.bat`, `sync.bat`) remain untouched strictly during the current **Phase 2 Planning & Systems Analysis** stage as our proof-of-concept baseline. When **Phase 3 (Cloud Implementation)** begins, `v0.1` will be cleanly archived under an immutable Git tag (`v0.1-prototype`) so the 9-person team executes a **clean greenfield cloud-native rebuild from scratch** using `docs/planning/` as the single source of truth across the modular directory boundaries below (`cloud_backend/`, `cloud_frontend/`, `ai_research/`, `supabase/`, `tests/`).

### 1.1 Pod A — AI/ML Research, Fine-Tuning & Evaluation Pod (4 Members)

| Role ID | Role Title | Presentation, Thesis & Pass 1/2 Docs Ownership | Future Exclusive Implementation Folders | Core Contract & Benchmark Deliverable |
| :--- | :--- | :--- | :--- | :--- |
| **AI-1** | **Vision & Document Pipeline Lead** | • SRS §2 (`P1`), §3 (`O2`), §8 (`FR-3`)<br/>• Contract `C1` Spec<br/>• Vision QLoRA & PDF Parser Benchmark (`SS-PLAN-05` §2.1) | `ai_research/c1_vision_pipeline/`<br/>`cloud_backend/ai/c1_vision/` | `C1: POST /ai/vision/extract` — Docling/Marker/PyMuPDF benchmark, dual `xref`+position logo filter, WebP figure cropper, Vision QLoRA adapter. |
| **AI-2** | **Hybrid RAG & Conversational Memory Lead** | • SRS §2 (`P2`), §3 (`O3`), §5 (RAG Related Works), §8 (`FR-4`)<br/>• Contract `C2` Spec<br/>• Retrieval Recall@K & Hallucination Gate Eval (`SS-PLAN-05` §2.2) | `ai_research/c2_hybrid_rag/`<br/>`cloud_backend/ai/c2_rag/` | `C2: POST /ai/rag/chat` — Follow-up query rewriter, `halfvec(384)` + `tsvector` RRF fusion, Cross-Encoder Anti-Hallucination Gate, Two-Layer Memory. |
| **AI-3** | **Adaptive Assessment LoRA & Global Coach Lead** | • SRS §2 (`P3`), §3 (`O5`), §8 (`FR-5`, `FR-7`)<br/>• Contracts `C3` & `C4` Specs<br/>• Quiz QLoRA & Distractor/Bloom Eval (`SS-PLAN-05` §2.3) | `ai_research/c4_quiz_qlora/`<br/>`cloud_backend/ai/c3_coach/`<br/>`cloud_backend/ai/c4_studio/` | `C3: POST /ai/coach/chat` & `C4: POST /ai/studio/generate` — Bloom-calibrated MCQ + FSRS card generation, Quiz QLoRA, live profile mutation prompts. |
| **AI-4** | **Knowledge Tracing & Explainable ML (XAI) Lead** | • SRS §2 (`P4`), §3 (`O4`), §8 (`FR-6`), §10 (KT/SHAP Refs)<br/>• Contract `C5` Spec<br/>• EdNet/ASSISTments LightGBM vs. DKT Benchmark (`SS-PLAN-05` §2.4) | `ai_research/c5_mastery_xai/`<br/>`cloud_backend/ai/c5_mastery/` | `C5: POST /ai/mastery/predict` — Cold-start BKT+FSRS6 (<5 attempts) $\rightarrow$ LightGBM/XGBoost (<50 ms CPU), TreeSHAP reasons, prerequisite propagation. |

### 1.2 Pod B — Web, Backend, Data & Cloud Platform Pod (5 Members)

| Role ID | Role Title | Presentation, Thesis & Pass 1/2 Docs Ownership | Future Exclusive Implementation Folders | Core Platform Deliverable |
| :--- | :--- | :--- | :--- | :--- |
| **ENG-1** | **Cloud Backend Architect & AI Router Lead** | • SRS §4 (`v0.1` Post-Mortem), §6 (4-Layer Cloud & `$0` Guardrails)<br/>• REST Catalog & 3s Circuit Breaker (`SS-PLAN-03` §1, §3)<br/>• Pass 2 System Architecture & Sequence Diagrams | `cloud_backend/core/`<br/>`cloud_backend/routers/`<br/>`cloud_backend/providers/` | FastAPI gateway on HF Spaces CPU / Render, JWT auth middleware, `AI_PROVIDER=mock\|api\|custom_finetuned` router + 3s Kaggle tunnel auto-fallback. |
| **ENG-2** | **Supabase Data, RLS Security & Storage Lead** | • `02_SUPABASE_SCHEMA.sql` (14 Tables, Indexes, RLS, Triggers)<br/>• SRS §9 (`NFR-2` Security, `NFR-3` Quotas)<br/>• Pass 2 ERD & DFD Level 0/1 Diagrams | `supabase/migrations/`<br/>`cloud_backend/repositories/`<br/>`cloud_backend/services/storage_cleanup.py` | Multi-tenant PostgreSQL + `halfvec(384)` HNSW + `tsvector` GIN setup, 14-table RLS policies, `lecture-assets` signed URLs & mandatory cascade Storage cleanup. |
| **ENG-3** | **Level-1 Frontend Lead (Onboarding, Dashboard & Coach)** | • SRS §1 (Intro), §8 (`FR-1`, `FR-8`)<br/>• UI/UX Screens 1 & 2 (`SS-PLAN-05` §1.2–§1.3)<br/>• Pass 2 Use Case & Onboarding/Triage Activity Diagrams | `cloud_frontend/src/pages/onboarding/`<br/>`cloud_frontend/src/pages/dashboard/`<br/>`cloud_frontend/src/components/coach/`<br/>`cloud_frontend/src/components/notifications/` | Supabase Auth + Google OAuth UI, 4-step Onboarding Quiz, Curriculum Grid, Deduplicated Notification Center, and Global AI Study Coach Drawer. |
| **ENG-4** | **Level-2 Frontend Lead (3-Column Workspace & Studio)** | • UI/UX Screen 3 & HCI Principles (`SS-PLAN-05` §1.1, §1.4)<br/>• SRS §8 (`FR-2`), §9 (`NFR-7`)<br/>• Pass 2 Workspace State & Citation Jump Sequence Diagrams | `cloud_frontend/src/pages/workspace/`<br/>`cloud_frontend/src/components/pdf_viewer/`<br/>`cloud_frontend/src/components/tutor_chat/`<br/>`cloud_frontend/src/components/studio/` | Locked 3-column workspace, client-side `pdf.js` slide viewer + WebP figure lightbox, clickable `[Lecture, Slide]` citations, Bloom Quiz & FSRS-6 Flashcard UI. |
| **ENG-5** | **DevOps, Contract QA & XAI Analytics UI Lead** | • SRS §7 (Process Model), §9 (`NFR-1`, `NFR-4`, `NFR-6`)<br/>• `04_TEAM_WORKFLOW_AND_GANTT.md` & UI Screen 4 (`SS-PLAN-05` §1.5)<br/>• Pass 2 Deployment & Component UML Diagrams | `cloud_frontend/src/pages/analytics/`<br/>`tests/contracts/`<br/>`tests/rls_isolation/`<br/>`.github/workflows/` | Vercel + HF Spaces CI/CD pipelines, cold-start wake-up banner, Pydantic/TS contract test suite, cross-tenant RLS security tests, SHAP & Prerequisite DAG UI. |

---

## 2. Git Governance, Pull Request Rules & Definition of Done (DoD)

### 2.1 Branching & Pull Request Protocol
1. **Protected `main` Branch:** Direct pushes to `main` are blocked via GitHub branch protection (`protect-main`). All changes enter via short-lived feature branches following `<pod>/<role>-<short-slug>`:
   - Documentation branches: `docs/pass2-uml-diagrams`, `docs/thesis-ch3-methodology`
   - AI research & adapter branches: `ai/c1-logo-filter`, `ai/c4-sciq-qlora`, `ai/c5-lightgbm-shap`
   - Platform branches: `eng/supabase-rls-policies`, `eng/workspace-pdfjs-viewer`
2. **Folder Boundary Enforcement:** A Pull Request should touch only its owner's designated directories. Shared files (`02_SUPABASE_SCHEMA.sql`, `03_API_AND_AI_CONTRACTS.md`, `contracts.py`, `contracts.ts`) require **dual approval** from **ENG-1 (Backend Lead)** and **one AI Pod Lead**.
3. **Zero Binary & Secret Policy:** `.env` files, API keys, raw PDF datasets, and `.safetensors` / `.pt` model checkpoints are strictly prohibited in Git. Fine-tuned QLoRA adapters and LightGBM `.txt`/`.onnx` artifacts are versioned on private Hugging Face Model Hub repos with SHA-pinned loader configs in code.

### 2.2 Definition of Done (DoD) Checklist
No user story, AI module, or documentation milestone is marked **Done** until it satisfies every applicable gate below:

| Gate | Requirement | Verification Owner |
| :--- | :--- | :--- |
| **1. Spec & Contract Conformance** | Request/response payloads validate 100% against frozen Pydantic (`contracts.py`) and TypeScript (`contracts.ts`) schemas with zero undocumented fields. | `ENG-5` + Module Author |
| **2. Multi-Tenant RLS & Quota Safety** | Queries operate under authenticated user context (`auth.uid() = user_id`); cross-user read/write test passes; asset deletions purge `lecture-assets` Storage objects. | `ENG-2` |
| **3. Graceful Fallback & Cold-Start Safety** | Heavy AI endpoints pass the chaos test (tunnel offline $\rightarrow$ automatic `api` fallback in $\le 3\text{ s}$); UI renders honest loading, empty, and cold-start wake-up states. | `ENG-1` + `ENG-3`/`ENG-4` |
| **4. Quantitative AI Metric Logged** | AI changes report reproducible baseline vs. candidate metrics on held-out test splits (never evaluated on training lectures or leaked student IDs). | `AI-1`..`AI-4` Peer Review |
| **5. Clean Build & Linting** | `tsc --noEmit` + Vite production build pass with zero errors; Python `ruff`/`pytest` contract suite passes in GitHub Actions. | Automated CI (`ENG-5`) |

---

## 3. Master 6-Phase Graduation Project Schedule (Oct 2026 – Jun 2027)

### 3.1 Multi-Phase Gantt Schedule (Markdown Table)

| Phase | Milestone / Work Package | Duration & Window | Lead Owners | Key Exit Deliverable | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Phase 1: Research & `v0.1` Feasibility** | **M1.1** Literature Review (RAG, FSRS-6, BKT/DKT, QLoRA, SHAP) | Oct 01 – Oct 24, 2026 (3.5 wks) | All 9 (`AI-1`..`AI-4` lead) | Annotated bibliography of 13 seed papers & competitor gap matrix | Completed |
| **Phase 1: Research & `v0.1` Feasibility** | **M1.2** `v0.1` Local Prototype Build & Hardware Stress Test | Oct 25 – Nov 30, 2026 (5 wks) | `ENG-1`, `ENG-4`, `AI-1`..`AI-4` | Working local 4-stage prototype + VRAM/download post-mortem report | Completed |
| **Phase 2: Planning & Systems Analysis** | **M2.1** Pass 1 Formal SRS, 14-Table SQL, Frozen Contracts `C1`–`C5` & UI/Eval Plan | Dec 01 – Dec 26, 2026 (4 wks) | All 9 (Pod Co-Leads) | `docs/planning/01` through `05` complete with zero unfinished stubs | **Active (Pass 1)** |
| **Phase 2: Planning & Systems Analysis** | **M2.2** Pass 2 Visual System Modeling (8 UML, DFD & ERD Diagrams) & Slide Deck | Dec 27, 2026 – Jan 15, 2027 (3 wks) | `ENG-2`..`ENG-5`, `AI-2` | `docs/planning/diagrams/` (8 verified diagrams) + Defense Seminar 1 slides | Upcoming (Pass 2) |
| **Phase 3: Cloud Skeleton & Mocks** | **M3.1** Supabase Project, 14 RLS Tables, Auth/OAuth & `lecture-assets` Storage Rules | Jan 16 – Jan 31, 2027 (2 wks) | `ENG-2`, `ENG-1` | Live `$0` Supabase tenant passing 2-user RLS isolation test suite | Planned |
| **Phase 3: Cloud Skeleton & Mocks** | **M3.2** FastAPI `AI_PROVIDER=mock` Gateway + React 4-Screen UI Shell on Vercel | Feb 01 – Feb 15, 2027 (2 wks) | `ENG-1`, `ENG-3`, `ENG-4`, `ENG-5` | End-to-end clickable cloud app running against deterministic `C1`–`C5` mocks | Planned |
| **Phase 4: Parallel AI R&D & Fine-Tuning** | **M4.1** `C1` PDF Parser Benchmark, Logo Filter, WebP Cropper & Vision QLoRA (Kaggle) | Feb 16 – Mar 20, 2027 (4.5 wks) | `AI-1`, `ENG-2` | ≥90% layout fidelity & ≥95% logo removal + Vision QLoRA adapter on HF Hub | Planned |
| **Phase 4: Parallel AI R&D & Fine-Tuning** | **M4.2** `C2` Hybrid `halfvec`+FTS Search, Query Rewriter, Reranker Gate & 2-Layer Memory | Feb 16 – Mar 25, 2027 (5 wks) | `AI-2`, `ENG-1` | Recall@5 ≥ 0.85 & <5% unsupported claims with clickable slide/figure jumps | Planned |
| **Phase 4: Parallel AI R&D & Fine-Tuning** | **M4.3** `C3`/`C4` Quiz QLoRA Fine-Tuning, Bloom Studio & Global AI Study Coach | Feb 22 – Apr 05, 2027 (6 wks) | `AI-3`, `ENG-3`, `ENG-4` | Single-pass Bloom MCQ + FSRS-6 studio & live Coach profile mutator | Planned |
| **Phase 4: Parallel AI R&D & Fine-Tuning** | **M4.4** `C5` LightGBM vs. DKT Benchmark (EdNet/ASSISTments) + TreeSHAP & Prerequisite Graph | Feb 22 – Apr 15, 2027 (7.5 wks) | `AI-4`, `ENG-5` | CPU predictor (<50 ms, ROC-AUC ≥ 0.78) + top-3 SHAP reasons & `dedupe_key` alerts | Planned |
| **Phase 5: Interlocked Integration & Eval** | **M5.1** Replace Mocks with Live `api` + Kaggle GPU Tunnel (`custom_finetuned` + 3s Fallback) | Apr 16 – May 04, 2027 (2.5 wks) | All 9 (`ENG-1` & `ENG-5` lead) | Full closed-loop Level-1 $\leftrightarrow$ Level-2 Shared Student Brain live in production | Planned |
| **Phase 5: Interlocked Integration & Eval** | **M5.2** End-to-End Quota Audit, Chaos Fallback Testing & Student Usability Study ($N \ge 10$) | May 05 – May 20, 2027 (2.5 wks) | All 9 (`ENG-5` & `AI-4` lead) | Quantitative ablation tables, latency/quota logs & SUS usability scores | Planned |
| **Phase 6: Final Thesis & Defense** | **M6.1** Complete Graduation Thesis Book, Demo Video Recording & Live Defense Rehearsal | May 21 – Jun 20, 2027 (4.5 wks) | All 9 | Camera-ready thesis book, live `$0` cloud demo + backup video, final defense | Planned |

---

### 3.2 Multi-Phase Gantt Chart (GitHub-Safe Mermaid Diagram)

```mermaid
gantt
    title SmartStudy Cloud AI Platform - 6-Phase Graduation Timeline
    dateFormat YYYY-MM-DD
    axisFormat %b %Y

    section Phase 1 Research and v0.1
    Literature Review and Gap Analysis          :done, p1a, 2026-10-01, 2026-10-24
    v0.1 Local Prototype and Hardware PostMortem :done, p1b, 2026-10-25, 2026-11-30

    section Phase 2 Planning and Analysis
    Pass 1 SRS SQL Schema and Frozen Contracts  :active, p2a, 2026-12-01, 2026-12-26
    Pass 2 UML DFD ERD Diagrams and Seminar 1   :p2b, 2026-12-27, 2027-01-15

    section Phase 3 Cloud Skeleton
    Supabase 14 RLS Tables Auth and Storage     :p3a, 2027-01-16, 2027-01-31
    FastAPI Mock Gateway and Vercel 4-Screen UI :p3b, 2027-02-01, 2027-02-15

    section Phase 4 Parallel AI R and D
    C1 Layout Parser Logo Filter and Vision LoRA :p4a, 2027-02-16, 2027-03-20
    C2 Hybrid halfvec FTS RAG and Reranker Gate  :p4b, 2027-02-16, 2027-03-25
    C3 C4 Quiz QLoRA Bloom Studio and AI Coach   :p4c, 2027-02-22, 2027-04-05
    C5 LightGBM vs DKT SHAP and Prereq Graph     :p4d, 2027-02-22, 2027-04-15

    section Phase 5 Integration and Eval
    Live API plus GPU Tunnel and Auto Fallback   :p5a, 2027-04-16, 2027-05-04
    Quota Chaos Audit and Student Usability Eval :p5b, 2027-05-05, 2027-05-20

    section Phase 6 Thesis and Defense
    Final Thesis Book Demo Video and Defense     :crit, p6a, 2027-05-21, 2027-06-20
```
