# SmartStudy Safe Team GitHub Workflow

Repository: `https://github.com/AstaPasta0/SmartStudy_Assistant.git`

## 1. Can Syncing Delete Your Progress? (Safety Guarantees)
- **Your uploaded PDFs, chats, quizzes, and SQLite database (`data/`) & `.env`:** Protected by `.gitignore`. `git pull` and `git push` **never touch or delete them**.
- **Your uncommitted code edits:** Before running `Pull`, `sync.bat` (`git_sync.py`) automatically saves a timestamped safety backup (`smartstudy-backup-pre-pull-...`) in Git stash.
  - If pulling hits a conflict, the rebase aborts cleanly and restores your edits automatically — you never get stuck in detached HEAD.
  - If re-applying your edits overlaps with a teammate's file, your untouched original backup stays safely preserved and can be restored anytime via **`sync.bat` -> Option 5 (Recover / Restore a Safety Backup)**.
- **Accidental file deletions:** If you try to push a commit that deletes tracked files, `git_sync.py` stops, lists the deleted files, and requires you to type `YES` before committing.

---

## 2. For Teammates: Clone, Pull & Contribute
1. **First-time setup:**
   ```bash
   git clone https://github.com/AstaPasta0/SmartStudy_Assistant.git
   cd SmartStudy_Assistant
   ```
   Launch with **`start.bat`** (Windows) or **`python3 launch.py`** (Mac/Linux).
2. **Pull latest updates before working:**
   - Double-click **`sync.bat`** (Windows) or run **`python3 git_sync.py`** (Mac/Linux) -> **Option 1 (Pull latest updates)**.
   - Next time you launch **`start.bat`**, any new Python or Node packages install automatically.
3. **Contribute safely via a feature branch:**
   - Pick **Option 3 (Create or Switch Feature Branch)**, e.g. `feat/stage0-lora` or `feat/ui-polish`.
   - Pick **Option 2 (Verify, Commit & Push)** when ready, then open a Pull Request into `main` on GitHub.

---

## 3. For the Lead Maintainer (`AstaPasta0`)
Push using standard Git commands or the guarded 1-line CLI:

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

## 4. Clean Stage Ownership (Zero Merge Conflicts)
- **Stage 0 (PDF Router & Vision):** `backend/services/stage0_pdf.py` + `backend/adapters/stage0_vision_lora/`
- **Stage 1 (Hybrid RAG & Reranker):** `backend/services/stage1_rag.py`
- **Stage 2 (4-Option MCQs & Flashcards):** `backend/services/stage2_quiz.py` + `backend/adapters/stage2_quiz_lora/`
- **Stage 3 (BKT + FSRS Math):** `backend/services/stage3_math.py`
- **Frontend UI:** `frontend/src/pages/` and `frontend/src/components/`

> **Never committed (auto-blocked by `.gitignore`):** `backend/.venv/`, `frontend/node_modules/`, `data/`, `.cache/`, `.env`, `*.zip`, and `.safetensors`/`.pt` weights.
