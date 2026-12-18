# Entity-Relationship Diagram (ERD) — 14-Table Multi-Tenant Supabase Schema

**Diagram ID:** `SS-DIAG-05`  
**Source Alignment:** `02_SUPABASE_SCHEMA.sql` (1-to-1 match across all 14 `public` tables + `auth.users`)  

---

## 1. Physical PostgreSQL + `pgvector` ERD (GitHub-Safe Mermaid Types)

> **Type Notation Note:** For GitHub Mermaid parser compatibility, `halfvec(384)` is denoted `halfvec_384` and `TEXT[]` is denoted `text_array`. Exact SQL DDL constraints (`CHECK`, `GENERATED ALWAYS AS tsvector`, HNSW/GIN indexes) are defined in `02_SUPABASE_SCHEMA.sql`.

```mermaid
erDiagram
    auth_users ||--|| user_profiles : "handle_new_user trigger (CASCADE)"
    auth_users ||--o{ notebooks : "owns (CASCADE)"
    auth_users ||--o{ chat_sessions : "owns (CASCADE)"
    auth_users ||--o{ notifications : "receives (CASCADE)"

    notebooks ||--o{ lectures : "contains (CASCADE)"
    notebooks ||--o{ document_chunks : "scopes_hybrid_index (CASCADE)"
    notebooks |o--o{ chat_sessions : "subject_scope_nullable_global (CASCADE)"
    notebooks ||--o{ quizzes : "scopes (CASCADE)"
    notebooks ||--o{ flashcard_decks : "scopes (CASCADE)"
    notebooks ||--o{ interaction_logs : "logs_telemetry (CASCADE)"
    notebooks ||--o{ topic_mastery : "tracks_mastery (CASCADE)"
    notebooks ||--o{ topic_dependencies : "defines_prereq_dag (CASCADE)"
    notebooks |o--o{ notifications : "contextualizes (CASCADE)"

    lectures ||--o{ document_chunks : "chunks_and_figures (CASCADE)"
    lectures |o--o{ quizzes : "optional_lecture_filter (CASCADE)"
    lectures |o--o{ flashcard_decks : "optional_lecture_filter (CASCADE)"

    chat_sessions ||--o{ chat_messages : "contains_turns (CASCADE)"
    chat_messages |o--o| chat_sessions : "summary_up_to_msg_id (SET NULL)"

    quizzes ||--|{ quiz_questions : "contains_4opt_mcqs (CASCADE)"
    flashcard_decks ||--|{ flashcards : "contains_fsrs6_cards (CASCADE)"

    auth_users {
        uuid id PK
        text email UK
        jsonb raw_user_meta_data
        timestamptz created_at
    }

    user_profiles {
        uuid user_id PK,FK "auth.users(id)"
        text full_name
        text major
        text timezone
        text learning_style "visual|conceptual|example_driven|concise"
        text explanation_depth "introductory|standard|rigorous"
        int daily_study_minutes "10..720"
        text preferred_difficulty "easy|medium|hard|adaptive"
        text custom_ai_notes
        boolean onboarding_completed
        timestamptz updated_at
    }

    notebooks {
        uuid id PK
        uuid user_id FK
        text title
        text course_code
        date exam_date
        numeric priority_weight "0.01..5.00"
        text color
        timestamptz created_at
        timestamptz updated_at
    }

    lectures {
        uuid id PK
        uuid notebook_id FK,UK
        uuid user_id FK
        int number UK "unique per notebook"
        text title
        text file_name
        text storage_path UK
        bigint file_size_bytes "<= 20971520 (20MB)"
        text status "queued|processing|paused|ready|failed"
        text ingestion_mode "fast|full_vision"
        int slides_count
        int processed_pages
        int pending_vision_pages
        int figure_count
        text stage_detail
        text error_message
        timestamptz created_at
    }

    document_chunks {
        uuid id PK
        uuid user_id FK
        uuid notebook_id FK
        uuid lecture_id FK,UK
        int page_num UK
        int chunk_index UK
        text source_tag "[Lecture N, Slide M]"
        text content
        tsvector tsv "GENERATED ALWAYS GIN"
        halfvec_384 embedding "HNSW halfvec_cosine_ops"
        text figure_storage_path "nullable WebP path"
        text_array concept_tags
    }

    chat_sessions {
        uuid id PK
        uuid user_id FK
        text scope "global|subject"
        uuid notebook_id FK "NULL when global"
        text title
        text rolling_summary
        uuid summary_up_to_msg_id FK "ON DELETE SET NULL"
        timestamptz updated_at
    }

    chat_messages {
        uuid id PK
        uuid session_id FK
        uuid user_id FK
        text role "user|assistant|system"
        text content
        jsonb citations_json
        jsonb actions_json
        numeric grounding_score "0.0000..1.0000"
        timestamptz created_at
    }

    quizzes {
        uuid id PK
        uuid user_id FK
        uuid notebook_id FK
        uuid lecture_id FK "nullable topic quiz"
        text title
        text target_topic
        text difficulty_mode "easy|medium|hard|adaptive"
        numeric score_pct
        timestamptz completed_at
        timestamptz created_at
    }

    quiz_questions {
        uuid id PK
        uuid quiz_id FK
        uuid user_id FK
        text question_text
        jsonb options_json "4 options"
        int correct_index "0..3"
        int user_selected_index "0..3"
        text explanation
        text topic_key
        text bloom_level "recall|understanding|application"
        text source_ref
        int response_time_ms
    }

    flashcard_decks {
        uuid id PK
        uuid user_id FK
        uuid notebook_id FK
        uuid lecture_id FK "nullable topic deck"
        text title
        text target_topic
        timestamptz created_at
    }

    flashcards {
        uuid id PK
        uuid deck_id FK
        uuid user_id FK
        text front
        text back
        text topic_key
        text source_ref
        jsonb fsrs_state_json
        timestamptz due_at
        numeric stability
        numeric difficulty
        int reps
        int lapses
        timestamptz last_reviewed_at
    }

    interaction_logs {
        uuid id PK
        uuid user_id FK
        uuid notebook_id FK
        text topic_key
        text source_type "quiz|flashcard|chat_struggle"
        uuid source_item_id
        boolean is_correct
        int rating "1..4 FSRS"
        text bloom_level "recall|understanding|application"
        int response_time_ms
        numeric fsrs_retrievability
        text error_context
        timestamptz created_at
    }

    topic_mastery {
        uuid id PK
        uuid user_id FK,UK
        uuid notebook_id FK,UK
        text topic_key UK
        text display_name
        numeric bkt_mastery
        numeric ml_weakness_prob
        numeric effective_mastery_pct
        numeric fsrs_avg_retrievability
        text status "unassessed|weak|building|strong"
        text predictor_source "bkt_coldstart|ml_model"
        int attempts_count
        jsonb shap_reasons_json
        numeric priority_score
        timestamptz last_practiced_at
        timestamptz updated_at
    }

    topic_dependencies {
        uuid id PK
        uuid user_id FK,UK
        uuid notebook_id FK,UK
        text prerequisite_topic_key UK
        text dependent_topic_key UK
        numeric confidence "0.000..1.000"
        timestamptz created_at
    }

    notifications {
        uuid id PK
        uuid user_id FK,UK
        uuid notebook_id FK
        text topic_key
        text notif_type "exam_danger|memory_decay|curriculum_imbalance|milestone"
        text severity "low|medium|high|critical"
        text title
        text message
        text action_url
        text dedupe_key UK "UNIQUE(user_id, dedupe_key)"
        boolean is_read
        timestamptz created_at
    }
```

---

## 2. Multi-Tenant RLS, Index Footprint & Storage Cleanup Governance

1. **Universal Row-Level Security (`NFR-2`):** Every one of the 14 `public` tables carries a direct `user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE` column with `ENABLE ROW LEVEL SECURITY` and policy `USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id)`. Denormalizing `user_id` onto child tables (`quiz_questions`, `flashcards`, `chat_messages`, `document_chunks`) enables O(1) index-backed RLS filtering without expensive multi-hop policy joins.
2. **500 MB Free-Tier Vector Efficiency (`NFR-3`):** `document_chunks.embedding` uses 16-bit `halfvec(384)` (`768 B/vector`) paired with HNSW (`halfvec_cosine_ops`) and GIN (`tsv tsvector`), reducing vector storage 8x compared to 1536-d `float32` while preserving full Hybrid RRF precision.
3. **Mandatory Private Storage Cascade Cleanup (`lecture-assets`):** Because PostgreSQL foreign-key `ON DELETE CASCADE` does not purge objects in `storage.objects`, `DELETE /api/v1/lectures/{id}` and `DELETE /api/v1/notebooks/{id}` always purge `{user_id}/{notebook_id}/{lecture_id}/*` (raw PDF + cropped WebP figures) via `StorageCleanupService` prior to committing relational deletes.
