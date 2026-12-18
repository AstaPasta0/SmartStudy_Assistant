# UML Use Case Diagram — SmartStudy Cloud AI Platform

**Diagram ID:** `SS-DIAG-01`  
**Source Alignment:** `01_SRS_AND_ARCHITECTURE.md` (§8 `FR-1` through `FR-8`, `UC-01` through `UC-16`)  

---

## 1. System Use Case Diagram (`UC-01` – `UC-16`)

```mermaid
flowchart LR
    %% External Actors (Outside System Boundary)
    Student(["Actor: Student"])

    subgraph SmartStudy["SmartStudy Cloud AI Platform (System Boundary)"]
        direction TB

        subgraph FR1["FR-1: Auth, Onboarding & Living Profile"]
            UC01(["UC-01: Authenticate & Auto-Provision Profile"])
            UC02(["UC-02: Complete Onboarding Quiz & Edit Profile"])
        end

        subgraph FR2["FR-2: Course Notebooks & Asset Management"]
            UC03(["UC-03: Manage Course Notebooks & Cascade Cleanup"])
            UC04(["UC-04: Upload PDF <=20MB & Select Ingestion Mode"])
        end

        subgraph FR3["FR-3: Layout-Aware Vision & Document Pipeline (C1)"]
            UC05(["UC-05: Parse Layout, Filter Logos, Crop WebP & Embed"])
            UC06(["UC-06: Run +Vision VLM & Extract Topic Dependencies"])
        end

        subgraph FR4["FR-4: Smart Subject Hybrid RAG Tutor (C2)"]
            UC07(["UC-07: Ask Grounded Question with Citations & Gate"])
            UC08(["UC-08: Maintain Two-Layer Memory & Student Context"])
        end

        subgraph FR5["FR-5: Unified Adaptive Study Studio (C4)"]
            UC09(["UC-09: Generate & Submit Bloom-Tagged MCQ Quiz"])
            UC10(["UC-10: Generate & Review FSRS-6 Flashcards"])
        end

        subgraph FR6["FR-6: Two-Tier Mastery & XAI Predictor (C5)"]
            UC11(["UC-11: Predict Mastery (BKT -> LightGBM) & TreeSHAP"])
            UC12(["UC-12: Propagate Prerequisite Risk Across Graph"])
        end

        subgraph FR7["FR-7: Global AI Study Coach (C3)"]
            UC13(["UC-13: Consult Cross-Subject Coach & Action Links"])
            UC14(["UC-14: Live-Update Living Profile via Natural Language"])
        end

        subgraph FR8["FR-8: Proactive Triage & Notifications (C5)"]
            UC15(["UC-15: Trigger Event-Driven Deduplicated Triage Alerts"])
            UC16(["UC-16: View Notification Feed & Jump to Remediation"])
        end
    end

    SupabaseCloud(["Actor: Supabase Cloud (Auth, Postgres RLS, Storage)"])
    SwappableAI(["Actor: Swappable AI Layer (Free APIs & Kaggle/Colab GPU)"])

    %% Primary Student Associations
    Student --> UC01
    Student --> UC02
    Student --> UC03
    Student --> UC04
    Student --> UC06
    Student --> UC07
    Student --> UC09
    Student --> UC10
    Student --> UC13
    Student --> UC16

    %% UML <<include>> and <<extend>> Relationships
    UC02 -. "<<extend>> (first login)" .-> UC01
    UC04 -. "<<include>>" .-> UC05
    UC06 -. "<<extend>> (+Vision or full_vision)" .-> UC05
    UC07 -. "<<include>>" .-> UC08
    UC09 -. "<<include>>" .-> UC11
    UC10 -. "<<include>>" .-> UC11
    UC11 -. "<<include>>" .-> UC12
    UC11 -. "<<include>>" .-> UC15
    UC01 -. "<<include>> (login triage)" .-> UC15
    UC14 -. "<<extend>> (preference change)" .-> UC13

    %% Secondary External System Actors
    UC01 --> SupabaseCloud
    UC03 --> SupabaseCloud
    UC04 --> SupabaseCloud
    UC05 --> SupabaseCloud
    UC07 --> SupabaseCloud
    UC11 --> SupabaseCloud
    UC15 --> SupabaseCloud

    UC05 --> SwappableAI
    UC06 --> SwappableAI
    UC07 --> SwappableAI
    UC09 --> SwappableAI
    UC10 --> SwappableAI
    UC13 --> SwappableAI
```

---

## 2. Functional Requirement to Use Case Traceability Matrix

| FR ID | Functional Domain | Mapped Use Cases | Backing Tables (`02_SUPABASE_SCHEMA.sql`) | AI Contract / REST Route |
| :--- | :--- | :--- | :--- | :--- |
| **FR-1** | Auth, Onboarding & Living Profile | `UC-01`, `UC-02` | `auth.users`, `user_profiles` | Supabase Auth, `GET/PATCH /api/v1/profile` |
| **FR-2** | Notebooks & Lecture Assets | `UC-03`, `UC-04` | `notebooks`, `lectures`, `lecture-assets` | `/api/v1/notebooks`, `/api/v1/notebooks/{id}/lectures` |
| **FR-3** | Overhauled Vision & Doc Pipeline | `UC-05`, `UC-06` | `lectures`, `document_chunks`, `topic_dependencies` | `C1: POST /ai/vision/extract`, `/vision-upgrade` |
| **FR-4** | Smart Subject Hybrid RAG Tutor | `UC-07`, `UC-08` | `chat_sessions`, `chat_messages`, `document_chunks` | `C2: POST /ai/rag/chat`, `/chats/subject/{id}/messages` |
| **FR-5** | Unified Adaptive Study Studio | `UC-09`, `UC-10` | `quizzes`, `quiz_questions`, `flashcard_decks`, `flashcards`, `interaction_logs` | `C4: POST /ai/studio/generate`, `/quizzes/{id}/submit`, `/flashcards/{id}/review` |
| **FR-6** | Two-Tier Weak-Topic Predictor | `UC-11`, `UC-12` | `interaction_logs`, `topic_mastery`, `topic_dependencies` | `C5: POST /ai/mastery/predict`, `/api/v1/mastery/overview` |
| **FR-7** | Global AI Study Coach | `UC-13`, `UC-14` | `chat_sessions`, `chat_messages`, `user_profiles`, `notebooks`, `topic_mastery` | `C3: POST /ai/coach/chat`, `/chats/coach/{id}/messages` |
| **FR-8** | Curriculum Triage & Notifications | `UC-15`, `UC-16` | `notifications` (`UNIQUE(user_id, dedupe_key)`) | `C5` (`triggered_notifications[]`), `/api/v1/notifications` |
