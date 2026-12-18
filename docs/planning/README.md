# SmartStudy Cloud AI Platform — Master Planning, Systems Analysis & Presentation Package

**Package Status:** `v1.0 Complete (Pass 1 Core Specs + Pass 2 UML & Structured Analysis Diagrams)`  
**Architecture Target:** `$0.00/month` Multi-User Cloud-Native Personalized AI Learning OS (Vercel/Cloudflare Pages + FastAPI CPU Tier + Supabase Auth/PostgreSQL/`pgvector`/Storage + Swappable Cloud API / Kaggle-Colab QLoRA GPU Worker)  
**Team Structure:** 9 Senior Graduation Engineers (`AI-1`..`AI-4` Research/ML Pod + `ENG-1`..`ENG-5` Web/Backend/Cloud Pod)  

---

## 1. Purpose: Single Source of Truth

This `docs/planning/` directory serves as our 9-person team's **Single Source of Truth** for two tightly coupled milestones:

1. **Academic Defense & Thesis Book:** Provides directly reusable tables, problem formulations, SMART metrics, verified IEEE citations, UI wireframes, and 8 GitHub-native Mermaid UML/DFD/ERD diagrams aligned 1-to-1 with all **13 required university presentation sections**.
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
| `SS-PLAN-05` | [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) | HCI principles, 4-Screen UI/UX wireframes & empty/cold-start states, Zero-Leakage AI/ML Fine-Tuning & Evaluation Matrix across all 4 AI modules (`C1`–`C5`), and the Master 13-Section Presentation Map. |

### 2.2 Visual UML & Structured Analysis Package (`docs/planning/diagrams/`)

| Diagram ID | File | Diagram Type | Modeled System View |
| :---: | :--- | :--- | :--- |
| `SS-DIAG-01` | [`diagrams/01_use_case.md`](./diagrams/01_use_case.md) | UML Use Case (`flowchart LR`) | Actors (`Student`, `Supabase Cloud`, `Swappable AI Layer`) & `UC-01`..`UC-16` grouped under `FR-1`..`FR-8` with `<<include>>` / `<<extend>>` links + traceability table. |
| `SS-DIAG-02` | [`diagrams/02_sequence_diagrams.md`](./diagrams/02_sequence_diagrams.md) | UML Sequence (`3x sequenceDiagram`) | `SD-1` Multimodal Vision Ingestion (`C1` + 3s fallback), `SD-2` Hybrid Subject RAG & Anti-Hallucination Gate (`C2`), `SD-3` Closed-Loop Mastery, `dedupe_key` Alerts & Global Coach (`C4` $\rightarrow$ `C5` $\rightarrow$ `C3`). |
| `SS-DIAG-03` | [`diagrams/03_activity_vision_pipeline.md`](./diagrams/03_activity_vision_pipeline.md) | UML Activity (`flowchart TD`) | 3-Swimlane (`Student` \| `FastAPI` \| `Vision Engine C1`) workflow covering `<=20 MB` check, dual logo filter, `fast` vs `full_vision`, WebP crops, VLM fallback, and `halfvec_384` indexing. |
| `SS-DIAG-04` | [`diagrams/04_class_diagram.md`](./diagrams/04_class_diagram.md) | UML Class (`classDiagram`) | All 14 `DomainEntities` (`UserProfile`..`Notification`) + all 9 `CoreServices` (`AuthMiddleware`, `AIProviderRouter`, `C1`–`C5`, `NotificationDispatcher`, `StorageCleanupService`). |
| `SS-DIAG-05` | [`diagrams/05_erd.md`](./diagrams/05_erd.md) | Physical ERD (`erDiagram`) | Exact 14-table multi-tenant Supabase schema (`auth_users` + 14 `public` tables, `PK`/`FK`/`UK` constraints, cascades, RLS & Storage cleanup summary). |
| `SS-DIAG-06` | [`diagrams/06_context_diagram.md`](./diagrams/06_context_diagram.md) | Context Diagram (`flowchart LR`) | Central process `0. SmartStudy Cloud AI Platform` with bidirectional external data flows to `Student`, `Supabase Cloud`, and `Swappable AI Inference Layer`. |
| `SS-DIAG-07` | [`diagrams/07_dfd_level0.md`](./diagrams/07_dfd_level0.md) | DFD Level 0 (`flowchart LR`) | Core processes `1.0` through `6.0` wired across external entities and logical data stores `D1` (User/Curriculum), `D2` (Hybrid Vector/FTS), `D3` (PDF/WebP Storage), and `D4` (Telemetry/ML). |
| `SS-DIAG-08` | [`diagrams/08_dfd_level1.md`](./diagrams/08_dfd_level1.md) | DFD Level 1 (`2x flowchart TD`) | `DFD-L1A` exploding Process `2.0` (`2.1`–`2.6` Vision Pipeline) & `DFD-L1B` exploding Process `6.0` (`6.1`–`6.6` Two-Tier Mastery, TreeSHAP & Deduplicated Triage). |

---

## 3. Master 13-Section University Presentation Map

| Sec # | Presentation Slide Deck Section | Exact Source File(s) & Sections | Presenting Pod Lead(s) |
| :---: | :--- | :--- | :--- |
| **1** | **Introduction** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§1) | `ENG-3` |
| **2** | **Problem Definition** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§2 `P1`–`P4`) | `AI-1`, `AI-2` |
| **3** | **Main Objectives** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§3 `O1`–`O5`) + [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§2) | `AI-3`, `AI-4` |
| **4** | **Related Works** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§4 `v0.1` Post-Mortem + §5 Feature Matrix & Gap Analysis) | `ENG-1`, `AI-2` |
| **5** | **Proposed System** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§6.1) + [`03_API_AND_AI_CONTRACTS.md`](./03_API_AND_AI_CONTRACTS.md) (§1–§2) + [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§2) | `AI-1`..`AI-4` |
| **6** | **System Architecture** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§6.2–§6.3 `$0` Guardrails) + [`02_SUPABASE_SCHEMA.sql`](./02_SUPABASE_SCHEMA.sql) | `ENG-1`, `ENG-2` |
| **7** | **Software Process Model** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§7) + [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) (§1–§2) | `ENG-5` |
| **8** | **Functional Requirements** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§8 `FR-1`..`FR-8`) | `ENG-3`, `ENG-4` |
| **9** | **Non-Functional Requirements** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§9 `NFR-1`..`NFR-7`) | `ENG-2`, `ENG-5` |
| **10** | **UML & Structured Analysis Diagrams** | [`diagrams/01_use_case.md`](./diagrams/01_use_case.md) through [`diagrams/08_dfd_level1.md`](./diagrams/08_dfd_level1.md) (All 8 Diagrams) | `ENG-1`, `ENG-2`, `ENG-4` |
| **11** | **UI/UX Design** | [`05_UI_UX_AND_AI_EVAL_PLAN.md`](./05_UI_UX_AND_AI_EVAL_PLAN.md) (§1 HCI + 4 Screens + Empty/Cold-Start States) | `ENG-3`, `ENG-4`, `ENG-5` |
| **12** | **Gantt Chart** | [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) (§3 Table + Mermaid `gantt`) | `ENG-5` |
| **13** | **References** | [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) (§10 Verified IEEE Seed Bibliography) | `AI-4` |

---

## 4. Nine-Person Teammate Onboarding Checklist

Before writing slides or starting Phase-3 greenfield implementation, every teammate completes **3 common steps** plus their **role-specific track**:

### Common Steps (All 9 Members)
- [ ] Read [`01_SRS_AND_ARCHITECTURE.md`](./01_SRS_AND_ARCHITECTURE.md) §6 (Two-Tier Shared Student Brain & `$0` Guardrails) and [`04_TEAM_WORKFLOW_AND_GANTT.md`](./04_TEAM_WORKFLOW_AND_GANTT.md) §1–§2 (Pod boundaries & PR rules).
- [ ] Review your assigned frozen schemas in [`02_SUPABASE_SCHEMA.sql`](./02_SUPABASE_SCHEMA.sql) and [`03_API_AND_AI_CONTRACTS.md`](./03_API_AND_AI_CONTRACTS.md) — **never add undocumented JSON keys or rename database columns without a dual-approved contract RFC**.
- [ ] Pull your presentation slides directly from the **Section 3 Map** above and the rendered Mermaid diagrams in `docs/planning/diagrams/`.

### Role-Specific Tracks (`Pod A: AI/ML` & `Pod B: Web/Backend/Cloud`)

| Role | Must-Read Blueprints & Diagrams | Phase 2 (Defense Prep) & Phase 3/4 First Action |
| :---: | :--- | :--- |
| **`AI-1`** | `03_CONTRACTS` (`C1`), `05_EVAL` (§2.2 Mod 1), `03_activity_vision_pipeline.md`, `08_dfd_level1.md` (`L1A`) | Curate 200-slide STEM benchmark pack; benchmark Docling/Marker/PyMuPDF + dual logo filter & Vision QLoRA on Kaggle. |
| **`AI-2`** | `03_CONTRACTS` (`C2`), `05_EVAL` (§2.2 Mod 2), `02_sequence_diagrams.md` (`SD-2`), `07_dfd_level0.md` | Build 300-query multi-turn + adversarial Q&A eval set; tune Hybrid `halfvec_384`+`tsvector` RRF & Cross-Encoder Gate (`0.35`). |
| **`AI-3`** | `03_CONTRACTS` (`C3`, `C4`), `05_EVAL` (§2.2 Mod 3), `02_sequence_diagrams.md` (`SD-3`) | Prepare SciQ/RACE Bloom-tagged QLoRA training script on Kaggle; validate `C4` distractor filter & `C3` profile mutation prompts. |
| **`AI-4`** | `03_CONTRACTS` (`C5`), `05_EVAL` (§2.1–§2.3 Mod 4), `08_dfd_level1.md` (`L1B`), `01_SRS` (§10) | Set up zero-leakage student-grouped chronological EdNet/ASSISTments splits; benchmark LightGBM + TreeSHAP (`<50ms` CPU) vs. DKT/LSTM. |
| **`ENG-1`** | `01_SRS` (§4, §6), `03_CONTRACTS` (§1, §3, §4), `02_sequence_diagrams.md`, `04_class_diagram.md` | Tag `v0.1-prototype` at Phase 3 kickoff; scaffold FastAPI gateway with `AI_PROVIDER=mock\|api\|custom_finetuned` + 3s circuit breaker. |
| **`ENG-2`** | `02_SUPABASE_SCHEMA.sql`, `05_erd.md`, `06_context_diagram.md`, `07_dfd_level0.md` | Provision `$0` Supabase project (14 RLS tables, `halfvec_384` HNSW, `tsvector` GIN, `lecture-assets` rules & `StorageCleanupService`). |
| **`ENG-3`** | `01_SRS` (§8 `FR-1`, `FR-8`), `05_UI_UX` (§1.2–§1.3 Screens 1–2), `01_use_case.md` | Build Auth + 4-Step Onboarding Wizard, Global Curriculum Dashboard, Deduplicated Notification Center & Global Coach Drawer against `mock`. |
| **`ENG-4`** | `05_UI_UX` (§1.1, §1.4 Screen 3), `03_CONTRACTS` (`C2`, `C4`), `02_sequence_diagrams.md` (`SD-2`) | Build Locked 3-Column Subject Workspace, client-side `pdf.js` viewer (`<150ms` slide jumps), WebP lightbox & Bloom/FSRS-6 Studio UI. |
| **`ENG-5`** | `01_SRS` (§7, §9), `04_TEAM_WORKFLOW_AND_GANTT.md`, `05_UI_UX` (§1.5 Screen 4) | Configure GitHub Actions Pydantic/TS contract parity + 2-user RLS tests, cold-start wake-up banner, and Screen 4 SHAP/DAG analytics view. |
