# SmartStudy Cloud AI Platform

Multi-user AI study workspace built by our 9-person graduation team on a `$0` cloud stack:
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS (`cloud_frontend/`, hosted on Vercel / Cloudflare Pages)
- **Backend & CPU ML:** FastAPI + lightweight CPU inference (`cloud_backend/`, hosted on Hugging Face Spaces CPU / Render)
- **Auth, Database & Storage:** Supabase Free Tier (`supabase/`, PostgreSQL + `pgvector` `halfvec(384)` + FTS `tsvector` + private `lecture-assets` bucket)
- **Heavy AI Layer:** Swappable `AI_PROVIDER=mock | api | custom_finetuned` (free cloud APIs daily + on-demand Kaggle/Colab QLoRA GPU worker with 3-second automatic fallback)

> **Looking for the `v0.1` local prototype?** The single-user local PyTorch/SQLite prototype is archived under the `v0.1-prototype` Git tag (`git checkout v0.1-prototype`). `main` now tracks the greenfield cloud rebuild.

---

## Start Here: Architecture & Specs

All system requirements, database DDL, frozen JSON contracts (`C1`–`C5`), UML/DFD diagrams, and presentation mappings live in [`docs/planning/README.md`](docs/planning/README.md):

- [`docs/planning/01_SRS_AND_ARCHITECTURE.md`](docs/planning/01_SRS_AND_ARCHITECTURE.md) — SRS, `v0.1` post-mortem, 4-layer architecture & IEEE references
- [`docs/planning/02_SUPABASE_SCHEMA.sql`](docs/planning/02_SUPABASE_SCHEMA.sql) — 14-table PostgreSQL/`pgvector` schema & RLS policies
- [`docs/planning/03_API_AND_AI_CONTRACTS.md`](docs/planning/03_API_AND_AI_CONTRACTS.md) — Frozen `C1`–`C5` AI contracts & `/api/v1/*` REST routes
- [`docs/planning/04_TEAM_WORKFLOW_AND_GANTT.md`](docs/planning/04_TEAM_WORKFLOW_AND_GANTT.md) — 9-person pod charter, DoD & 6-phase Gantt chart
- [`docs/planning/05_UI_UX_AND_AI_EVAL_PLAN.md`](docs/planning/05_UI_UX_AND_AI_EVAL_PLAN.md) — 4-screen UI plan, AI benchmark matrix & 13-section slide map
- [`docs/planning/diagrams/`](docs/planning/diagrams/) — All 8 UML, ERD, Context & DFD diagrams

---

## Repository Layout

```text
smartstudy-assistant/
├── ai_research/          # Pod A (AI-1..AI-4): Kaggle/Colab notebooks & offline benchmarks
├── cloud_backend/        # FastAPI gateway, AI provider router, repositories & stateless C1-C5 modules
├── cloud_frontend/       # React + TypeScript SPA (Level-1 Dashboard, Level-2 Workspace, Analytics)
├── docs/
│   ├── planning/         # Frozen specs, SQL blueprint, API contracts & 8 UML/DFD diagrams
│   └── presentation/     # Seminar & defense slide decks (.pptx / .pdf)
├── supabase/migrations/  # SQL migrations derived from 02_SUPABASE_SCHEMA.sql
├── tests/                # C1-C5 contract parity tests & 2-user RLS isolation tests
├── sync.bat              # Windows 1-click Git / ZIP sync helper
├── git_sync.py           # Cross-platform sync & pre-push hygiene script (Python 3.10+)
└── TEAM_WORKFLOW.md      # Branching rules, folder ownership & PR workflow
```

---

## Getting & Syncing the Repo

1. **Clone with Git (recommended for all 9 teammates):**
   ```bash
   git clone https://github.com/AstaPasta0/SmartStudy_Assistant.git
   cd SmartStudy_Assistant
   ```
2. **Pull or push updates safely:**
   - **Windows:** Double-click `sync.bat` (or run `python git_sync.py pull`)
   - **macOS / Linux:** Run `python3 git_sync.py`
   - Extracted from a GitHub `.zip` download? `sync.bat` can pull updates directly without Git or upgrade the folder into a full Git clone in-place.

See [`TEAM_WORKFLOW.md`](TEAM_WORKFLOW.md) before creating branches or opening Pull Requests.
