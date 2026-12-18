-- =============================================================================
-- SmartStudy Cloud AI Platform — Multi-Tenant PostgreSQL + pgvector Schema
-- Document ID : SS-PLAN-02 (Documentation & ERD Blueprint — DO NOT AUTO-RUN)
-- Target DB   : Supabase PostgreSQL 15+ ($0 Free Tier: 500 MB DB / 1 GB Storage)
-- Embeddings  : BAAI/bge-small-en-v1.5 stored as halfvec(384) (768 bytes/chunk)
-- Isolation   : Strict Row-Level Security (auth.uid() = user_id) on ALL 14 tables
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 0. EXTENSIONS & SHARED TIMESTAMP HELPER
-- -----------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE OR REPLACE FUNCTION public.touch_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- -----------------------------------------------------------------------------
-- 1. user_profiles
-- Living learner profile powering Level-1 Global Coach & Level-2 Tutor adaptation.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.user_profiles (
    user_id               UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name             TEXT,
    major                 TEXT,
    timezone              TEXT NOT NULL DEFAULT 'UTC',
    learning_style        TEXT NOT NULL DEFAULT 'conceptual'
                          CHECK (learning_style IN ('visual', 'conceptual', 'example_driven', 'concise')),
    explanation_depth     TEXT NOT NULL DEFAULT 'standard'
                          CHECK (explanation_depth IN ('introductory', 'standard', 'rigorous')),
    daily_study_minutes   INT NOT NULL DEFAULT 60
                          CHECK (daily_study_minutes BETWEEN 10 AND 720),
    preferred_difficulty  TEXT NOT NULL DEFAULT 'adaptive'
                          CHECK (preferred_difficulty IN ('easy', 'medium', 'hard', 'adaptive')),
    custom_ai_notes       TEXT NOT NULL DEFAULT '',
    onboarding_completed  BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_user_profiles_updated_at
BEFORE UPDATE ON public.user_profiles
FOR EACH ROW EXECUTE FUNCTION public.touch_updated_at();

-- -----------------------------------------------------------------------------
-- 2. notebooks
-- Per-course workspace container with exam countdown & curriculum weight.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.notebooks (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    title            TEXT NOT NULL CHECK (char_length(btrim(title)) > 0),
    course_code      TEXT,
    exam_date        DATE,
    priority_weight  NUMERIC(4,2) NOT NULL DEFAULT 1.00
                     CHECK (priority_weight > 0.00 AND priority_weight <= 5.00),
    color            TEXT NOT NULL DEFAULT '#4F46E5',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_notebooks_updated_at
BEFORE UPDATE ON public.notebooks
FOR EACH ROW EXECUTE FUNCTION public.touch_updated_at();

-- -----------------------------------------------------------------------------
-- 3. lectures
-- Uploaded PDF source metadata & real-time multimodal ingestion progress.
-- Enforces 20 MB (20,971,520 bytes) per-PDF upload cap for free-tier headroom.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.lectures (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    notebook_id           UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    user_id               UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    number                INT NOT NULL CHECK (number >= 1),
    title                 TEXT NOT NULL CHECK (char_length(btrim(title)) > 0),
    file_name             TEXT NOT NULL,
    storage_path          TEXT NOT NULL UNIQUE,
    file_size_bytes       BIGINT NOT NULL
                          CHECK (file_size_bytes > 0 AND file_size_bytes <= 20971520),
    status                TEXT NOT NULL DEFAULT 'queued'
                          CHECK (status IN ('queued', 'processing', 'paused', 'ready', 'failed')),
    ingestion_mode        TEXT NOT NULL DEFAULT 'fast'
                          CHECK (ingestion_mode IN ('fast', 'full_vision')),
    slides_count          INT NOT NULL DEFAULT 0 CHECK (slides_count >= 0),
    processed_pages       INT NOT NULL DEFAULT 0 CHECK (processed_pages >= 0),
    pending_vision_pages  INT NOT NULL DEFAULT 0 CHECK (pending_vision_pages >= 0),
    figure_count          INT NOT NULL DEFAULT 0 CHECK (figure_count >= 0),
    stage_detail          TEXT,
    error_message         TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_lectures_notebook_number UNIQUE (notebook_id, number),
    CONSTRAINT chk_lectures_processed_le_slides CHECK (slides_count = 0 OR processed_pages <= slides_count)
);

-- -----------------------------------------------------------------------------
-- 4. document_chunks
-- Hybrid Search store: 16-bit halfvec(384) dense vector + generated tsvector FTS
-- + optional WebP cropped figure reference & VLM-extracted concept tags.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.document_chunks (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id              UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id          UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    lecture_id           UUID NOT NULL REFERENCES public.lectures(id) ON DELETE CASCADE,
    page_num             INT NOT NULL CHECK (page_num >= 1),
    chunk_index          INT NOT NULL CHECK (chunk_index >= 0),
    source_tag           TEXT NOT NULL,
    content              TEXT NOT NULL CHECK (char_length(btrim(content)) > 0),
    tsv                  tsvector GENERATED ALWAYS AS (
                             to_tsvector('english', coalesce(source_tag, '') || ' ' || coalesce(content, ''))
                         ) STORED,
    embedding            halfvec(384),
    figure_storage_path  TEXT,
    concept_tags         TEXT[] NOT NULL DEFAULT '{}'::TEXT[],
    CONSTRAINT uq_document_chunks_loc UNIQUE (lecture_id, page_num, chunk_index)
);

-- -----------------------------------------------------------------------------
-- 5. chat_sessions
-- Unified chat container for Level-1 Global Coach ('global') & Level-2 Tutor ('subject').
-- Supports persistent Two-Layer Memory via rolling_summary + summary_up_to_msg_id.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.chat_sessions (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id               UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    scope                 TEXT NOT NULL CHECK (scope IN ('global', 'subject')),
    notebook_id           UUID REFERENCES public.notebooks(id) ON DELETE CASCADE,
    title                 TEXT NOT NULL DEFAULT 'New Study Conversation',
    rolling_summary       TEXT NOT NULL DEFAULT '',
    summary_up_to_msg_id  UUID,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_chat_sessions_scope_notebook CHECK (
        (scope = 'global' AND notebook_id IS NULL)
        OR (scope = 'subject' AND notebook_id IS NOT NULL)
    )
);

CREATE TRIGGER trg_chat_sessions_updated_at
BEFORE UPDATE ON public.chat_sessions
FOR EACH ROW EXECUTE FUNCTION public.touch_updated_at();

-- -----------------------------------------------------------------------------
-- 6. chat_messages
-- Individual conversational turns with slide/figure citations, structured Coach
-- actions, and Cross-Encoder Anti-Hallucination grounding_score.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.chat_messages (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id       UUID NOT NULL REFERENCES public.chat_sessions(id) ON DELETE CASCADE,
    user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    role             TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content          TEXT NOT NULL,
    citations_json   JSONB NOT NULL DEFAULT '[]'::JSONB,
    actions_json     JSONB NOT NULL DEFAULT '[]'::JSONB,
    grounding_score  NUMERIC(5,4)
                     CHECK (grounding_score IS NULL OR (grounding_score >= 0.0000 AND grounding_score <= 1.0000)),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Link chat_sessions.summary_up_to_msg_id safely to chat_messages(id)
ALTER TABLE public.chat_sessions
    ADD CONSTRAINT fk_chat_sessions_summary_msg
    FOREIGN KEY (summary_up_to_msg_id)
    REFERENCES public.chat_messages(id)
    ON DELETE SET NULL;

-- -----------------------------------------------------------------------------
-- 7. quizzes
-- Adaptive assessment header scoped to an entire notebook, lecture, or weak topic.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.quizzes (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id      UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    lecture_id       UUID REFERENCES public.lectures(id) ON DELETE CASCADE,
    title            TEXT NOT NULL,
    target_topic     TEXT,
    difficulty_mode  TEXT NOT NULL DEFAULT 'adaptive'
                     CHECK (difficulty_mode IN ('easy', 'medium', 'hard', 'adaptive')),
    score_pct        NUMERIC(5,2)
                     CHECK (score_pct IS NULL OR (score_pct >= 0.00 AND score_pct <= 100.00)),
    completed_at     TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 8. quiz_questions
-- 4-option MCQs tagged with Bloom's Taxonomy level, slide provenance, and latency.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.quiz_questions (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    quiz_id              UUID NOT NULL REFERENCES public.quizzes(id) ON DELETE CASCADE,
    user_id              UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    question_text        TEXT NOT NULL,
    options_json         JSONB NOT NULL
                         CHECK (jsonb_typeof(options_json) = 'array' AND jsonb_array_length(options_json) = 4),
    correct_index        INT NOT NULL CHECK (correct_index BETWEEN 0 AND 3),
    user_selected_index  INT CHECK (user_selected_index IS NULL OR (user_selected_index BETWEEN 0 AND 3)),
    explanation          TEXT NOT NULL,
    topic_key            TEXT NOT NULL,
    bloom_level          TEXT NOT NULL
                         CHECK (bloom_level IN ('recall', 'understanding', 'application')),
    source_ref           TEXT NOT NULL,
    response_time_ms     INT CHECK (response_time_ms IS NULL OR response_time_ms >= 0)
);

-- -----------------------------------------------------------------------------
-- 9. flashcard_decks
-- Deck grouping generated FSRS-6 active-recall cards by lecture or weak topic.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.flashcard_decks (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id   UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    lecture_id    UUID REFERENCES public.lectures(id) ON DELETE CASCADE,
    title         TEXT NOT NULL,
    target_topic  TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 10. flashcards
-- Individual FSRS-6 spaced-repetition items with live memory stability & due_at.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.flashcards (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deck_id           UUID NOT NULL REFERENCES public.flashcard_decks(id) ON DELETE CASCADE,
    user_id           UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    front             TEXT NOT NULL,
    back              TEXT NOT NULL,
    topic_key         TEXT NOT NULL,
    source_ref        TEXT NOT NULL,
    fsrs_state_json   JSONB NOT NULL DEFAULT '{}'::JSONB,
    due_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    stability         NUMERIC(10,4) NOT NULL DEFAULT 0.0000 CHECK (stability >= 0.0000),
    difficulty        NUMERIC(6,4) NOT NULL DEFAULT 5.0000 CHECK (difficulty >= 0.0000 AND difficulty <= 10.0000),
    reps              INT NOT NULL DEFAULT 0 CHECK (reps >= 0),
    lapses            INT NOT NULL DEFAULT 0 CHECK (lapses >= 0),
    last_reviewed_at  TIMESTAMPTZ
);

-- -----------------------------------------------------------------------------
-- 11. interaction_logs
-- Granular behavioral & error telemetry feeding the Two-Tier Mastery Predictor
-- and injecting mistake context into the Subject Tutor & Global Study Coach.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.interaction_logs (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id              UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id          UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    topic_key            TEXT NOT NULL,
    source_type          TEXT NOT NULL
                         CHECK (source_type IN ('quiz', 'flashcard', 'chat_struggle')),
    source_item_id       UUID,
    is_correct           BOOLEAN,
    rating               INT CHECK (rating IS NULL OR (rating BETWEEN 1 AND 4)),
    bloom_level          TEXT CHECK (bloom_level IS NULL OR bloom_level IN ('recall', 'understanding', 'application')),
    response_time_ms     INT CHECK (response_time_ms IS NULL OR response_time_ms >= 0),
    fsrs_retrievability  NUMERIC(5,4)
                         CHECK (fsrs_retrievability IS NULL OR (fsrs_retrievability >= 0.0000 AND fsrs_retrievability <= 1.0000)),
    error_context        TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 12. topic_mastery
-- Materialized Two-Tier Knowledge Tracing state (BKT cold-start -> LightGBM ML)
-- with human-readable SHAP explanations and prerequisite-adjusted priority_score.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.topic_mastery (
    id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                  UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id              UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    topic_key                TEXT NOT NULL,
    display_name             TEXT NOT NULL,
    bkt_mastery              NUMERIC(5,4) NOT NULL DEFAULT 0.1500
                             CHECK (bkt_mastery >= 0.0000 AND bkt_mastery <= 1.0000),
    ml_weakness_prob         NUMERIC(5,4)
                             CHECK (ml_weakness_prob IS NULL OR (ml_weakness_prob >= 0.0000 AND ml_weakness_prob <= 1.0000)),
    effective_mastery_pct    NUMERIC(5,2) NOT NULL DEFAULT 0.00
                             CHECK (effective_mastery_pct >= 0.00 AND effective_mastery_pct <= 100.00),
    fsrs_avg_retrievability  NUMERIC(5,4)
                             CHECK (fsrs_avg_retrievability IS NULL OR (fsrs_avg_retrievability >= 0.0000 AND fsrs_avg_retrievability <= 1.0000)),
    status                   TEXT NOT NULL DEFAULT 'unassessed'
                             CHECK (status IN ('unassessed', 'weak', 'building', 'strong')),
    predictor_source         TEXT NOT NULL DEFAULT 'bkt_coldstart'
                             CHECK (predictor_source IN ('bkt_coldstart', 'ml_model')),
    attempts_count           INT NOT NULL DEFAULT 0 CHECK (attempts_count >= 0),
    shap_reasons_json        JSONB NOT NULL DEFAULT '[]'::JSONB,
    priority_score           NUMERIC(6,2) NOT NULL DEFAULT 0.00
                             CHECK (priority_score >= 0.00 AND priority_score <= 100.00),
    last_practiced_at        TIMESTAMPTZ,
    updated_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_topic_mastery_user_nb_topic UNIQUE (user_id, notebook_id, topic_key)
);

CREATE TRIGGER trg_topic_mastery_updated_at
BEFORE UPDATE ON public.topic_mastery
FOR EACH ROW EXECUTE FUNCTION public.touch_updated_at();

-- -----------------------------------------------------------------------------
-- 13. topic_dependencies
-- Directed prerequisite graph edges extracted during ingestion for risk propagation.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.topic_dependencies (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id             UUID NOT NULL REFERENCES public.notebooks(id) ON DELETE CASCADE,
    prerequisite_topic_key  TEXT NOT NULL,
    dependent_topic_key     TEXT NOT NULL,
    confidence              NUMERIC(4,3) NOT NULL DEFAULT 0.800
                            CHECK (confidence >= 0.000 AND confidence <= 1.000),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_topic_dep_no_self_loop CHECK (prerequisite_topic_key <> dependent_topic_key),
    CONSTRAINT uq_topic_dependencies_edge UNIQUE (
        user_id, notebook_id, prerequisite_topic_key, dependent_topic_key
    )
);

-- -----------------------------------------------------------------------------
-- 14. notifications
-- Event-driven proactive triage alerts deduplicated strictly via (user_id, dedupe_key).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.notifications (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    notebook_id  UUID REFERENCES public.notebooks(id) ON DELETE CASCADE,
    topic_key    TEXT,
    notif_type   TEXT NOT NULL
                 CHECK (notif_type IN ('exam_danger', 'memory_decay', 'curriculum_imbalance', 'milestone')),
    severity     TEXT NOT NULL DEFAULT 'medium'
                 CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    title        TEXT NOT NULL,
    message      TEXT NOT NULL,
    action_url   TEXT,
    dedupe_key   TEXT NOT NULL,
    is_read      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_notifications_user_dedupe UNIQUE (user_id, dedupe_key)
);

-- =============================================================================
-- PERFORMANCE & HYBRID SEARCH INDEXES
-- =============================================================================

-- 1. HNSW approximate nearest-neighbor index on 16-bit halfvec(384) cosine distance
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding_hnsw
    ON public.document_chunks
    USING hnsw (embedding halfvec_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- 2. GIN inverted index on generated tsvector column for Postgres Full-Text Search
CREATE INDEX IF NOT EXISTS idx_document_chunks_tsv_gin
    ON public.document_chunks
    USING gin (tsv);

-- 3. Composite B-tree scoping hybrid retrieval strictly to (user_id, notebook_id)
CREATE INDEX IF NOT EXISTS idx_document_chunks_user_notebook
    ON public.document_chunks (user_id, notebook_id);

-- 4. Composite B-tree accelerating time-ordered behavioral feature extraction per topic
CREATE INDEX IF NOT EXISTS idx_interaction_logs_user_nb_topic_time
    ON public.interaction_logs (user_id, notebook_id, topic_key, created_at DESC);

-- 5. Composite B-tree accelerating due FSRS flashcard queue lookups across decks
CREATE INDEX IF NOT EXISTS idx_flashcards_user_due_at
    ON public.flashcards (user_id, due_at);

-- 6. Composite B-tree accelerating unread notification badge & feed queries
CREATE INDEX IF NOT EXISTS idx_notifications_user_read_time
    ON public.notifications (user_id, is_read, created_at DESC);

-- Supporting operational B-tree indexes for dashboard triage & chat turn loading
CREATE INDEX IF NOT EXISTS idx_topic_mastery_user_priority
    ON public.topic_mastery (user_id, priority_score DESC);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session_created
    ON public.chat_messages (session_id, created_at ASC);

-- =============================================================================
-- STRICT MULTI-TENANT ROW-LEVEL SECURITY (RLS) ON ALL 14 TABLES
-- Every table enforces auth.uid() = user_id for SELECT, INSERT, UPDATE, DELETE.
-- =============================================================================

ALTER TABLE public.user_profiles      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notebooks          ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lectures           ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_chunks    ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quizzes            ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.quiz_questions     ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.flashcard_decks    ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.flashcards         ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.interaction_logs   ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.topic_mastery      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.topic_dependencies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications      ENABLE ROW LEVEL SECURITY;

CREATE POLICY rls_user_profiles_owner ON public.user_profiles
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_notebooks_owner ON public.notebooks
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_lectures_owner ON public.lectures
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_document_chunks_owner ON public.document_chunks
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_chat_sessions_owner ON public.chat_sessions
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_chat_messages_owner ON public.chat_messages
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_quizzes_owner ON public.quizzes
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_quiz_questions_owner ON public.quiz_questions
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_flashcard_decks_owner ON public.flashcard_decks
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_flashcards_owner ON public.flashcards
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_interaction_logs_owner ON public.interaction_logs
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_topic_mastery_owner ON public.topic_mastery
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_topic_dependencies_owner ON public.topic_dependencies
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY rls_notifications_owner ON public.notifications
    FOR ALL TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- =============================================================================
-- AUTHENTICATION TRIGGER: AUTO-PROVISION user_profiles ON SIGNUP
-- =============================================================================

CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    INSERT INTO public.user_profiles (
        user_id,
        full_name,
        onboarding_completed
    )
    VALUES (
        NEW.id,
        COALESCE(
            NEW.raw_user_meta_data ->> 'full_name',
            NEW.raw_user_meta_data ->> 'name',
            split_part(NEW.email, '@', 1)
        ),
        FALSE
    )
    ON CONFLICT (user_id) DO NOTHING;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- =============================================================================
-- SUPABASE PRIVATE STORAGE ARCHITECTURE & MANDATORY CLEANUP SPECIFICATION
-- =============================================================================
/*
  1. PRIVATE BUCKET CONFIGURATION:
     - Bucket ID          : 'lecture-assets'
     - Visibility         : PRIVATE (public = FALSE)
     - Max Upload Size    : 20 MB per object (20,971,520 bytes)
     - Allowed MIME Types : ['application/pdf', 'image/webp']
     - Client PDF Strategy: ZERO full-slide server PNG renders are stored. The React
                            frontend renders PDF pages directly in-browser via pdf.js
                            from short-lived signed URLs (<= 3600s TTL). Only filtered,
                            non-logo diagrams/charts/scans are cropped and stored as
                            compressed WebP images (~25-60 KB each) to stay well within
                            the 1 GB Supabase Free Tier Storage ceiling.

  2. CANONICAL OBJECT PATH CONVENTION:
     - Raw Lecture PDF    : {user_id}/{notebook_id}/{lecture_id}/source.pdf
     - Cropped Figures    : {user_id}/{notebook_id}/{lecture_id}/figures/page_{page_num}_fig_{idx}.webp

  3. STORAGE ROW-LEVEL SECURITY (storage.objects):
     - Policy Rule (SELECT / INSERT / UPDATE / DELETE for role 'authenticated'):
       bucket_id = 'lecture-assets'
       AND (storage.foldername(name))[1] = auth.uid()::text

  4. MANDATORY BACKEND CASCADE STORAGE CLEANUP (CRITICAL QUOTA GUARDRAIL):
     - PostgreSQL ON DELETE CASCADE removes relational rows in public.lectures and
       public.document_chunks, but Supabase Storage objects in storage.objects are NOT
       automatically deleted by relational foreign keys.
     - Therefore, FastAPI DELETE handlers for:
         a) DELETE /api/v1/lectures/{lecture_id}
         b) DELETE /api/v1/notebooks/{notebook_id}
       MUST first list and remove all Storage keys matching prefix:
         - Lecture delete  : '{user_id}/{notebook_id}/{lecture_id}/'
         - Notebook delete : '{user_id}/{notebook_id}/'
       via the Supabase Storage API before committing the SQL DELETE transaction,
       preventing orphaned PDFs or WebP crops from consuming the 1 GB free quota.
*/
