# UML Class Diagram — Domain Entities & Core Cloud Services

**Diagram ID:** `SS-DIAG-04`  
**Source Alignment:** `02_SUPABASE_SCHEMA.sql` (14 Domain Entities) and `03_API_AND_AI_CONTRACTS.md` (`C1`–`C5` & FastAPI Service Layer)  

---

## 1. System Class Diagram (`DomainEntities` & `CoreServices`)

```mermaid
classDiagram
    direction TB

    namespace DomainEntities {
        class UserProfile {
            +uuid user_id
            +text full_name
            +text major
            +text timezone
            +text learning_style
            +text explanation_depth
            +int daily_study_minutes
            +text preferred_difficulty
            +text custom_ai_notes
            +boolean onboarding_completed
            +timestamptz updated_at
            +completeOnboarding() void
            +applyCoachPatch(patch) void
        }

        class Notebook {
            +uuid id
            +uuid user_id
            +text title
            +text course_code
            +date exam_date
            +numeric priority_weight
            +text color
            +timestamptz created_at
            +daysUntilExam() int
        }

        class Lecture {
            +uuid id
            +uuid notebook_id
            +uuid user_id
            +int number
            +text title
            +text storage_path
            +bigint file_size_bytes
            +text status
            +text ingestion_mode
            +int slides_count
            +int processed_pages
            +int pending_vision_pages
            +int figure_count
            +canUpgradeVision() boolean
        }

        class DocumentChunk {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +uuid lecture_id
            +int page_num
            +int chunk_index
            +text source_tag
            +text content
            +tsvector tsv
            +halfvec_384 embedding
            +text figure_storage_path
            +text_array concept_tags
        }

        class ChatSession {
            +uuid id
            +uuid user_id
            +text scope
            +uuid notebook_id
            +text title
            +text rolling_summary
            +uuid summary_up_to_msg_id
            +timestamptz updated_at
        }

        class ChatMessage {
            +uuid id
            +uuid session_id
            +uuid user_id
            +text role
            +text content
            +jsonb citations_json
            +jsonb actions_json
            +numeric grounding_score
            +timestamptz created_at
        }

        class Quiz {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +uuid lecture_id
            +text title
            +text target_topic
            +text difficulty_mode
            +numeric score_pct
            +timestamptz completed_at
        }

        class QuizQuestion {
            +uuid id
            +uuid quiz_id
            +uuid user_id
            +text question_text
            +jsonb options_json
            +int correct_index
            +int user_selected_index
            +text explanation
            +text topic_key
            +text bloom_level
            +text source_ref
            +int response_time_ms
        }

        class FlashcardDeck {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +uuid lecture_id
            +text title
            +text target_topic
            +timestamptz created_at
        }

        class Flashcard {
            +uuid id
            +uuid deck_id
            +uuid user_id
            +text front
            +text back
            +text topic_key
            +text source_ref
            +jsonb fsrs_state_json
            +timestamptz due_at
            +numeric stability
            +numeric difficulty
            +int reps
            +int lapses
        }

        class InteractionLog {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +text topic_key
            +text source_type
            +uuid source_item_id
            +boolean is_correct
            +int rating
            +text bloom_level
            +int response_time_ms
            +numeric fsrs_retrievability
            +text error_context
            +timestamptz created_at
        }

        class TopicMastery {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +text topic_key
            +text display_name
            +numeric bkt_mastery
            +numeric ml_weakness_prob
            +numeric effective_mastery_pct
            +numeric fsrs_avg_retrievability
            +text status
            +text predictor_source
            +int attempts_count
            +jsonb shap_reasons_json
            +numeric priority_score
        }

        class TopicDependency {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +text prerequisite_topic_key
            +text dependent_topic_key
            +numeric confidence
        }

        class Notification {
            +uuid id
            +uuid user_id
            +uuid notebook_id
            +text topic_key
            +text notif_type
            +text severity
            +text title
            +text message
            +text action_url
            +text dedupe_key
            +boolean is_read
        }
    }

    namespace CoreServices {
        class AuthMiddleware {
            +verifySupabaseJwt(bearerToken) uuid
            +enforceRlsContext(userId) void
        }

        class AIProviderRouter {
            +text activeProviderMode
            +int tunnelTimeoutMs
            +dispatchHeavyAI(contractId, payload) ProviderResult
            +tripCircuitBreakerToApi(reason) ProviderMeta
        }

        class VisionServiceC1 {
            +filterTemplateLogos(pdfDoc) LogoFilterStats
            +parseLayoutAndFormulas(pdfDoc) ChunkList
            +cropFiguresToWebP(page, bbox) text
            +extract(req) C1Response
        }

        class HybridRAGServiceC2 {
            +numeric rerankGateThreshold
            +rewriteFollowUpQuery(history, msg) text
            +hybridSearchRRF(userId, notebookId, queryVec) ChunkList
            +rerankAndGate(candidates) numeric
            +chat(req) C2Response
        }

        class GlobalCoachServiceC3 {
            +buildGlobalBrainSnapshot(userId) BrainSnapshot
            +validateProfilePatch(patch) ProfileUpdates
            +chat(req) C3Response
        }

        class StudioGeneratorC4 {
            +calibrateBloomDistribution(mastery) BloomMix
            +filterSemanticDistractors(questions) QuestionList
            +initFsrs6Cards(cards) FlashcardList
            +generate(req) C4Response
        }

        class MasteryPredictorC5 {
            +int coldStartThreshold
            +computeBktColdStart(logs, fsrs) numeric
            +predictLightGbmWithTreeShap(features) MlPrediction
            +propagatePrerequisiteRisk(graph, mastery) numeric
            +predict(req) C5Response
        }

        class NotificationDispatcher {
            +buildDedupeKey(type, notebookId, topicKey, week) text
            +upsertDeduplicatedAlerts(userId, alerts) int
            +markAsRead(userId, notificationId) void
        }

        class StorageCleanupService {
            +text bucketName
            +issueSignedAssetUrl(storagePath, ttlSec) text
            +purgeLecturePrefix(userId, notebookId, lectureId) int
            +purgeNotebookPrefix(userId, notebookId) int
        }
    }

    %% Domain Entity Multiplicities (Mirroring 02_SUPABASE_SCHEMA.sql)
    UserProfile "1" *-- "0..*" Notebook : owns
    UserProfile "1" *-- "0..*" ChatSession : holds
    UserProfile "1" *-- "0..*" Notification : receives
    Notebook "1" *-- "0..*" Lecture : contains
    Notebook "1" *-- "0..*" ChatSession : scopes_subject
    Notebook "1" *-- "0..*" Quiz : assesses
    Notebook "1" *-- "0..*" FlashcardDeck : schedules
    Notebook "1" *-- "0..*" InteractionLog : records
    Notebook "1" *-- "0..*" TopicMastery : tracks
    Notebook "1" *-- "0..*" TopicDependency : maps_dag
    Lecture "1" *-- "0..*" DocumentChunk : indexes
    ChatSession "1" *-- "0..*" ChatMessage : logs
    Quiz "1" *-- "1..*" QuizQuestion : comprises
    FlashcardDeck "1" *-- "1..*" Flashcard : groups
    TopicDependency "0..*" --> "2" TopicMastery : links_prereq_to_dependent

    %% Service Orchestration Dependencies
    VisionServiceC1 --> AIProviderRouter : routes_vlm
    VisionServiceC1 --> StorageCleanupService : stores_webp
    VisionServiceC1 ..> Lecture : updates
    VisionServiceC1 ..> DocumentChunk : populates
    VisionServiceC1 ..> TopicDependency : discovers
    HybridRAGServiceC2 --> AIProviderRouter : routes_llm
    HybridRAGServiceC2 ..> DocumentChunk : queries_hybrid
    HybridRAGServiceC2 ..> ChatSession : updates_memory
    GlobalCoachServiceC3 --> AIProviderRouter : routes_llm
    GlobalCoachServiceC3 ..> UserProfile : mutates_live
    StudioGeneratorC4 --> AIProviderRouter : routes_llm
    StudioGeneratorC4 ..> Quiz : creates
    StudioGeneratorC4 ..> FlashcardDeck : creates
    MasteryPredictorC5 ..> InteractionLog : aggregates
    MasteryPredictorC5 ..> TopicMastery : computes_shap
    MasteryPredictorC5 --> NotificationDispatcher : triggers_triage
    NotificationDispatcher ..> Notification : upserts_deduped
    StorageCleanupService ..> Lecture : cleans_assets_before_delete
    AuthMiddleware ..> UserProfile : enforces_uid
```

---

## 2. Architectural Separation of Concerns

- **Stateless Pure-Contract AI Services (`VisionServiceC1` – `MasteryPredictorC5`):** Accept and emit strictly typed `C1`–`C5` contract objects (`03_API_AND_AI_CONTRACTS.md`). Heavy generative calls (`C1`–`C4`) delegate transport and 3-second circuit-breaker fallback to `AIProviderRouter`, whereas `MasteryPredictorC5` runs deterministically in `<50 ms` on FastAPI CPU.
- **Quota & Multi-Tenant Guardians (`AuthMiddleware`, `StorageCleanupService`, `NotificationDispatcher`):** Enforce JWT/RLS `auth.uid() = user_id` isolation, purge private `lecture-assets` prefixes before relational deletes to protect the 1 GB Storage ceiling, and enforce idempotent `UNIQUE(user_id, dedupe_key)` alert delivery.
