# UML Sequence Diagrams — Interlocked Cloud Workflows (`SD-1` to `SD-3`)

**Diagram ID:** `SS-DIAG-02`  
**Source Alignment:** `03_API_AND_AI_CONTRACTS.md` (`C1`–`C5` & `/api/v1/*`) and `02_SUPABASE_SCHEMA.sql` (14 RLS Tables & `lecture-assets` Storage)  

---

## 1. `SD-1` — Multimodal Vision & Document Ingestion Pipeline (`C1`)

Traces PDF upload (`<= 20 MB`), private `lecture-assets` storage, dual logo filtering, WebP figure cropping, swappable VLM extraction with the **3-second circuit-breaker auto-fallback**, and `halfvec(384)` + `tsvector` hybrid indexing.

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant FE as React Frontend (Vercel)
    participant API as FastAPI Cloud API
    participant Store as Supabase Storage (lecture-assets)
    participant C1 as Vision Engine C1 (Router)
    participant GPU as Kaggle/Colab GPU Tunnel (custom_finetuned)
    participant CloudLLM as Free Cloud VLM API (api fallback)
    participant DB as Supabase Postgres (pgvector + FTS)

    Student->>FE: Select Lecture PDF + Mode (fast or full_vision)
    FE->>FE: Validate file_size_bytes <= 20,971,520 (20 MB)
    FE->>API: POST /api/v1/notebooks/{id}/lectures (Bearer JWT, PDF, mode)
    API->>Store: Upload raw PDF to {user_id}/{notebook_id}/{lecture_id}/source.pdf
    Store-->>API: storage_path + 3600s pdf_signed_url
    API->>DB: INSERT lectures (status='queued', ingestion_mode)
    API-->>FE: 202 Accepted (lecture_id, status='processing')

    API->>C1: POST /ai/vision/extract (C1Request)
    C1->>C1: Dual Logo Filter (repeat xref + bbox position signature)
    C1->>C1: Layout-Aware Parse (Markdown, Tables, LaTeX Formulas)

    opt Visual Diagrams Present and full_vision (or +Vision upgrade)
        C1->>Store: Upload high-res cropped WebP figures (figures/page_N_fig_M.webp)
        alt AI_PROVIDER == custom_finetuned (3s Circuit Breaker)
            C1->>GPU: Extract diagram semantics, concept_tags & topic_dependencies
            alt Tunnel Healthy (<= 3000ms)
                GPU-->>C1: Structured VLM JSON (fallback_triggered=false)
            else Tunnel Offline / Timeout > 3000ms / HTTP 5xx
                C1->>CloudLLM: Auto-Fallback VLM Extraction (AI_PROVIDER=api)
                CloudLLM-->>C1: Structured VLM JSON (fallback_triggered=true)
            end
        else AI_PROVIDER == api
            C1->>CloudLLM: Extract diagram semantics, concept_tags & topic_dependencies
            CloudLLM-->>C1: Structured VLM JSON
        end
    end

    C1->>C1: Compute 384-d BGE embeddings (halfvec_384) on CPU
    C1-->>API: C1Response (chunks, topic_dependencies, figure_count, pending_vision_pages)
    API->>DB: INSERT document_chunks (halfvec_384 + generated tsv tsvector)
    API->>DB: UPSERT topic_dependencies & topic_mastery (status='unassessed')
    API->>DB: UPDATE lectures SET status='ready', processed_pages=slides_count
    FE->>API: GET /api/v1/notebooks/{id}/lectures
    API-->>FE: Lecture status='ready' (enables pdf.js Viewer, Tutor & Studio)
```

---

## 2. `SD-2` — Interlocked Subject Hybrid RAG Tutor & Two-Layer Memory (`C2`)

Traces conversational query rewriting, user-scoped `halfvec(384)` + `tsvector` Reciprocal Rank Fusion (RRF), Cross-Encoder reranking, the **Anti-Hallucination Gate**, and Shared Student Brain context injection.

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant UI as Subject Workspace UI
    participant API as FastAPI Cloud API
    participant DB as Supabase Postgres (RLS)
    participant C2 as Subject RAG Engine C2
    participant LLM as Active AI Provider (api or custom_finetuned)
    participant C5 as CPU Mastery Predictor C5

    Student->>UI: Send follow-up question in Subject Chat
    UI->>API: POST /api/v1/chats/subject/{session_id}/messages (user_message)
    API->>DB: Load user_profiles, subject weak topic_mastery, recent error_context
    API->>DB: Load chat_sessions.rolling_summary + recent chat_messages
    API->>C2: POST /ai/rag/chat (C2Request)

    C2->>LLM: Rewrite follow-up into standalone retrieval query
    LLM-->>C2: rewritten_search_query
    C2->>C2: Embed rewritten_search_query -> halfvec_384 (bge-small-en-v1.5)
    C2->>DB: Hybrid Search (halfvec_cosine_ops HNSW + tsvector GIN RRF, user_id + notebook_id)
    DB-->>C2: Top-K candidate document_chunks
    C2->>C2: Cross-Encoder Rerank (ms-marco-MiniLM-L-6-v2) -> grounding_score

    alt gate_passed (grounding_score >= 0.35)
        C2->>LLM: Synthesize answer with Profile + Weak Topics + Error Context + Top Chunks
        LLM-->>C2: Grounded Markdown/LaTeX answer + updated_rolling_summary
        C2-->>API: C2Response (gate_passed=true, citations, detected_struggle)
    else Below Grounding Threshold (grounding_score < 0.35)
        C2-->>API: C2Response (gate_passed=false, syllabus-bounded refusal, citations=[])
    end

    API->>DB: INSERT chat_messages (user & assistant, citations_json, grounding_score)
    API->>DB: UPDATE chat_sessions SET rolling_summary, summary_up_to_msg_id

    opt detected_struggle.is_struggle == true
        API->>DB: INSERT interaction_logs (source_type='chat_struggle', error_context)
        API->>C5: POST /ai/mastery/predict (trigger_event='chat_struggle')
        C5-->>API: Updated topic_mastery + deduplicated notifications
        API->>DB: UPSERT topic_mastery & INSERT notifications ON CONFLICT DO NOTHING
    end

    API-->>UI: Assistant answer + clickable [Lecture, Slide] & WebP figure signed URLs
    Student->>UI: Click [Lecture 4, Slide 7] badge
    UI->>UI: Client pdf.js jumps directly to Slide 7 (<150ms)
```

---

## 3. `SD-3` — Closed-Loop Practice, Two-Tier Mastery, Deduplicated Triage & Global Coach (`C4` $\rightarrow$ `C5` $\rightarrow$ `C3`)

Traces how Level-2 quiz/flashcard telemetry updates the **Shared Student Brain** in `<50 ms` on CPU, triggers deduplicated alerts via `dedupe_key`, and informs the Level-1 **Global AI Study Coach** with live profile mutation.

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant UI as Study Studio & Global Dashboard
    participant API as FastAPI Cloud API
    participant DB as Supabase Postgres (Shared Student Brain)
    participant C5 as CPU Mastery & Triage Engine C5 (<50ms)
    participant C3 as Global AI Study Coach C3

    Note over Student,C5: Phase A — Level-2 Assessment Telemetry & Two-Tier Mastery Update
    Student->>UI: Complete Bloom MCQ Quiz (C4) or Review FSRS-6 Flashcard
    UI->>API: POST /api/v1/quizzes/{id}/submit (answers, response_time_ms)
    API->>DB: UPDATE quizzes/quiz_questions & INSERT interaction_logs (bloom_level, error_context)
    API->>DB: Fetch topic telemetry, FSRS retrievability, topic_dependencies & exam_date
    API->>C5: POST /ai/mastery/predict (C5Request: trigger_event='quiz_submission')

    alt attempts_count < 5 (Cold-Start Tier)
        C5->>C5: Compute BKT + FSRS-6 retrievability (predictor_source='bkt_coldstart')
    else attempts_count >= 5 (Trained ML Tier)
        C5->>C5: Run LightGBM Classifier + TreeSHAP top-3 reasons (predictor_source='ml_model')
    end

    C5->>C5: Propagate prerequisite risk across topic_dependencies -> priority_score
    C5->>C5: Evaluate triage rules & build triggered_notifications[] with dedupe_key
    C5-->>API: C5Response (topic_predictions[], triggered_notifications[])
    API->>DB: UPSERT topic_mastery (status, effective_mastery_pct, shap_reasons_json)
    API->>DB: INSERT notifications ON CONFLICT (user_id, dedupe_key) DO NOTHING
    API-->>UI: Graded breakdown + updated mastery badge + unread notification count

    Note over Student,C3: Phase B — Level-1 Cross-Subject Global AI Study Coach & Profile Mutation
    Student->>UI: Open Global Coach ("I have 45m/day & want visual steps — plan tonight")
    UI->>API: POST /api/v1/chats/coach/{session_id}/messages
    API->>DB: Read Global Brain Snapshot (user_profiles, all notebooks, topic_mastery, SHAP, errors)
    API->>C3: POST /ai/coach/chat (C3Request)
    C3-->>API: C3Response (study plan, profile_updates, clickable actions[])
    opt profile_updates.applied == true
        API->>DB: UPDATE user_profiles SET daily_study_minutes=45, learning_style='visual'
    end
    API->>DB: INSERT chat_messages (actions_json) & UPDATE chat_sessions.rolling_summary
    API-->>UI: Prioritized 45m plan + "Profile Updated" chip + deep recovery quiz links
```
