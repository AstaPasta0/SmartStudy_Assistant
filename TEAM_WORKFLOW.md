# SmartStudy Safe Team GitHub Workflow

Repository: `https://github.com/AstaPasta0/SmartStudy_Assistant`

> **Branch Protection Active:** The `main` branch is protected by a GitHub Ruleset (`protect-main`) so it always stays stable and demo-ready. Collaborators push their changes on a **feature branch** and open a **Pull Request** into `main` for review.

---

## 1. Can Syncing Delete Your Progress? (Safety Guarantees)
- **Your uploaded PDFs, chats, quizzes, SQLite database (`data/`), and `.env`:** Permanently excluded by `.gitignore`. `git pull` and `git push` **never touch or overwrite them**.
- **Your uncommitted code edits:** Before running `Pull`, `sync.bat` (`git_sync.py`) automatically saves a timestamped safety backup (`smartstudy-backup-pre-pull-...`) in Git stash.
  - If pulling hits a conflict, the rebase aborts cleanly and restores your edits automatically — you never get stuck in a broken Git state.
  - If re-applying your edits overlaps with a teammate's change, your original backup stays safely preserved and can be restored anytime via **`sync.bat` -> Option 5 (Recover / Restore a Safety Backup)**.
- **Accidental file deletions:** If a commit would delete tracked files, `git_sync.py` stops, lists every file, and requires typing `YES` before committing.

---

## 2. Downloaded as ZIP vs. Git Clone (`sync.bat` Works for Both!)
- **Downloaded ZIP (Option A in README):** Double-click **`sync.bat`** → **Option 1** to pull the latest code directly from GitHub without even needing Git installed (old files are safely backed up to `.smartstudy_backups/`, and `data/`, `.env`, and `.venv` are never touched). If Git is installed, **Option 2** upgrades your ZIP folder into a full Git clone in-place.
- **Cloned with Git (Option B — Recommended for Contributors):** Full Pull, Feature Branch, Push, and PR workflow below.

---

## 3. For Teammates: Clone, Pull & Open a Pull Request
1. **First-time setup:**
   ```bash
   git clone https://github.com/AstaPasta0/SmartStudy_Assistant.git
   cd SmartStudy_Assistant
   ```
   Launch with **`start.bat`** (Windows) or **`python3 launch.py`** (macOS / Linux).
2. **Pull latest updates before starting work:**
   - Double-click **`sync.bat`** (Windows) or run **`python3 git_sync.py`** (macOS / Linux) -> **Option 1 (Pull latest updates)**.
   - Next time you open **`start.bat`**, any newly added Python or Node dependencies install automatically.
3. **Create a feature branch & push for review (required by `protect-main`):**
   - Pick **Option 3 (Create or Switch Feature Branch)** — e.g., `feat/stage0-lora`, `feat/stage2-lora`, or `feat/ui-polish` *(even if you forget and stay on `main`, Option 2 will remind you and let you branch off before committing)*.
   - Pick **Option 2 (Verify, Commit & Push)** when ready. It runs the fast backend + TypeScript check, pushes your branch, and prints a direct GitHub link to open your **Pull Request** into `main`.

---

## 4. For the Lead Maintainer (`AstaPasta0`)
As repository admin (bypassing `protect-main` if enabled), you can push directly to `main` via standard Git or the guarded 1-line CLI:

```powershell
# Standard Git flow (after running stress_test.py --quick)
git status
git add .
git commit -m "Describe your update"
git push

# Or 1-line guarded push (runs --quick test, checks large/forbidden files, safely rebases & pushes)
python git_sync.py push "Describe your update"
```

---

## 5. Clean Stage Ownership (Zero Merge Conflicts)
- **Stage 0 (PDF Router & Vision):** `backend/services/stage0_pdf.py` + `backend/adapters/stage0_vision_lora/`
- **Stage 1 (Hybrid RAG & Reranker):** `backend/services/stage1_rag.py`
- **Stage 2 (4-Option MCQs & Flashcards):** `backend/services/stage2_quiz.py` + `backend/adapters/stage2_quiz_lora/`
- **Stage 3 (BKT + FSRS Math):** `backend/services/stage3_math.py`
- **Frontend UI:** `frontend/src/pages/` and `frontend/src/components/`

> **Never committed (auto-blocked by `.gitignore`):** `backend/.venv/`, `frontend/node_modules/`, `frontend/dist/`, `data/`, `.cache/`, `.env`, `*.zip`, and `.safetensors`/`.pt` weights.
