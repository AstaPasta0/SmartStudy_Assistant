# SmartStudy Cloud AI Platform — Master Planning, Systems Analysis & Presentation Package

**Package Status:** `v1.0 Complete (Pass 1 Core Specs + Pass 2 UML & Structured Analysis Diagrams)`  
**Architecture Target:** `$0.00/month` Multi-User Cloud-Native Personalized AI Learning OS (Vercel/Cloudflare Pages + FastAPI CPU Tier + Supabase Auth/PostgreSQL/`pgvector`/Storage + Swappable Cloud API / Kaggle-Colab QLoRA GPU Worker)  
**Team Structure:** 9 Senior Graduation Engineers (`AI-1`..`AI-4` Research/ML Pod + `ENG-1`..`ENG-5` Web/Backend/Cloud Pod)  

---

## 1. Purpose: Single Source of Truth

This `docs/planning/` directory serves as our 9-person team's **Single Source of Truth** for two tightly coupled milestones:

1. **Academic Defense & Thesis Book:** Provides directly reusable tables, problem formulations, SMART metrics, verified IEEE citations, UI wireframes, and 19 high-resolution rendered diagram figures in [`docs/figures/`](../figures/) aligned with the **14 sections of our 39-slide university presentation**, including Preliminary Results from the `v0.1` prototype.
2. **Phase-3 Greenfield Cloud Rebuild:** Freezes all **14 PostgreSQL + `pgvector` RLS tables**, all **5 Interlocked AI JSON Contracts (`C1`–`C5`)**, `/api/v1/*` REST routes, and non-overlapping folder boundaries. During Phase 2 planning, the `v0.1` local prototype remains untouched in the repo root; at the start of **Phase 3**, `v0.1` will be archived under Git tag `v0.1-prototype` so all 9 teammates execute a clean, zero-conflict greenfield cloud build from scratch.

---

## 2. Package Directory & Document Catalog

### 2.1 Core Specification Blueprints (`docs/planning/`)

| Doc ID | File | Scope & Key Contents |
| :---: | :--- | :--- |
| `SS-PLAN-01` | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) | Introduction, Problems `P1`–`P4`, SMART Objectives `O1`–`O5`, `v0.1` Post-Mortem, Related Works Matrix, Two-Tier Shared Student Brain & 4-Layer `$0` Cloud Architecture, Agile Spec-First Process, `FR-1`..`FR-8` (`UC-01`..`UC-16`), `NFR-1`..`NFR-7`, and 13 Verified IEEE References. |
| `SS-PLAN-02` | [`02_SUPABASE_SCHEMA.sql`](./02_SUPABASE_SCHEMA.sql) | Complete 14-table PostgreSQL + `pgvector` DDL blueprint (`halfvec(384)` HNSW, `tsvector` GIN, composite B-trees), universal `auth.uid() = user_id` RLS policies, `handle_new_user()` trigger, and private `lecture-assets` Storage + mandatory cascade cleanup specification. |
| `SS-PLAN-03` | [`03_API_AND_AI_CONTRACTS.md`](./03_API_AND_AI_CONTRACTS.md) | Frozen request/response JSON schemas for `C1` (Vision), `C2` (Hybrid Subject RAG + Gate), `C3` (Global Study Coach), `C4` (Unified Bloom MCQ + FSRS-6 Studio), and `C5` (Two-Tier Mastery + TreeSHAP + `dedupe_key` Triage Alerts), `/api/v1/*` REST catalog, and 3s GPU fallback protocol. |
| `SS-PLAN-04` | [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) | 9-Person Pod Charter (`AI-1`..`AI-4`, `ENG-1`..`ENG-5`), presentation/folder ownership, `v0.1-prototype` tag & greenfield transition rule, Git PR rules, 5-gate Definition of Done, and 6-Phase Gantt Schedule (Markdown + Mermaid `gantt`). |
| `SS-PLAN-05` | [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) | HCI principles, 4-Screen UI/UX wireframes & empty/cold-start states, Zero-Leakage AI/ML Fine-Tuning & Evaluation Matrix across all 4 AI modules (`C1`–`C5`), the Master 14-Section Presentation Map (39 slides), and Preliminary Results from the `v0.1` prototype (Q&A, quiz and flashcard cases, with recorded and sample cases marked). |

### 2.2 Rendered Architecture, UML, DFD, Wireframe & Gantt Figures (`docs/figures/`)

| Figure ID | File (`docs/figures/`) | Diagram Type | Modeled System View |
| :---: | :--- | :--- | :--- |
| `SS-FIG-00` | [`docs/figures/00_proposed_system.png`](../figures/00_proposed_system.png) | Two-Tier System Concept | Tier 1 (Global Dashboard, Study Alerts, Global AI Coach), Shared Student Database, and Tier 2 (3-Column Course Workspace). |
| `SS-FIG-01` | [`docs/figures/01_system_architecture.png`](../figures/01_system_architecture.png) | 4-Layer Architecture | Web Client, Cloud API & Engine, Cloud Database & Storage, and Modular AI Model Services. |
| `SS-FIG-02` | [`docs/figures/02_process_model.png`](../figures/02_process_model.png) | Agile Process Model | 5-Stage Agile Iterative & Spec-First 2-Week Sprint lifecycle across our 9-member AI & Platform pods. |
| `SS-FIG-03` | [`docs/figures/03_use_case.png`](../figures/03_use_case.png) | UML Use Case | Actors (`Student`, `Cloud Auth & DB`, `AI Model Services`), system boundary, and `<<include>>` / `<<extend>>` relationships. |
| `SS-FIG-04A` | [`docs/figures/04a_sequence_tutor.png`](../figures/04a_sequence_tutor.png) | UML Sequence (Part 1) | Grounded Course Tutoring: follow-up query rewriting, hybrid search, relevance check, and slide citation jumps. |
| `SS-FIG-04B` | [`docs/figures/04b_sequence_mastery.png`](../figures/04b_sequence_mastery.png) | UML Sequence (Part 2) | Closed-Loop Practice, Two-Stage Weak-Topic Mastery, Study Alerts, and Cross-Course Global AI Coach. |
| `SS-FIG-05` | [`docs/figures/05_activity_diagram.png`](../figures/05_activity_diagram.png) | UML Activity | 3-Swimlane (`Student` \| `Cloud Backend` \| `Vision AI`) PDF validation, logo suppression, diagram cropping, and indexing workflow. |
| `SS-FIG-06` | [`docs/figures/06_class_diagram.png`](../figures/06_class_diagram.png) | UML Class | Core domain entities, attributes, methods, multiplicities, and AI service orchestration links. |
| `SS-FIG-07` | [`docs/figures/07_erd.png`](../figures/07_erd.png) | Crow's-Foot ERD | Multi-tenant relational schema (`StudentAccount` + core entities, `PK`/`FK` keys, and crow's-foot cardinalities). |
| `SS-FIG-08` | [`docs/figures/08_context_diagram.png`](../figures/08_context_diagram.png) | Context Diagram | Central `0. SmartStudy AI System` with bidirectional external data flows to `Student`, `Cloud Database & Auth`, and `AI Model Services`. |
| `SS-FIG-09` | [`docs/figures/09_dfd_l0.png`](../figures/09_dfd_l0.png) | DFD Level 0 | Core processes `1.0` through `6.0` wired across external entities and logical data stores `D1`–`D4`. |
| `SS-FIG-10A` | [`docs/figures/10a_dfd_l1_auth.png`](../figures/10a_dfd_l1_auth.png) | DFD Level 1 (Process `1.0`) | Explosion of Process `1.0` (`1.1`–`1.4` Account Authentication, Access Scope & Guided Onboarding Learning Profile). |
| `SS-FIG-10B` | [`docs/figures/10b_dfd_l1_vision.png`](../figures/10b_dfd_l1_vision.png) | DFD Level 1 (Process `2.0`) | Explosion of Process `2.0` (`2.1`–`2.6` Document & Vision Processing pipeline). |
| `SS-FIG-10C` | [`docs/figures/10c_dfd_l1_rag.png`](../figures/10c_dfd_l1_rag.png) | DFD Level 1 (Process `3.0`) | Explosion of Process `3.0` (`3.1`–`3.5` Query Rewriting, Hybrid Search, Reranking Gate & Cited RAG Tutoring). |
| `SS-FIG-10D` | [`docs/figures/10d_dfd_l1_coach.png`](../figures/10d_dfd_l1_coach.png) | DFD Level 1 (Process `4.0`) | Explosion of Process `4.0` (`4.1`–`4.4` Cross-Course Study Prioritization, Profile Updates & Global AI Coach). |
| `SS-FIG-10E` | [`docs/figures/10e_dfd_l1_studio.png`](../figures/10e_dfd_l1_studio.png) | DFD Level 1 (Process `5.0`) | Explosion of Process `5.0` (`5.1`–`5.5` Bloom MCQ Generation, Quiz Grading, FSRS-6 Scheduling & Practice Logging). |
| `SS-FIG-10F` | [`docs/figures/10f_dfd_l1_mastery.png`](../figures/10f_dfd_l1_mastery.png) | DFD Level 1 (Process `6.0`) | Explosion of Process `6.0` (`6.1`–`6.6` Two-Stage Mastery Prediction, Risk Explanations & Study Alerts). |
| `SS-FIG-11` | [`docs/figures/11_gantt_chart.png`](../figures/11_gantt_chart.png) | Gantt Chart | 6-Phase Graduation Project roadmap across `Month 1 – Month 9`. |
| `SS-FIG-12` | [`docs/figures/12_ui_wireframes.png`](../figures/12_ui_wireframes.png) | 4-Screen UI Wireframes | 2×2 browser wireframe overview of Auth/Onboarding, Global Dashboard & Coach, 3-Column Course Workspace, and Mastery Analytics. |

---

## 3. Master 14-Section University Presentation Map (39 Slides)

The deck is [`SmartStudy_Project1_Presentation.pptx`](../presentation/SmartStudy_Project1_Presentation.pptx). Slides 1–3 are the title, team and agenda, slides 4–38 cover the 14 sections below, and slide 39 is the official MUST `THANK YOU` slide.

> **Before presenting:** slides 31–36 need the team's `v0.1` screenshots, and 7 of the 10 test cases are editable samples to replace with live output. See [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) §4.1.

| Sec # | Presentation Slide Deck Section | Slides | Exact Source File(s) & Sections | Presenting Pod Lead(s) |
| :---: | :--- | :---: | :--- | :--- |
| **1** | **Introduction** | 4 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§1) | `ENG-3` |
| **2** | **Problem Definition** | 5 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§2 `P1`–`P4`) | `AI-1`, `AI-2` |
| **3** | **Main Objectives** | 6 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§3 `O1`–`O5`) + [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§2) | `AI-3`, `AI-4` |
| **4** | **Related Works** | 7–9 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§4 `v0.1` Post-Mortem + §5 Feature Matrix & Gap Analysis) | `ENG-1`, `AI-2` |
| **5** | **Proposed System** | 10–11 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§6.1) + [`docs/figures/00_proposed_system.png`](../figures/00_proposed_system.png) + [`03_API_AND_AI_CONTRACTS.md`](./03_API_AND_AI_CONTRACTS.md) (§1–§2) + [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§2) | `AI-1`..`AI-4` |
| **6** | **System Architecture** | 12 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§6.2–§6.3) + [`docs/figures/01_system_architecture.png`](../figures/01_system_architecture.png) + [`02_SUPABASE_SCHEMA.sql`](./02_SUPABASE_SCHEMA.sql) | `ENG-1`, `ENG-2` |
| **7** | **Software Process Model** | 13 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§7) + [`docs/figures/02_process_model.png`](../figures/02_process_model.png) + [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) (§1–§2) | `ENG-5` |
| **8** | **Functional Requirements** | 14 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§8 `FR-1`..`FR-8`) | `ENG-3`, `ENG-4` |
| **9** | **Non-Functional Requirements** | 15 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§9 `NFR-1`..`NFR-7`) | `ENG-2`, `ENG-5` |
| **10** | **UML & Structured Analysis Diagrams** | 16–29 | [`docs/figures/03_use_case.png`](../figures/03_use_case.png) through [`docs/figures/10f_dfd_l1_mastery.png`](../figures/10f_dfd_l1_mastery.png) (All 14 UML/ERD/DFD Figures) | `ENG-1`, `ENG-2`, `ENG-4` |
| **11** | **UI/UX Design** | 30 | [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§1 HCI + 4 Screens + Empty/Cold-Start States) + [`docs/figures/12_ui_wireframes.png`](../figures/12_ui_wireframes.png) | `ENG-3`, `ENG-4`, `ENG-5` |
| **12** | **Preliminary Results (`v0.1` Prototype)** | 31–36 | [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§4 Preliminary Results) + [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§4 `v0.1` Post-Mortem) | *To be assigned* |
| **13** | **Gantt Chart** | 37 | [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) (§3) + [`docs/figures/11_gantt_chart.png`](../figures/11_gantt_chart.png) | `ENG-5` |
| **14** | **References** | 38 | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§10 Verified IEEE Seed Bibliography) | `AI-4` |

---

## 4. Nine-Person Teammate Onboarding Checklist

Before writing slides or starting Phase-3 greenfield implementation, every teammate completes **3 common steps** plus their **role-specific track**:

### Common Steps (All 9 Members)
- [ ] Read [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) §6 (Two-Tier Shared Student Brain & `$0` Guardrails) and [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) §1–§2 (Pod boundaries & PR rules).
- [ ] Review your assigned frozen schemas in [`02_SUPABASE_SCHEMA.sql`](./02_SUPABASE_SCHEMA.sql) and [`03_API_AND_AI_CONTRACTS.md`](./03_API_AND_AI_CONTRACTS.md) — **never add undocumented JSON keys or rename database columns without a dual-approved contract RFC**.
- [ ] Pull your presentation slides directly from the **Section 3 Map** above and the rendered PNG figures in [`docs/figures/`](../figures/).

### Role-Specific Tracks (`Pod A: AI/ML` & `Pod B: Web/Backend/Cloud`)

| Role | Owned Directories | Must-Read Blueprints & Figures | Phase 2 (Defense Prep) & Phase 3/4 First Action |
| :---: | :--- | :--- | :--- |
| **`AI-1`** | `ai_research/c1_vision/`<br/>`cloud_backend/ai/c1_vision/` | `03_CONTRACTS` (`C1`), `05_EVAL` (§2.2 Mod 1), [`05_activity_diagram.png`](../figures/05_activity_diagram.png), [`10b_dfd_l1_vision.png`](../figures/10b_dfd_l1_vision.png) | Curate 200-slide STEM benchmark pack; benchmark Docling/Marker/PyMuPDF + dual logo filter & Vision QLoRA on Kaggle. |
| **`AI-2`** | `ai_research/c2_rag/`<br/>`cloud_backend/ai/c2_rag/` | `03_CONTRACTS` (`C2`), `05_EVAL` (§2.2 Mod 2), [`04a_sequence_tutor.png`](../figures/04a_sequence_tutor.png), [`09_dfd_l0.png`](../figures/09_dfd_l0.png), [`10c_dfd_l1_rag.png`](../figures/10c_dfd_l1_rag.png) | Build 300-query multi-turn + adversarial Q&A eval set; tune Hybrid `halfvec_384`+`tsvector` RRF & Cross-Encoder Gate (`0.35`). |
| **`AI-3`** | `ai_research/c3_c4_studio_coach/`<br/>`cloud_backend/ai/{c3_coach,c4_studio}/` | `03_CONTRACTS` (`C3`, `C4`), `05_EVAL` (§2.2 Mod 3), [`04b_sequence_mastery.png`](../figures/04b_sequence_mastery.png), [`10d_dfd_l1_coach.png`](../figures/10d_dfd_l1_coach.png), [`10e_dfd_l1_studio.png`](../figures/10e_dfd_l1_studio.png) | Prepare SciQ/RACE Bloom-tagged QLoRA training script on Kaggle; validate `C4` distractor filter & `C3` profile mutation prompts. |
| **`AI-4`** | `ai_research/c5_mastery/`<br/>`cloud_backend/ai/c5_mastery/` | `03_CONTRACTS` (`C5`), `05_EVAL` (§2.1–§2.3 Mod 4), [`10f_dfd_l1_mastery.png`](../figures/10f_dfd_l1_mastery.png), `01_SRS` (§10) | Set up zero-leakage student-grouped chronological EdNet/ASSISTments splits; benchmark LightGBM + TreeSHAP (`<50ms` CPU) vs. DKT/LSTM. |
| **`ENG-1`** | `cloud_backend/{core,providers,routers}/`<br/>*(Shared: `cloud_backend/schemas/`)* | `01_SRS` (§4, §6), `03_CONTRACTS` (§1, §3, §4), [`00_proposed_system.png`](../figures/00_proposed_system.png), [`01_system_architecture.png`](../figures/01_system_architecture.png), [`06_class_diagram.png`](../figures/06_class_diagram.png) | Scaffold FastAPI gateway (HF Spaces 16 GB CPU primary / Render 512 MB fallback) with `AI_PROVIDER=mock\|api\|custom_finetuned` + 3s circuit breaker. |
| **`ENG-2`** | `supabase/migrations/`<br/>`cloud_backend/repositories/` *(incl. `storage_cleanup.py`)* | `02_SUPABASE_SCHEMA.sql`, [`07_erd.png`](../figures/07_erd.png), [`08_context_diagram.png`](../figures/08_context_diagram.png), [`09_dfd_l0.png`](../figures/09_dfd_l0.png) | Provision `$0` Supabase project (14 RLS tables, `halfvec_384` HNSW, `tsvector` GIN, `lecture-assets` rules & `StorageCleanupService`). |
| **`ENG-3`** | `cloud_frontend/src/features/level1_dashboard/`<br/>*(Shared: `cloud_frontend/src/{api,types,shared}/`)* | `01_SRS` (§8 `FR-1`, `FR-8`), `05_UI_UX` (§1.2–§1.3 Screens 1–2), [`03_use_case.png`](../figures/03_use_case.png), [`10a_dfd_l1_auth.png`](../figures/10a_dfd_l1_auth.png), [`12_ui_wireframes.png`](../figures/12_ui_wireframes.png) | Build Auth + 4-Step Onboarding Wizard, Global Curriculum Dashboard, Deduplicated Notification Center & Global Coach Drawer against `mock`. |
| **`ENG-4`** | `cloud_frontend/src/features/level2_workspace/`<br/>*(Shared: `cloud_frontend/src/{api,types,shared}/`)* | `05_UI_UX` (§1.1, §1.4 Screen 3), `03_CONTRACTS` (`C2`, `C4`), [`04a_sequence_tutor.png`](../figures/04a_sequence_tutor.png) | Build Locked 3-Column Subject Workspace, client-side `pdf.js` viewer (`<150ms` slide jumps), WebP lightbox & Bloom/FSRS-6 Studio UI. |
| **`ENG-5`** | `cloud_frontend/src/features/analytics/`<br/>`tests/{contracts,rls_isolation}/`, `.github/workflows/` | `01_SRS` (§7, §9), `04_TEAM_WORKFLOW_AND_GANTT.md`, `05_UI_UX` (§1.5 Screen 4), [`02_process_model.png`](../figures/02_process_model.png), [`11_gantt_chart.png`](../figures/11_gantt_chart.png) | Configure GitHub Actions Pydantic/TS contract parity + 2-user RLS tests, cold-start wake-up banner, and Screen 4 SHAP/DAG analytics view. |
