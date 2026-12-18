# Data Flow Diagram — Level 0 (`DFD-L0`: Core Processes & Shared Student Brain)

**Diagram ID:** `SS-DIAG-07`  
**Source Alignment:** `01_SRS_AND_ARCHITECTURE.md` (§6.1 Shared Student Brain, §8 `FR-1`–`FR-8`), `02_SUPABASE_SCHEMA.sql` (14 Tables + `lecture-assets`), `03_API_AND_AI_CONTRACTS.md` (`C1`–`C5`)  

---

## 1. DFD Level 0 Diagram (`Processes 1.0 – 6.0` & `Data Stores D1 – D4`)

```mermaid
flowchart LR
    %% External Entities
    Student["External Entity: Student"]
    SupabaseAuth["External Entity: Supabase Auth (Email & Google OAuth)"]
    SwappableAI["External Entity: Swappable AI Layer (Free APIs & Kaggle/Colab GPU)"]

    %% Core Numbered System Processes
    P1(["1.0 Auth & Living Profile"])
    P2(["2.0 Vision & Document Ingestion"])
    P3(["3.0 Subject RAG & Memory"])
    P4(["4.0 Global AI Study Coach"])
    P5(["5.0 Unified Adaptive Studio"])
    P6(["6.0 AI Mastery & Notification Engine"])

    %% Logical Data Stores
    D1[("D1: User & Curriculum DB")]
    D2[("D2: Hybrid Vector & FTS Store")]
    D3[("D3: Cloud PDF & WebP Storage")]
    D4[("D4: Telemetry Logs & ML Models")]

    %% 1.0 Auth & Living Profile
    Student -->|"Sign-In & Onboarding Quiz"| P1
    P1 <-->|"OAuth / JWT Verification"| SupabaseAuth
    P1 <-->|"Read/Write user_profiles"| D1
    P1 -->|"Login Triage Trigger"| P6

    %% 2.0 Vision & Document Ingestion (C1)
    Student -->|"Course PDF (<=20MB) & Mode"| P2
    P2 <-->|"Store/Purge PDFs & WebP Figures"| D3
    P2 <-->|"C1 VLM Diagram & Dependency Extraction"| SwappableAI
    P2 -->|"Index halfvec_384, tsvector & topic_dependencies"| D2
    P2 -->|"Update lectures Status & Counts"| D1

    %% 3.0 Subject RAG & Memory (C2)
    Student -->|"Course Question"| P3
    D1 -->|"user_profiles & rolling_summary"| P3
    D4 -->|"Subject Weak Topics & error_context"| P3
    D2 -->|"Hybrid halfvec_384 + tsvector Chunks"| P3
    D3 -->|"Signed PDF & WebP Figure URLs"| P3
    P3 <-->|"C2 Query Rewrite & Grounded Synthesis"| SwappableAI
    P3 -->|"Save chat_messages & rolling_summary"| D1
    P3 -->|"Log chat_struggle Event"| P6
    P3 -->|"Cited Answer or Safe Gate Refusal"| Student

    %% 4.0 Global AI Study Coach (C3)
    Student -->|"Cross-Course Planning / Preference Prompt"| P4
    D1 -->|"user_profiles, notebooks & exam_date"| P4
    D4 -->|"Curriculum topic_mastery & SHAP Reasons"| P4
    P4 <-->|"C3 Plan & Structured Actions"| SwappableAI
    P4 -->|"Live Patch user_profiles & Save Actions"| D1
    P4 -->|"Study Plan, Profile Chip & Action Links"| Student

    %% 5.0 Unified Adaptive Studio (C4)
    Student -->|"Generate Practice / Submit Quiz & FSRS Rating"| P5
    D2 -->|"Grounded Lecture Chunks"| P5
    D1 <-->|"Save/Load quizzes & flashcards"| P5
    P5 <-->|"C4 Single-Pass Bloom MCQs & Cards"| SwappableAI
    P5 -->|"Quiz & Flashcard Attempt Telemetry"| P6
    P5 -->|"Graded Feedback & Next FSRS Intervals"| Student

    %% 6.0 AI Mastery & Notification Engine (C5)
    P6 <-->|"Write interaction_logs & Read/Write topic_mastery + LightGBM"| D4
    D2 -->|"Read topic_dependencies Graph"| P6
    D1 -->|"Read notebooks exam_date & Upsert dedupe_key notifications"| P6
    P6 -->|"SHAP Mastery Analytics & Deduplicated Alerts"| Student
```

---

## 2. Logical Data Store to Physical Schema Mapping (`D1` – `D4`)

| Data Store ID | Logical Name | Backing Physical Tables / Bucket (`02_SUPABASE_SCHEMA.sql`) | Primary Index / Quota Guardrail |
| :---: | :--- | :--- | :--- |
| **D1** | **User & Curriculum DB** | `user_profiles`, `notebooks`, `lectures`, `chat_sessions`, `chat_messages`, `quizzes`, `quiz_questions`, `flashcard_decks`, `flashcards`, `notifications` | `UNIQUE(user_id, dedupe_key)` on `notifications`; `idx_flashcards_user_due_at`; `ON DELETE CASCADE` + RLS. |
| **D2** | **Hybrid Vector & FTS Store** | `document_chunks`, `topic_dependencies` | `halfvec(384)` HNSW (`halfvec_cosine_ops`) + generated `tsv tsvector` GIN + `(user_id, notebook_id)` B-tree. |
| **D3** | **Cloud PDF & WebP Storage** | Supabase Private Bucket `lecture-assets` (`{user_id}/{notebook_id}/{lecture_id}/...`) | `<= 20 MB` per PDF; WebP figure crops only (client renders slides via `pdf.js`); mandatory delete cleanup. |
| **D4** | **Telemetry Logs & ML Models** | `interaction_logs`, `topic_mastery` + In-Memory CPU Artifacts (BKT priors, FSRS-6 weights, LightGBM + TreeSHAP) | `(user_id, notebook_id, topic_key, created_at DESC)` B-tree; `< 50 ms` CPU inference. |
