# UML Activity Diagram — Overhauled Multimodal Vision & Document Pipeline (`C1`)

**Diagram ID:** `SS-DIAG-03`  
**Source Alignment:** `01_SRS_AND_ARCHITECTURE.md` (§6.3 Guardrails, §8 `FR-2` & `FR-3`), `02_SUPABASE_SCHEMA.sql` (`lectures`, `document_chunks`, `topic_dependencies`), `03_API_AND_AI_CONTRACTS.md` (`C1`)  

---

## 1. Cross-Functional Swimlane Activity Diagram (`Student` | `FastAPI Cloud API` | `Vision Engine C1`)

```mermaid
flowchart TD
    subgraph SwimStudent["Swimlane 1: Student (React Browser Client)"]
        A1(["Start: Select Course Lecture PDF"])
        A2{"Client Size Check: File <= 20 MB?"}
        A3["Show Error: Exceeds 20 MB Free-Tier Cap"]
        A4["Choose Ingestion Mode: fast vs full_vision"]
        A5["Submit Upload & Monitor Live Slide Progress"]
        A6(["Study Ready: Render PDF via Client pdf.js & Query Tutor"])
        A7["Optional Later: Click +Vision on Pending Visual Slides"]
    end

    subgraph SwimAPI["Swimlane 2: FastAPI Cloud Orchestrator & Supabase"]
        B1["Verify JWT & Enforce Server Guard (file_size_bytes <= 20971520)"]
        B2["Upload Raw PDF to Private Bucket lecture-assets"]
        B3["Insert lectures Row (status = queued -> processing)"]
        B4["Issue Short-Lived Signed PDF URL & Invoke C1"]
        B5["Bulk Insert document_chunks (halfvec_384 + generated tsv tsvector)"]
        B6["Upsert topic_dependencies & Initialize unassessed topic_mastery"]
        B7["Update lectures (status = ready, figure_count, pending_vision_pages)"]
    end

    subgraph SwimVision["Swimlane 3: Vision & Document Engine C1"]
        C1["Scan Embedded PDF Objects & Page Bounding Boxes"]
        C2["Dual Template Logo Filter (Repeat xref + Normalized Position Signature)"]
        C3["Layout-Aware Parse: Multi-Column Text, Tables & LaTeX Formulas"]
        C4{"Slide Contains Diagrams, Charts, or Scanned Page?"}
        C5{"Active Mode == full_vision (or +Vision Upgrade)?"}
        C6["Increment pending_vision_pages Counter for Deferred +Vision"]
        C7["Crop High-Res Visual Region & Encode Compressed WebP (~35 KB)"]
        C8["Store WebP Figure in lecture-assets (.../figures/page_N_fig_M.webp)"]
        C9{"AI_PROVIDER == custom_finetuned & Tunnel <= 3s?"}
        C10["Run Custom Fine-Tuned Vision QLoRA Worker (Kaggle/Colab GPU)"]
        C11["Auto-Fallback / Primary Free Cloud VLM API (Gemini / Groq / OpenRouter)"]
        C12["Extract Visual Markdown, concept_tags & Prerequisite topic_dependencies"]
        C13["Compute 384-d BGE Embeddings (BAAI/bge-small-en-v1.5 -> halfvec_384)"]
    end

    %% Flow Transitions
    A1 --> A2
    A2 -->|"No (> 20 MB)"| A3
    A2 -->|"Yes (<= 20 MB)"| A4
    A4 --> A5
    A5 --> B1
    B1 --> B2
    B2 --> B3
    B3 --> B4
    B4 --> C1

    C1 --> C2
    C2 --> C3
    C3 --> C4

    C4 -->|"No (Clean Digital Text/Formula Only)"| C13
    C4 -->|"Yes (Pedagogical Diagram / Scan)"| C5

    C5 -->|"No (fast Mode Selected)"| C6
    C6 --> C13

    C5 -->|"Yes (full_vision or +Vision)"| C7
    C7 --> C8
    C8 --> C9

    C9 -->|"Yes (Healthy GPU Worker)"| C10
    C9 -->|"No (api Mode or 3s Circuit-Breaker Fallback)"| C11

    C10 --> C12
    C11 --> C12
    C12 --> C13

    C13 --> B5
    B5 --> B6
    B6 --> B7
    B7 --> A6
    A6 -. "If pending_vision_pages > 0" .-> A7
    A7 --> B4
```

---

## 2. Pipeline Guardrail & State Transition Summary

| Pipeline Stage | `lectures.status` | Quota / Reliability Guardrail Enforced |
| :--- | :---: | :--- |
| **1. Pre-Upload Validation** | *(Pre-Insert)* | Rejects files `> 20,971,520 bytes` (`20 MB`) on both client and FastAPI gateway (`NFR-3`). |
| **2. Asset Staging** | `queued` $\rightarrow$ `processing` | Stores raw PDF once in private `lecture-assets`; zero full-slide PNGs are ever generated on the server. |
| **3. Dual Logo Suppression** | `processing` | Drops repeating university headers/footers via image `xref` count and normalized `(x, y, w, h)` bounding-box signatures (`>= 95%` logo suppression). |
| **4. Fast vs. Full Vision Routing** | `processing` | `fast` mode indexes all digital text in seconds and records `pending_vision_pages`; `full_vision` crops genuine figures as WebP (`~25–60 KB`) and invokes VLM. |
| **5. Resilient VLM Inference** | `processing` | `custom_finetuned` tunnel calls wrap a `3000 ms` circuit breaker that seamlessly falls back to `api` mode on timeout (`NFR-4`). |
| **6. Hybrid Indexing Complete** | `ready` *(or `failed`)* | Persists 16-bit `halfvec(384)` (`768 B/vector`) + generated `tsv tsvector` + directed `topic_dependencies`. |
