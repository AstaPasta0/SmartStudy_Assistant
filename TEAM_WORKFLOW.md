# Team Git & Folder Workflow

Repository: `https://github.com/AstaPasta0/SmartStudy_Assistant`

`main` is protected by the `protect-main` GitHub ruleset. Do all work on a feature branch and merge through a Pull Request.

---

## 1. Daily Sync (`sync.bat` / `git_sync.py`)

Requires Python 3.10+ (standard library only — no packages needed).

- **Interactive menu:** Double-click `sync.bat` on Windows, or run `python3 git_sync.py` on macOS/Linux.
  - **Option 1 (Pull):** Stashes uncommitted local edits automatically before pulling and re-applies them cleanly. If a conflict occurs, the rebase aborts safely and your backup remains restorable via **Option 5**.
  - **Option 3 (Branch):** Create or switch to a feature branch using `<pod>/<role>-<short-slug>`:
    - Docs / Slides: `docs/seminar1-slides`
    - AI Pod (`AI-1`..`AI-4`): `ai/AI-1-logo-filter`, `ai/AI-4-lightgbm-shap`
    - Platform Pod (`ENG-1`..`ENG-5`): `eng/ENG-2-supabase-rls`, `eng/ENG-3-onboarding-ui`
  - **Option 2 (Verify, Commit & Push):** Blocks `.env*` secrets, virtualenvs, model weights, and files >25 MB, asks for `YES` confirmation if tracked files are deleted, pushes your branch, and prints the direct GitHub PR link.
- **Downloaded as a ZIP?** Run `sync.bat` -> **Option 1** for a direct ZIP update without Git, or **Option 2** (once Git is installed) to convert the folder into a full Git clone in-place.

---

## 2. Folder Ownership (Zero Merge Conflicts)

Stay inside your assigned folder boundary on feature PRs:

| Role | Owned Directories |
| :--- | :--- |
| **`AI-1`** | `ai_research/c1_vision/`, `cloud_backend/ai/c1_vision/` |
| **`AI-2`** | `ai_research/c2_rag/`, `cloud_backend/ai/c2_rag/` |
| **`AI-3`** | `ai_research/c3_c4_studio_coach/`, `cloud_backend/ai/c3_coach/`, `cloud_backend/ai/c4_studio/` |
| **`AI-4`** | `ai_research/c5_mastery/`, `cloud_backend/ai/c5_mastery/` |
| **`ENG-1`** | `cloud_backend/core/`, `cloud_backend/providers/`, `cloud_backend/routers/` |
| **`ENG-2`** | `supabase/migrations/`, `cloud_backend/repositories/` |
| **`ENG-3`** | `cloud_frontend/src/features/level1_dashboard/` |
| **`ENG-4`** | `cloud_frontend/src/features/level2_workspace/` |
| **`ENG-5`** | `cloud_frontend/src/features/analytics/`, `tests/`, `.github/workflows/` |

**Shared Contract Files:** Changes to `docs/planning/02_SUPABASE_SCHEMA.sql`, `docs/planning/03_API_AND_AI_CONTRACTS.md`, `cloud_backend/schemas/`, or `cloud_frontend/src/types/` require review from **ENG-1** + **one AI Pod Lead** so schemas never drift across pods.

---

## 3. Never Commit to Git

Blocked by `.gitignore` and `git_sync.py`:
- `.env` and `.env.*` files (only `.env.example` templates are allowed)
- `.venv/`, `node_modules/`, `dist/`, `.vercel/`, `.wrangler/`, `supabase/.temp/`
- Model checkpoints (`.safetensors`, `.bin`, `.pt`, `.pth`, `.onnx`, `.gguf` — store weights on Hugging Face Hub)
- Raw benchmark datasets or archive dumps (`*.zip`, `*.tar.gz`, `ai_research/**/datasets/`, `ai_research/**/outputs/`)

*(Note: `.pptx` and `.pdf` files inside `docs/presentation/` and `docs/planning/` ARE tracked normally as long as each file stays under the 25 MB pre-push cap.)*
