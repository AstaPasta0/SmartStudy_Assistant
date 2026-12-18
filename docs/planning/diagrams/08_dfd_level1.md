# Data Flow Diagrams — Level 1 Explosions (`DFD-L1A` & `DFD-L1B`)

**Diagram ID:** `SS-DIAG-08`  
**Source Alignment:** Explodes **Process `2.0`** (`C1` Overhauled Vision Pipeline) and **Process `6.0`** (`C5` Two-Tier Weak-Topic Predictor & Deduplicated Notification Engine) from `07_dfd_level0.md`, preserving 100% parent-child data-flow balancing.  

---

## 1. `DFD-L1A` — Exploding Process `2.0` (Overhauled Multimodal Vision & Document Pipeline)

```mermaid
flowchart TD
    %% Parent External Entities & Data Stores
    Student["External Entity: Student"]
    SwappableAI["External Entity: Swappable AI Layer (Kaggle/Colab QLoRA Tunnel -> 3s Auto-Fallback API)"]
    D1[("D1: User & Curriculum DB (lectures)")]
    D2[("D2: Hybrid Vector & FTS Store (document_chunks, topic_dependencies)")]
    D3[("D3: Cloud PDF & WebP Storage (lecture-assets)")]

    %% Sub-Processes 2.1 through 2.6
    P2_1(["2.1 Upload & 20MB Guard"])
    P2_2(["2.2 Dual Template Logo Filter"])
    P2_3(["2.3 Layout & Formula Parser"])
    P2_4(["2.4 Figure Detector & WebP Cropper"])
    P2_5(["2.5 Swappable VLM Extractor"])
    P2_6(["2.6 Chunk, halfvec Embed & Dependency Writer"])

    %% Balanced Data Flows
    Student -->|"PDF File + ingestion_mode (fast | full_vision) or +Vision Request"| P2_1
    P2_1 -->|"Validated Raw PDF (<= 20,971,520 B)"| D3
    P2_1 -->|"Initialize status='processing'"| D1
    P2_1 -->|"Signed PDF Stream & Page Scope"| P2_2

    P2_2 -->|"Logo-Suppressed Page Objects (xref + bbox filtered)"| P2_3
    P2_2 -->|"Non-Logo Visual Region Candidates"| P2_4

    P2_3 -->|"Structured Multi-Column Markdown, Tables & LaTeX"| P2_6

    P2_4 -->|"fast Mode: pending_vision_pages Count"| D1
    P2_4 -->|"Compressed High-Res WebP Crops (~35 KB)"| D3
    P2_4 -->|"figure_storage_path & Cropped Image Bytes"| P2_5

    P2_5 <-->|"VLM Diagram Prompt <-> Visual Summary, concept_tags & Prerequisite Edges"| SwappableAI
    P2_5 -->|"Enriched Visual Markdown, concept_tags & topic_dependencies"| P2_6

    P2_6 -->|"chunks (halfvec_384 + generated tsv tsvector) & topic_dependencies"| D2
    P2_6 -->|"Finalize status='ready', slides_count & figure_count"| D1
    P2_6 -->|"Ingestion Ready Status & Slide/Figure Progress"| Student
```

---

## 2. `DFD-L1B` — Exploding Process `6.0` (Two-Tier AI Weak-Topic Predictor & Notification Engine)

```mermaid
flowchart TD
    %% Parent Triggers, External Entities & Data Stores
    TriggerEvents["Lifecycle Triggers: 1.0 Login | 3.0 Chat Struggle | 5.0 Quiz & FSRS Card Submit"]
    Student["External Entity: Student"]
    D1[("D1: User & Curriculum DB (notebooks, notifications)")]
    D2[("D2: Hybrid Vector & FTS Store (topic_dependencies)")]
    D4[("D4: Telemetry Logs & ML Models (interaction_logs, topic_mastery, LightGBM)")]

    %% Sub-Processes 6.1 through 6.6
    P6_1(["6.1 Telemetry Feature Aggregator"])
    P6_2(["6.2 Cold-Start Router (<5 vs >=5 Attempts)"])
    P6_3(["6.3 BKT + FSRS-6 Engine (bkt_coldstart)"])
    P6_4(["6.4 LightGBM Model & TreeSHAP Explainer (ml_model)"])
    P6_5(["6.5 Prerequisite Graph Risk Propagator"])
    P6_6(["6.6 Curriculum Triage & Deduplicated Alert Dispatcher"])

    %% Balanced Data Flows
    TriggerEvents -->|"New Attempt / Struggle Event (response_time_ms, bloom_level, rating, error_context)"| P6_1
    P6_1 -->|"Persist Raw Telemetry Row"| D4
    D4 -->|"Historical Topic Logs & FSRS Stability/Lapses"| P6_1

    P6_1 -->|"Engineered Behavioral Feature Vector + attempts_count"| P6_2

    P6_2 -->|"attempts_count < 5 (Cold-Start Path)"| P6_3
    P6_2 -->|"attempts_count >= 5 (Trained ML Path)"| P6_4

    P6_3 -->|"bkt_mastery, fsrs_avg_retrievability & Cold-Start Heuristic Reasons"| P6_5
    D4 -->|"Trained CPU LightGBM Weights (<50ms)"| P6_4
    P6_4 -->|"ml_weakness_prob & Top-3 Human-Readable TreeSHAP Reasons"| P6_5

    D2 -->|"Directed Prerequisite Edges (prerequisite -> dependent, confidence)"| P6_5
    P6_5 -->|"UPSERT topic_mastery (status, predictor_source, shap_reasons_json, priority_score)"| D4
    P6_5 -->|"Updated Topic Risk & Prerequisite Bottlenecks"| P6_6

    D1 -->|"Course exam_date & priority_weight"| P6_6
    P6_6 -->|"Idempotent Alert Upsert: UNIQUE(user_id, dedupe_key)"| D1
    P6_6 -->|"Explainable SHAP Mastery Breakdown & Deduplicated Triage Alerts"| Student
```

---

## 3. Parent-Child DFD Balancing Verification

| Exploded Parent Process | Parent Inbound Flows (`DFD-L0`) | Child Receiver (`DFD-L1`) | Parent Outbound Flows (`DFD-L0`) | Child Emitter (`DFD-L1`) |
| :--- | :--- | :--- | :--- | :--- |
| **`2.0` Vision & Document Ingestion** | Student PDF + Mode; `SwappableAI` VLM JSON | `2.1` (`Student`), `2.5` (`SwappableAI`) | `D3` PDF/WebP; `D2` `halfvec_384`+`tsvector`+deps; `D1` `lectures` status | `2.1`/`2.4` (`D3`), `2.6` (`D2`, `D1`, `Student`) |
| **`6.0` AI Mastery & Notification Engine** | Triggers from `1.0` Login, `3.0` Struggle, `5.0` Studio; `D2` `topic_dependencies`; `D1` `exam_date` | `6.1` (Triggers, `D4`), `6.5` (`D2`), `6.6` (`D1`) | `D4` `interaction_logs` & `topic_mastery`; `D1` `dedupe_key` `notifications`; `Student` SHAP & Alerts | `6.1`/`6.5` (`D4`), `6.6` (`D1`, `Student`) |
