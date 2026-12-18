# SmartStudy Cloud AI Platform — Frozen REST API & Interlocked AI Contracts

**Document ID:** `SS-PLAN-03`  
**Version:** `1.0 (Pass 1 — Spec-First Frozen Interface Specification)`  
**Scope:** Internal/Worker AI Module Contracts (`C1`–`C5`), Public Frontend-to-Backend REST API Catalog, Swappable `AI_PROVIDER` Circuit-Breaker Protocol, and 9-Person Mock-First Rules  

---

## 1. Architectural Role of Frozen Contracts

To eliminate cross-pod bottlenecks across our 9-person team (**4 AI/ML Engineers** + **5 Web/Backend/Cloud Engineers**), SmartStudy Cloud decouples **Application State & UI Orchestration** from **AI/ML Inference** via five frozen JSON contracts (`C1`–`C5`):

1. **Internal Service & Remote Tunnel Parity:** Contracts `C1`–`C4` define the exact Pydantic/JSON boundary whether executed internally via `AI_PROVIDER=api` (free-tier Gemini / Groq / OpenRouter) or forwarded over HTTPS to an on-demand **Kaggle / Google Colab GPU Worker** (`AI_PROVIDER=custom_finetuned`). Contract `C5` executes deterministically in **<50 ms on the FastAPI CPU container** (BKT/FSRS-6 + LightGBM/XGBoost + TreeSHAP).
2. **Standard Provider Execution Metadata (`provider_meta`):** Every `C1`–`C4` response carries a uniform `provider_meta` block so the UI and evaluation logs always know which engine fulfilled the request and whether the **3-second GPU tunnel circuit breaker** auto-fell back to `api` mode:

```json
{
  "requested_provider": "custom_finetuned",
  "provider_used": "api",
  "model_id": "gemini-2.5-flash",
  "fallback_triggered": true,
  "fallback_reason": "gpu_tunnel_timeout_3000ms",
  "latency_ms": 1840
}
```

3. **Standard Error Envelope (All Endpoints):**
```json
{
  "error": {
    "code": "FILE_TOO_LARGE",
    "message": "Uploaded PDF (24.3 MB) exceeds the 20.0 MB free-tier limit.",
    "contract_id": "C1",
    "retryable": false
  }
}
```

---

## 2. Frozen Specifications for the 5 Interlocked AI Contracts (`C1`–`C5`)

### 2.1 `C1: POST /ai/vision/extract` — Layout-Aware Vision & Document Ingestion

**Responsibility:** Parses a lecture PDF (or specific deferred `+Vision` slide numbers), suppresses repeating university template logos via dual `xref` + normalized bounding-box position signatures, crops genuine diagrams/charts/scans as compressed **WebP** assets into `lecture-assets`, extracts structured Markdown/LaTeX/tables + `concept_tags` + `topic_dependencies` via the active VLM, and computes 384-d `BAAI/bge-small-en-v1.5` embeddings for `halfvec(384)` storage.

#### Request Payload (`C1Request`)
```json
{
  "request_id": "req_c1_9f82a104",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "lecture_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "lecture_number": 4,
  "lecture_title": "Convolutional Neural Networks & Receptive Fields",
  "pdf_signed_url": "https://xyz.supabase.co/storage/v1/object/sign/lecture-assets/550e.../source.pdf?token=...",
  "storage_prefix": "550e8400-e29b-41d4-a716-446655440000/7c9e6679-7425-40de-944b-e07fc1f90ae7/3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "ingestion_mode": "full_vision",
  "target_pages": null,
  "existing_notebook_topics": [
    "linear_algebra_convolution",
    "multilayer_perceptrons",
    "backpropagation_chain_rule"
  ],
  "ai_provider_override": null
}
```
*(Note: When upgrading a previously `fast`-indexed lecture via `+Vision`, `ingestion_mode` is `"full_vision"` and `target_pages` passes an explicit integer array such as `[3, 7, 12, 19]`.)*

#### Response Payload (`C1Response`)
```json
{
  "request_id": "req_c1_9f82a104",
  "lecture_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "status": "ready",
  "slides_count": 28,
  "processed_pages": 28,
  "pending_vision_pages": 0,
  "figure_count": 6,
  "logo_filter_stats": {
    "total_embedded_images_scanned": 36,
    "filtered_by_repeat_xref": 28,
    "filtered_by_position_signature": 2,
    "retained_pedagogical_figures": 6
  },
  "chunks": [
    {
      "page_num": 7,
      "chunk_index": 0,
      "source_tag": "[Lecture 4, Slide 7]",
      "content": "### Effective Receptive Field & Dilated Convolutions\nFor kernel size $k$, stride $s$, and dilation rate $d$, the spatial output size is:\n$$O = \\left\\lfloor \\frac{W + 2P - d(k - 1) - 1}{s} \\right\\rfloor + 1$$\n**Diagram Analysis:** Figure compares standard $3\\times 3$ kernel ($d=1$, $3\\times 3$ receptive field) against dilated $3\\times 3$ kernel ($d=2$, $5\\times 5$ receptive field) with identical 9 learnable parameters.",
      "embedding_384": [0.0241, -0.0518, 0.0893, "... (exact length 384 float16-compatible floats)"],
      "figure_storage_path": "550e8400-e29b-41d4-a716-446655440000/7c9e6679-7425-40de-944b-e07fc1f90ae7/3fa85f64-5717-4562-b3fc-2c963f66afa6/figures/page_7_fig_0.webp",
      "concept_tags": [
        "dilated_convolutions",
        "receptive_field_calculation"
      ]
    }
  ],
  "discovered_topics": [
    {
      "topic_key": "receptive_field_calculation",
      "display_name": "Receptive Field & Output Dimension Math"
    },
    {
      "topic_key": "dilated_convolutions",
      "display_name": "Dilated (Atrous) Convolutions"
    }
  ],
  "topic_dependencies": [
    {
      "prerequisite_topic_key": "linear_algebra_convolution",
      "dependent_topic_key": "receptive_field_calculation",
      "confidence": 0.92
    },
    {
      "prerequisite_topic_key": "receptive_field_calculation",
      "dependent_topic_key": "dilated_convolutions",
      "confidence": 0.87
    }
  ],
  "provider_meta": {
    "requested_provider": "custom_finetuned",
    "provider_used": "custom_finetuned",
    "model_id": "qwen3-vl-2b-smartstudy-vision-qlora-v1",
    "fallback_triggered": false,
    "fallback_reason": null,
    "latency_ms": 6420
  }
}
```

---

### 2.2 `C2: POST /ai/rag/chat` — Smart Subject Hybrid RAG Tutor

**Responsibility:** Rewrites conversational follow-up queries, performs user- and notebook-scoped Hybrid Search (`pgvector halfvec(384)` + Postgres `tsvector` FTS fused via RRF), applies Cross-Encoder reranking, enforces the **Anti-Hallucination Gate**, injects **Two-Layer Memory** (`rolling_summary` + recent turns + `user_profiles` + subject weak topics + recent `error_context` mistakes), returns clickable `[Lecture, Slide]` and WebP figure citations, and flags `detected_struggle_topic` when a student repeatedly struggles.

#### Request Payload (`C2Request`)
```json
{
  "request_id": "req_c2_4410bc12",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "session_id": "a1122334-5566-7788-99aa-bbccddeeff00",
  "user_message": "Why didn't the parameter count go up when we expanded it to 5x5 on that slide?",
  "target_slide_filter": null,
  "student_context": {
    "profile": {
      "major": "Computer Engineering",
      "learning_style": "visual",
      "explanation_depth": "standard",
      "preferred_difficulty": "adaptive",
      "custom_ai_notes": "Use concrete matrix dimensions before general formulas."
    },
    "subject_weak_topics": [
      {
        "topic_key": "receptive_field_calculation",
        "effective_mastery_pct": 42.5,
        "top_shap_reason": "2 recent errors on stride/dilation dimension math"
      }
    ],
    "recent_error_contexts": [
      "Confused kernel size k=3 with effective dilated span d*(k-1)+1=5 on Quiz #2 Q4."
    ]
  },
  "conversation_memory": {
    "rolling_summary": "Student reviewed standard 3x3 stride-1 convolution padding rules from Lecture 4 Slides 4-6.",
    "recent_turns": [
      {
        "role": "user",
        "content": "Explain dilated convolutions in Lecture 4."
      },
      {
        "role": "assistant",
        "content": "Dilated convolutions insert spaces (rate d) between kernel weights to widen the field of view [Lecture 4, Slide 7]."
      }
    ]
  }
}
```

#### Response Payload (`C2Response` — Grounded Pass)
```json
{
  "request_id": "req_c2_4410bc12",
  "session_id": "a1122334-5566-7788-99aa-bbccddeeff00",
  "rewritten_search_query": "Lecture 4 dilated convolution 3x3 kernel expanded to 5x5 effective receptive field same 9 learnable parameters",
  "gate_passed": true,
  "grounding_score": 0.9142,
  "assistant_message": "In a dilated $3\\times 3$ convolution with dilation rate $d=2$, you still only store **9 learnable weights** ($3 \\times 3 = 9$) — the extra positions inside the $5\\times 5$ window are fixed zeros (gaps of $d-1 = 1$ pixel) rather than trained parameters [Lecture 4, Slide 7].\n\nNotice how this directly addresses the formula trap from your recent quiz: the physical weight tensor remains $3\\times 3$, while the **effective span** becomes $d(k - 1) + 1 = 2(3 - 1) + 1 = 5$ along each axis [Lecture 4, Slide 7].",
  "citations": [
    {
      "citation_label": "[Lecture 4, Slide 7]",
      "chunk_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
      "lecture_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
      "lecture_number": 4,
      "page_num": 7,
      "rerank_score": 0.9142,
      "snippet": "Figure compares standard 3x3 kernel (d=1) against dilated 3x3 kernel (d=2, 5x5 receptive field) with identical 9 learnable parameters.",
      "figure_storage_path": "550e8400-e29b-41d4-a716-446655440000/7c9e6679-7425-40de-944b-e07fc1f90ae7/3fa85f64-5717-4562-b3fc-2c963f66afa6/figures/page_7_fig_0.webp",
      "figure_signed_url": "https://xyz.supabase.co/storage/v1/object/sign/lecture-assets/.../page_7_fig_0.webp?token=..."
    }
  ],
  "detected_struggle": {
    "is_struggle": false,
    "topic_key": "dilated_convolutions",
    "error_context": null
  },
  "updated_rolling_summary": "Student reviewed standard 3x3 convolution padding (Slides 4-6) and clarified why d=2 dilated 3x3 kernels achieve a 5x5 receptive field while keeping 9 weights (Slide 7).",
  "summary_compressed_turns": 2,
  "provider_meta": {
    "requested_provider": "api",
    "provider_used": "api",
    "model_id": "gemini-2.5-flash",
    "fallback_triggered": false,
    "fallback_reason": null,
    "latency_ms": 1920
  }
}
```

#### Response Payload (`C2Response` — Anti-Hallucination Gate Refusal)
When `grounding_score < RERANK_GATE_THRESHOLD` (default `0.35`):
- `gate_passed` returns `false`, `citations` returns `[]`, and `assistant_message` returns an explicit syllabus-bounded refusal (*"I could not find verifiable evidence about [topic] in your uploaded lectures for this course. Upload the relevant slide deck or ask me about indexed topics such as..."*) with zero ungrounded LLM fabrication.

---

### 2.3 `C3: POST /ai/coach/chat` — Global AI Study Coach & Live Profile Mutator

**Responsibility:** Powers Level-1 cross-subject coaching. Reads `user_profiles`, all enrolled `notebooks` (with `exam_date` countdowns and `priority_weight`), top curriculum-wide weak topics with `shap_reasons_json`, due FSRS flashcard counts, and recent cross-course `error_context` logs. Produces prioritized study plans, applies structured live mutations to `user_profiles`, and returns deep UI action buttons (`actions_json`).

#### Request Payload (`C3Request`)
```json
{
  "request_id": "req_c3_7721de09",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "session_id": "f0011223-3445-5667-7889-9aabbccddeef",
  "user_message": "I only have 45 minutes a day until my Deep Learning exam on Friday, and please switch my explanations to step-by-step visual examples. What should I study tonight?",
  "global_brain_snapshot": {
    "user_profile": {
      "full_name": "Sara Ahmed",
      "major": "Computer Engineering",
      "timezone": "Africa/Cairo",
      "learning_style": "conceptual",
      "explanation_depth": "standard",
      "daily_study_minutes": 90,
      "preferred_difficulty": "adaptive",
      "custom_ai_notes": ""
    },
    "courses_overview": [
      {
        "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "title": "Deep Learning",
        "course_code": "CSE482",
        "exam_date": "2027-03-19",
        "days_until_exam": 4,
        "priority_weight": 2.0,
        "avg_mastery_pct": 58.4,
        "due_flashcards_count": 14,
        "top_weak_topics": [
          {
            "topic_key": "receptive_field_calculation",
            "display_name": "Receptive Field & Output Dimension Math",
            "effective_mastery_pct": 42.5,
            "priority_score": 94.2,
            "shap_reasons": [
              "Prerequisite bottleneck for Dilated Convolutions (+26% urgency)",
              "Low accuracy (33%) on application-level quiz questions (+22% risk)"
            ]
          }
        ]
      },
      {
        "notebook_id": "1b4e28ba-2fa1-11d2-883f-0016d3cca427",
        "title": "Operating Systems",
        "course_code": "CSE351",
        "exam_date": "2027-04-10",
        "days_until_exam": 26,
        "priority_weight": 1.2,
        "avg_mastery_pct": 76.0,
        "due_flashcards_count": 5,
        "top_weak_topics": []
      }
    ],
    "recent_mistake_digest": [
      "[CSE482] Missed dilated kernel output size formula twice on application MCQs."
    ]
  },
  "conversation_memory": {
    "rolling_summary": "",
    "recent_turns": []
  }
}
```

#### Response Payload (`C3Response`)
```json
{
  "request_id": "req_c3_7721de09",
  "session_id": "f0011223-3445-5667-7889-9aabbccddeef",
  "assistant_message": "I've updated your profile to **45 minutes/day** and switched your learning style to **Visual** with step-by-step concrete examples.\n\nBecause your **Deep Learning (CSE482)** exam is in **4 days** and *Receptive Field & Output Dimension Math* (42.5% mastery) is blocking *Dilated Convolutions*, here is your tight 45-minute plan for tonight:\n1. **Minutes 0–15 (Active Recall):** Clear your **14 due CSE482 flashcards** before memory decay compounds.\n2. **Minutes 15–30 (Visual Slide Remediation):** Review Lecture 4 Slide 7 with the Subject Tutor using visual matrix dimensions.\n3. **Minutes 30–45 (Targeted Application Quiz):** Complete a 5-question application recovery quiz on *Receptive Field Math*.",
  "profile_updates": {
    "applied": true,
    "patched_fields": {
      "daily_study_minutes": 45,
      "learning_style": "visual",
      "custom_ai_notes": "Prefer step-by-step visual examples before abstract equations."
    }
  },
  "actions": [
    {
      "action_type": "profile_updated",
      "label": "Updated Profile: 45 min/day • Visual Style",
      "target_url": "/settings/profile",
      "payload": {
        "daily_study_minutes": 45,
        "learning_style": "visual"
      }
    },
    {
      "action_type": "review_due_flashcards",
      "label": "Review 14 Due Cards (CSE482)",
      "target_url": "/notebooks/7c9e6679-7425-40de-944b-e07fc1f90ae7?tab=studio&mode=flashcards",
      "payload": {
        "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7"
      }
    },
    {
      "action_type": "generate_targeted_quiz",
      "label": "Start 5-Q Recovery Quiz: Receptive Field Math",
      "target_url": "/notebooks/7c9e6679-7425-40de-944b-e07fc1f90ae7?tab=studio&mode=quiz&topic=receptive_field_calculation",
      "payload": {
        "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "target_topic": "receptive_field_calculation",
        "question_count": 5
      }
    }
  ],
  "updated_rolling_summary": "Updated user budget to 45m/day and visual style; scheduled 45m CSE482 triage session targeting due cards and Receptive Field Math 4 days pre-exam.",
  "provider_meta": {
    "requested_provider": "api",
    "provider_used": "api",
    "model_id": "gemini-2.5-flash",
    "fallback_triggered": false,
    "fallback_reason": null,
    "latency_ms": 2150
  }
}
```

---

### 2.4 `C4: POST /ai/studio/generate` — Unified Bloom MCQ & FSRS-6 Flashcard Generator

**Responsibility:** Generates a syllabus-grounded 4-option MCQ quiz and an FSRS-6 flashcard deck in a **single coordinated LLM pass** scoped to selected lecture chunks or a weak `target_topic`. Calibrates Bloom's Taxonomy distribution (`recall`, `understanding`, `application`) to the learner's mastery state, enforces semantic deduplication and plausible distractor quality, and initializes FSRS-6 card state.

#### Request Payload (`C4Request`)
```json
{
  "request_id": "req_c4_3390af81",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "lecture_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "target_topic": "receptive_field_calculation",
  "generation_scope": {
    "generate_quiz": true,
    "question_count": 5,
    "generate_flashcards": true,
    "flashcard_count": 6,
    "difficulty_mode": "adaptive",
    "bloom_distribution": {
      "recall": 1,
      "understanding": 2,
      "application": 2
    }
  },
  "student_adaptation": {
    "learning_style": "visual",
    "explanation_depth": "standard",
    "recent_error_contexts": [
      "Forgot to multiply (k - 1) by dilation d when computing spatial output O."
    ]
  },
  "grounded_chunks": [
    {
      "chunk_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
      "source_tag": "[Lecture 4, Slide 7]",
      "content": "For kernel size k, stride s, padding P, and dilation d, spatial output O = floor((W + 2P - d*(k - 1) - 1)/s) + 1...",
      "concept_tags": ["receptive_field_calculation", "dilated_convolutions"]
    }
  ]
}
```

#### Response Payload (`C4Response`)
```json
{
  "request_id": "req_c4_3390af81",
  "quiz_title": "Adaptive Recovery Quiz: Receptive Field & Output Dimension Math",
  "questions": [
    {
      "question_text": "An input feature map of width W = 32 is processed by a 1D/2D square convolutional layer with kernel size k = 3, dilation rate d = 2, padding P = 2, and stride s = 1. What is the output spatial width O?",
      "options": [
        "32",
        "34",
        "30",
        "28"
      ],
      "correct_index": 0,
      "explanation": "Using O = floor((W + 2P - d(k - 1) - 1)/s) + 1 = floor((32 + 4 - 2(2) - 1)/1) + 1 = 31 + 1 = 32. Option '34' forgets dilation (treating d=1), which directly tests your previous quiz misconception.",
      "topic_key": "receptive_field_calculation",
      "bloom_level": "application",
      "source_ref": "[Lecture 4, Slide 7]"
    }
  ],
  "flashcard_deck_title": "Core Formulas & Traps: Receptive Field Math",
  "flashcards": [
    {
      "front": "What is the effective spatial span of a kernel of size $k$ with dilation rate $d$, and how many learnable weights does a 2D kernel contain?",
      "back": "**Effective Span:** $k_{\\text{eff}} = d(k - 1) + 1$ per axis.\n**Learnable Weights:** Still $k \\times k$ (inserted gaps are fixed zeros, so parameter count does not increase).",
      "topic_key": "receptive_field_calculation",
      "source_ref": "[Lecture 4, Slide 7]",
      "initial_fsrs_state": {
        "stability": 0.0,
        "difficulty": 5.0,
        "reps": 0,
        "lapses": 0,
        "state": "new"
      }
    }
  ],
  "provider_meta": {
    "requested_provider": "custom_finetuned",
    "provider_used": "custom_finetuned",
    "model_id": "qwen2.5-7b-smartstudy-quiz-qlora-v1",
    "fallback_triggered": false,
    "fallback_reason": null,
    "latency_ms": 3890
  }
}
```

---

### 2.5 `C5: POST /ai/mastery/predict` — Two-Tier Weak-Topic Predictor & Deduplicated Triage Engine

**Responsibility:** Executes in **<50 ms on FastAPI CPU** whenever triggered by `login`, `quiz_submission`, `flashcard_review`, or `chat_struggle`. Routes topics with `< 5` attempts through **Cold-Start BKT + FSRS** (`bkt_coldstart`) and topics with `>= 5` attempts through the **Trained LightGBM/XGBoost Classifier** (`ml_model`), computes **TreeSHAP** human-readable reasons, propagates prerequisite risk across `topic_dependencies`, and emits event-driven triage notifications where **every notification item carries a mandatory deterministic `dedupe_key`**.

#### Request Payload (`C5Request`)
```json
{
  "request_id": "req_c5_8820cc54",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "trigger_event": "quiz_submission",
  "evaluated_at_utc": "2027-03-15T19:30:00Z",
  "notebooks_meta": [
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "title": "Deep Learning",
      "course_code": "CSE482",
      "exam_date": "2027-03-19",
      "priority_weight": 2.0,
      "last_studied_at": "2027-03-15T19:29:50Z"
    }
  ],
  "topics_telemetry": [
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "topic_key": "receptive_field_calculation",
      "display_name": "Receptive Field & Output Dimension Math",
      "attempts_count": 8,
      "prior_bkt_mastery": 0.4400,
      "recent_interactions": [
        {
          "source_type": "quiz",
          "is_correct": false,
          "rating": null,
          "bloom_level": "application",
          "response_time_ms": 47200,
          "fsrs_retrievability": 0.71,
          "created_at": "2027-03-15T19:29:10Z"
        }
      ],
      "engineered_features": {
        "rolling_acc_last_5": 0.40,
        "application_bloom_acc": 0.25,
        "mean_response_time_zscore": 1.45,
        "fsrs_avg_retrievability": 0.71,
        "fsrs_total_lapses": 3,
        "days_since_last_practice": 0.01,
        "chat_struggle_count_7d": 1
      }
    },
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "topic_key": "dilated_convolutions",
      "display_name": "Dilated (Atrous) Convolutions",
      "attempts_count": 3,
      "prior_bkt_mastery": 0.5800,
      "recent_interactions": [],
      "engineered_features": {
        "rolling_acc_last_5": 0.67,
        "application_bloom_acc": 0.50,
        "mean_response_time_zscore": 0.20,
        "fsrs_avg_retrievability": 0.84,
        "fsrs_total_lapses": 0,
        "days_since_last_practice": 2.4,
        "chat_struggle_count_7d": 0
      }
    }
  ],
  "topic_dependencies": [
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "prerequisite_topic_key": "receptive_field_calculation",
      "dependent_topic_key": "dilated_convolutions",
      "confidence": 0.87
    }
  ]
}
```

#### Response Payload (`C5Response` — Mandatory `dedupe_key` on Every Notification)
```json
{
  "request_id": "req_c5_8820cc54",
  "inference_latency_ms": 18.4,
  "topic_predictions": [
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "topic_key": "receptive_field_calculation",
      "display_name": "Receptive Field & Output Dimension Math",
      "predictor_source": "ml_model",
      "attempts_count": 8,
      "bkt_mastery": 0.3712,
      "ml_weakness_prob": 0.7840,
      "fsrs_avg_retrievability": 0.7100,
      "effective_mastery_pct": 21.60,
      "status": "weak",
      "prerequisite_risk_boost": 14.50,
      "priority_score": 96.40,
      "shap_reasons": [
        {
          "feature": "application_bloom_acc",
          "shap_impact": 0.241,
          "direction": "increases_weakness",
          "human_label": "Low accuracy (25%) on application-level formula problems"
        },
        {
          "feature": "fsrs_total_lapses",
          "shap_impact": 0.168,
          "direction": "increases_weakness",
          "human_label": "3 flashcard memory lapses recorded on core dimension rules"
        },
        {
          "feature": "mean_response_time_zscore",
          "shap_impact": 0.094,
          "direction": "increases_weakness",
          "human_label": "Response time 1.45 SD slower than your course average (hesitation signal)"
        }
      ]
    },
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "topic_key": "dilated_convolutions",
      "display_name": "Dilated (Atrous) Convolutions",
      "predictor_source": "bkt_coldstart",
      "attempts_count": 3,
      "bkt_mastery": 0.5800,
      "ml_weakness_prob": null,
      "fsrs_avg_retrievability": 0.8400,
      "effective_mastery_pct": 54.80,
      "status": "building",
      "prerequisite_risk_boost": 19.80,
      "priority_score": 78.20,
      "shap_reasons": [
        {
          "feature": "prerequisite_weakness_propagation",
          "shap_impact": 0.198,
          "direction": "increases_weakness",
          "human_label": "Foundational prerequisite 'Receptive Field Math' is currently Weak (87% dependency confidence)"
        },
        {
          "feature": "coldstart_sample_size",
          "shap_impact": 0.080,
          "direction": "increases_weakness",
          "human_label": "Cold-start estimate (3/5 attempts completed; 2 more attempts unlock full ML predictor)"
        }
      ]
    }
  ],
  "triggered_notifications": [
    {
      "notebook_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "topic_key": "receptive_field_calculation",
      "notif_type": "exam_danger",
      "severity": "critical",
      "title": "Exam Danger (4 Days Left): Receptive Field Math",
      "message": "CSE482 exam is in 4 days, and 'Receptive Field & Output Dimension Math' dropped to 21.6% mastery while blocking 'Dilated Convolutions'. Run a targeted recovery session now.",
      "action_url": "/notebooks/7c9e6679-7425-40de-944b-e07fc1f90ae7?tab=studio&topic=receptive_field_calculation",
      "dedupe_key": "exam_danger:7c9e6679-7425-40de-944b-e07fc1f90ae7:receptive_field_calculation:2027-W11"
    }
  ]
}
```
> **Database Upsert Rule for `triggered_notifications[]`:** FastAPI inserts every item using `INSERT INTO public.notifications (...) VALUES (...) ON CONFLICT (user_id, dedupe_key) DO NOTHING;`, guaranteeing zero duplicate alert spam across repeated quiz submissions or page refreshes.

---

## 3. Public Frontend-to-Backend REST API Endpoint Catalog

All `/api/v1/*` routes (except `/api/v1/health`) require `Authorization: Bearer <supabase_access_jwt>`. FastAPI validates the JWT and forwards user context so Supabase RLS (`auth.uid() = user_id`) remains enforced end-to-end.

| Domain | Method & Path | Backing Tables / AI Contract | Purpose & Key Behavior |
| :--- | :--- | :--- | :--- |
| **Health & Wake-Up** | `GET /api/v1/health` | None (Stateless) | Instant cold-start wake-up probe; returns container uptime, CPU ML warm status, and active `AI_PROVIDER` mode. |
| **AI Provider Status** | `GET /api/v1/ai/provider-status` | None (Router state) | Reports whether `custom_finetuned` GPU tunnel is online or operating via automatic `api` fallback. |
| **Auth & Profile** | `GET /api/v1/profile` | `user_profiles`, `C5` | Fetches living learner profile; triggers login-time `C5` triage check on session start. |
| **Auth & Profile** | `PATCH /api/v1/profile` | `user_profiles` | Updates profile settings or completes 4-step first-login onboarding (`onboarding_completed = true`). |
| **Notebooks** | `GET /api/v1/notebooks` | `notebooks`, `topic_mastery`, `flashcards` | Lists all user course notebooks enriched with average mastery, due card count, and exam countdown. |
| **Notebooks** | `POST /api/v1/notebooks` | `notebooks` | Creates a new course workspace (`title`, `course_code`, `exam_date`, `priority_weight`, `color`). |
| **Notebooks** | `PATCH /api/v1/notebooks/{id}` | `notebooks` | Updates exam date, course metadata, or priority weight. |
| **Notebooks** | `DELETE /api/v1/notebooks/{id}` | Storage `lecture-assets` + `notebooks` | **Mandatory Storage Cleanup:** Deletes `{user_id}/{notebook_id}/*` in Storage first, then cascades SQL rows. |
| **Lectures** | `POST /api/v1/notebooks/{id}/lectures` | Storage + `lectures` + `C1` | Validates PDF $\le 20\text{ MB}$, stores in `lecture-assets`, creates `lectures` row, and queues `C1` (`fast` or `full_vision`). |
| **Lectures** | `GET /api/v1/notebooks/{id}/lectures` | `lectures` | Returns per-lecture ingestion progress (`status`, `processed_pages`, `pending_vision_pages`, `figure_count`). |
| **Lectures** | `POST /api/v1/lectures/{id}/vision-upgrade` | `lectures` + `document_chunks` + `C1` | Runs `C1` VLM extraction exclusively on `pending_vision_pages` skipped during `fast` indexing. |
| **Lectures** | `GET /api/v1/lectures/{id}/signed-url` | Storage `lecture-assets` | Issues a 3600s signed PDF URL for client-side `pdf.js` slide rendering in the center viewer. |
| **Lectures** | `DELETE /api/v1/lectures/{id}` | Storage `lecture-assets` + `lectures` | **Mandatory Storage Cleanup:** Removes `{user_id}/{notebook_id}/{lecture_id}/*` before SQL cascade delete. |
| **Chat Sessions** | `GET /api/v1/chats/sessions` | `chat_sessions` | Lists conversation threads filtered by `scope=global` or `scope=subject&notebook_id=...`. |
| **Chat Sessions** | `POST /api/v1/chats/sessions` | `chat_sessions` | Initializes a new Global Study Coach or Subject RAG Tutor session. |
| **Subject Tutor** | `POST /api/v1/chats/subject/{session_id}/messages` | `chat_messages`, `document_chunks`, `C2`, `C5` | Orchestrates `C2` Hybrid RAG + Anti-Hallucination Gate; logs `chat_struggle` to `C5` if struggle detected. |
| **Global Coach** | `POST /api/v1/chats/coach/{session_id}/messages` | `chat_messages`, `user_profiles`, `C3` | Orchestrates `C3` cross-subject Coach; persists live `user_profiles` mutations and `actions_json`. |
| **Study Studio** | `POST /api/v1/studio/generate` | `quizzes`, `quiz_questions`, `flashcard_decks`, `flashcards`, `C4` | Invokes `C4` single-pass generator and persists Bloom-tagged MCQs and FSRS-6 flashcards. |
| **Quizzes** | `POST /api/v1/quizzes/{id}/submit` | `quizzes`, `quiz_questions`, `interaction_logs`, `C5` | Grades quiz, records `response_time_ms` & `error_context`, recomputes `C5` mastery, and emits alerts. |
| **Flashcards** | `GET /api/v1/flashcards/due` | `flashcards`, `flashcard_decks` | Fetches due FSRS-6 cards (`due_at <= NOW()`) filtered globally or by `notebook_id`. |
| **Flashcards** | `POST /api/v1/flashcards/{id}/review` | `flashcards`, `interaction_logs`, `C5` | Applies FSRS-6 rating (`1..4`), updates `stability`/`difficulty`/`due_at`, logs telemetry, and runs `C5`. |
| **Mastery & XAI** | `GET /api/v1/mastery/overview` | `topic_mastery`, `topic_dependencies`, `notebooks` | Returns curriculum-wide weak-topic triage table, prerequisite DAG edges, and SHAP reason breakdowns. |
| **Notifications** | `GET /api/v1/notifications` | `notifications` | Returns user notifications ordered by `(is_read ASC, created_at DESC)` plus unread badge counter. |
| **Notifications** | `PATCH /api/v1/notifications/{id}/read` | `notifications` | Marks a single notification (or `/read-all` batch) as `is_read = true`. |

---

## 4. Mock-First & Spec-First Collaboration Rules (9-Person Independence Protocol)

When implementation begins in **Phase 3**, all 9 teammates adhere to five non-negotiable engineering rules:

1. **48-Hour Deterministic Mock Rule (`AI_PROVIDER=mock`):** Before any AI fine-tuning or prompt engineering merges, the Backend Lead exposes `AI_PROVIDER=mock` returning deterministic, schema-validated fixtures matching `C1Response` through `C5Response`. Frontend engineers build and test all 4 UI screens (citations, figure lightboxes, SHAP drawers, Coach profile pills, notification badges) immediately without consuming API quotas or waiting on GPU training.
2. **Contract Change Freeze & RFC Gate:** No teammate may rename, remove, or change the data type of any JSON key in `C1`–`C5` or column in `02_SUPABASE_SCHEMA.sql` unilaterally. Any proposed schema change requires a mini-RFC Pull Request editing `03_API_AND_AI_CONTRACTS.md` first and obtaining sign-off from **1 AI Pod representative + 1 Web/Backend Pod representative**.
3. **Stateless AI Worker Principle:** AI modules (`C1`–`C5`) never write directly to Supabase tables or mutate session state behind the scenes. They act as pure functional transformations (`ValidatedRequestJSON -> ValidatedResponseJSON`); the FastAPI orchestration layer owns all ACID database writes, RLS enforcement, and Storage cleanup.
4. **Mandatory 3-Second GPU Tunnel Circuit Breaker:** Whenever `AI_PROVIDER=custom_finetuned` is active, the FastAPI AI client enforces a 3,000 ms connection/health timeout to the Kaggle/Colab worker URL (`GPU_WORKER_TUNNEL_URL`). Any timeout or 5xx error seamlessly falls back to `AI_PROVIDER=api` and sets `provider_meta.fallback_triggered = true`, ensuring frontend teammates and live graders never encounter broken screens when a Kaggle session expires.
5. **Automated Pydantic + TypeScript Parity Check:** Shared contract schemas are mirrored 1:1 between `cloud_backend/schemas/contracts.py` (Pydantic v2) and `cloud_frontend/src/types/contracts.ts` (TypeScript strict mode). CI rejects any PR where sample `C1`–`C5` fixture payloads fail validation on either side.
