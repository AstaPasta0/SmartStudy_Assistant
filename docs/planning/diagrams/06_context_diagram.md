# Context Diagram (DFD Level-Context) — SmartStudy Cloud AI Platform

**Diagram ID:** `SS-DIAG-06`  
**Source Alignment:** `01_SRS_AND_ARCHITECTURE.md` (§6 4-Layer `$0` Cloud Architecture) and `03_API_AND_AI_CONTRACTS.md` (`C1`–`C5` & `/api/v1/*`)  

---

## 1. System Context Diagram

```mermaid
flowchart LR
    Student["External Entity: Student"]

    P0(["0. SmartStudy Cloud AI Platform"])

    SupabaseCloud["External Entity: Supabase Cloud (Auth, Postgres, Storage)"]
    SwappableAI["External Entity: Swappable AI Inference Layer (Free APIs & Kaggle/Colab GPU Worker)"]

    %% Student <-> SmartStudy Cloud AI Platform
    Student -->|"Credentials, Onboarding Answers, Course PDFs (<=20MB), Chat Prompts & Quiz/Card Responses"| P0
    P0 -->|"Cited Tutor Answers, Signed PDF/WebP Views, Bloom Quizzes, SHAP Mastery & Deduplicated Alerts"| Student

    %% SmartStudy Cloud AI Platform <-> Supabase Cloud
    P0 -->|"JWT Verification, RLS SQL Reads/Writes (halfvec_384 + tsvector) & Private PDF/WebP Asset Ops"| SupabaseCloud
    SupabaseCloud -->|"Authenticated uid, Hybrid Search Chunks, Signed Asset URLs & Shared Student Brain State"| P0

    %% SmartStudy Cloud AI Platform <-> Swappable AI Inference Layer
    P0 -->|"C1 Vision Crops, C2 Grounded RAG Prompts, C3 Global Brain Snapshot & C4 Studio Prompts"| SwappableAI
    SwappableAI -->|"Structured VLM Markdown/Tags/Deps, Cited Synthesis, Study Plans/Actions & Bloom MCQs/Cards"| P0
```

---

## 2. External Boundary & Data-Flow Dictionary

| External Entity | Inbound Data Flows to `0. SmartStudy Cloud AI Platform` | Outbound Data Flows from `0. SmartStudy Cloud AI Platform` |
| :--- | :--- | :--- |
| **Student** | • Email/Password or Google OAuth sign-in & 4-step Onboarding preferences<br/>• Course metadata (`exam_date`, `priority_weight`) & lecture PDFs (`<= 20 MB`)<br/>• Subject RAG follow-up queries & Global Study Coach planning requests<br/>• MCQ selections (`response_time_ms`) & FSRS-6 ratings (`1..4`) | • Grounded answers with clickable `[Lecture, Slide]` & WebP figure previews (or Anti-Hallucination refusal)<br/>• Client-side `pdf.js` slide views via signed URLs<br/>• Adaptive Bloom MCQs, FSRS-6 review schedules, TreeSHAP weakness explanations & deduplicated triage alerts |
| **Supabase Cloud (`$0` Free Tier)** | • Verified `auth.uid()` JWT claims & OAuth sessions<br/>• RLS-scoped rows across 14 PostgreSQL tables, `halfvec(384)` HNSW + `tsvector` GIN matches & 3600s signed URLs | • Multi-tenant SQL transactions (`user_profiles`, `document_chunks`, `interaction_logs`, `topic_mastery`, `notifications`)<br/>• Private `lecture-assets` PDF/WebP uploads & mandatory cascade prefix deletions |
| **Swappable AI Inference Layer (`$0`)** | • `C1Response`–`C4Response` JSON payloads + `provider_meta` (`custom_finetuned` Kaggle/Colab QLoRA worker or automatic 3s circuit-breaker fallback to free `api`) | • `C1Request`–`C4Request` stateless prompts and cropped WebP visual regions *(Note: `C5` Mastery + TreeSHAP runs internally on FastAPI CPU in `<50 ms`)* |
