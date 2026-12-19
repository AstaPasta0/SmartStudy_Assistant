"""
SmartStudy Cloud — Universal Safe GitHub Sync Helper (Windows, macOS & Linux)
=============================================================================
Works seamlessly whether a teammate cloned via Git OR downloaded the GitHub ZIP:
  1. Git Clone Mode:
     - Pull latest updates with automatic pre-pull stash backups (restorable via Option 5).
     - Aware of `protect-main`: prompts teammates on `main` to switch to a feature branch
       before committing and prints the direct GitHub Pull Request link after pushing.
     - Warns and requires typing YES before committing tracked file deletions.
     - Blocks secrets (.env*), virtualenvs, model weights, and files >25 MB, and runs
       stage-aware verification checks (hygiene now; pytest + TypeScript once wired).
  2. Downloaded ZIP Folder + Git Installed:
     - Can upgrade an extracted ZIP folder into a live Git clone IN-PLACE (preserving
       local .env files, virtualenvs, and node_modules/) OR run a direct ZIP update.
  3. Downloaded ZIP Folder + No Git Installed:
     - Downloads the latest `main` archive directly from GitHub, backs up overwritten
       local files into `.smartstudy_backups/`, and updates tracked files cleanly.

Usage:
  Interactive menu:   sync.bat  (Windows)  |  python3 git_sync.py  (macOS/Linux)
  Fast CLI commands:  python git_sync.py pull
                      python git_sync.py push "Your commit message"
                      python git_sync.py check
"""
from __future__ import annotations

import io
import os
import py_compile
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IS_WIN = os.name == "nt"
DEFAULT_REPO_URL = "https://github.com/AstaPasta0/SmartStudy_Assistant.git"
REPO_WEB_URL = "https://github.com/AstaPasta0/SmartStudy_Assistant"
MAIN_ZIP_URL = f"{REPO_WEB_URL}/archive/refs/heads/main.zip"
LOCAL_BACKUP_DIR = ROOT / ".smartstudy_backups"

FORBIDDEN_PREFIXES = (
    ".venv/",
    "venv/",
    "cloud_backend/.venv/",
    "ai_research/.venv/",
    "node_modules/",
    "dist/",
    "cloud_frontend/node_modules/",
    "cloud_frontend/dist/",
    ".vercel/",
    ".wrangler/",
    "supabase/.temp/",
    "supabase/.branches/",
    ".cache/",
    ".smartstudy_backups/",
)
FORBIDDEN_SEGMENTS = ("/node_modules/", "/.venv/", "/__pycache__/", "/datasets/", "/outputs/")
FORBIDDEN_SUFFIXES = (
    ".zip",
    ".tar.gz",
    ".db",
    ".db-wal",
    ".db-shm",
    ".sqlite3",
    ".safetensors",
    ".bin",
    ".pt",
    ".pth",
    ".onnx",
    ".gguf",
)
PROTECTED_UPDATE_PREFIXES = (".git/",) + FORBIDDEN_PREFIXES


def _is_secret_env_file(rel: str) -> bool:
    name = Path(rel).name
    if name == ".env":
        return True
    if name.startswith(".env.") and not name.endswith(".example"):
        return True
    return False


def _is_forbidden_repo_path(rel: str) -> bool:
    norm = rel.replace("\\", "/").lstrip("/")
    if _is_secret_env_file(norm):
        return True
    if norm.startswith(FORBIDDEN_PREFIXES) or norm.endswith(FORBIDDEN_SUFFIXES):
        return True
    padded = f"/{norm}"
    return any(seg in padded for seg in FORBIDDEN_SEGMENTS)


def _is_protected_relpath(rel: str) -> bool:
    norm = rel.replace("\\", "/").lstrip("/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm:
        return True
    if norm.startswith(PROTECTED_UPDATE_PREFIXES):
        return True
    return _is_forbidden_repo_path(norm)


def _is_safe_target(target: Path) -> bool:
    try:
        target.resolve().relative_to(ROOT.resolve())
        return True
    except ValueError:
        return False


def run_git(args: list[str], check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    cmd = ["git"] + args
    if capture:
        return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=check)
    return subprocess.run(cmd, cwd=ROOT, check=check)


def current_branch() -> str:
    res = run_git(["rev-parse", "--abbrev-ref", "HEAD"], check=False, capture=True)
    return res.stdout.strip() if res.returncode == 0 else "main"


def has_remote() -> bool:
    res = run_git(["remote"], check=False, capture=True)
    return bool(res.stdout.strip())


def remote_branch_exists(branch: str) -> bool:
    res = run_git(["ls-remote", "--heads", "origin", branch], check=False, capture=True)
    return res.returncode == 0 and bool(res.stdout.strip())


def is_rebase_or_merge_in_progress() -> bool:
    git_dir = ROOT / ".git"
    return (
        (git_dir / "rebase-merge").exists()
        or (git_dir / "rebase-apply").exists()
        or (git_dir / "MERGE_HEAD").exists()
    )


def ensure_git_identity() -> bool:
    name = run_git(["config", "user.name"], check=False, capture=True).stdout.strip()
    email = run_git(["config", "user.email"], check=False, capture=True).stdout.strip()
    if name and email:
        return True

    print("\n[Setup] Git needs your name & email once before making commits.")
    if not name:
        name = input("  Enter your name (e.g. Abdallah): ").strip()
    if not email:
        email = input("  Enter your GitHub email: ").strip()
    if not name or not email:
        print("[Cancelled] Name and email are required to commit.")
        return False
    run_git(["config", "user.name", name])
    run_git(["config", "user.email", email])
    print(f"[OK] Saved local Git identity: {name} <{email}>")
    return True


def create_safety_backup(label: str) -> str | None:
    dirty = run_git(["status", "--porcelain"], check=False, capture=True).stdout.strip()
    if not dirty:
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = f"smartstudy-backup-{label}-{stamp}"
    res = run_git(["stash", "push", "-u", "-m", tag], check=False, capture=True)
    if res.returncode == 0 and "No local changes" not in (res.stdout or ""):
        print(f"  [Backup] Saved your local edits safely as '{tag}'")
        return tag
    return None


def find_stash_ref_by_tag(tag: str) -> str | None:
    res = run_git(["stash", "list"], check=False, capture=True)
    for line in (res.stdout or "").splitlines():
        if tag in line:
            return line.split(":", 1)[0].strip()
    return None


def _find_project_python() -> str:
    candidates = [
        ROOT / "cloud_backend" / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python"),
        ROOT / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python"),
    ]
    for cand in candidates:
        if cand.exists():
            return str(cand)
    return sys.executable


def run_prepush_safety_checks(skip_tests: bool = False, verbose: bool = True) -> bool:
    is_git_repo = (ROOT / ".git").exists() and bool(shutil.which("git"))
    if is_git_repo and is_rebase_or_merge_in_progress():
        print("\n[BLOCKED] A Git merge or rebase is still unfinished.")
        print("  Fix any conflict markers, or run 'git rebase --abort' / Option 5 to recover safely.")
        return False

    issues: list[str] = []

    # 1. Always verify sync script syntax integrity
    try:
        py_compile.compile(str(ROOT / "git_sync.py"), doraise=True)
    except py_compile.PyCompileError as exc:
        issues.append(f"Syntax error in git_sync.py: {exc}")

    # 2. Check dirty/untracked files against forbidden rules & 25 MB GitHub cap
    if is_git_repo:
        res = run_git(["status", "--porcelain"], check=False, capture=True)
        for line in (res.stdout or "").splitlines():
            if len(line) < 4:
                continue
            status_code = line[:2]
            if "D" in status_code:
                continue
            rel = line[3:].strip().strip('"').replace("\\", "/")
            if " -> " in rel:
                rel = rel.split(" -> ", 1)[1].strip().strip('"')
            if _is_forbidden_repo_path(rel):
                issues.append(f"Forbidden secret/runtime/binary file would be committed: {rel}")
                continue
            p = ROOT / rel
            if p.is_file() and p.stat().st_size > 25 * 1024 * 1024:
                size_mb = p.stat().st_size / (1024 * 1024)
                issues.append(f"File exceeds 25 MB GitHub safety cap: {rel} ({size_mb:.1f} MB)")

    if issues:
        print("\n[BLOCKED] Fix these repository hygiene issues before pushing:")
        for item in issues:
            print(f"  - {item}")
        return False

    # 3. Stage-aware test checks (run automatically once Phase-3 backend/frontend code is wired)
    ran_any_suite = False
    if not skip_tests:
        test_files = list((ROOT / "tests").rglob("test_*.py")) if (ROOT / "tests").exists() else []
        if test_files:
            py_bin = _find_project_python()
            has_pytest = subprocess.run(
                [py_bin, "-m", "pytest", "--version"],
                cwd=ROOT,
                capture_output=True,
                check=False,
            ).returncode == 0
            if has_pytest:
                print("\n[Pre-Push Check] Running Python contract/backend tests (pytest)...")
                ran_any_suite = True
                r = subprocess.run([py_bin, "-m", "pytest", "-q", "tests"], cwd=ROOT)
                if r.returncode != 0:
                    print("[BLOCKED] Python tests failed! Fix errors above before pushing.")
                    return False

        fe_pkg = ROOT / "cloud_frontend" / "package.json"
        fe_modules = ROOT / "cloud_frontend" / "node_modules"
        npx_bin = shutil.which("npx")
        if fe_pkg.exists() and fe_modules.exists() and npx_bin:
            print("\n[Pre-Push Check] Running Frontend TypeScript check (tsc --noEmit)...")
            ran_any_suite = True
            r = subprocess.run([npx_bin, "tsc", "--noEmit"], cwd=ROOT / "cloud_frontend")
            if r.returncode != 0:
                print("[BLOCKED] TypeScript check failed! Fix errors above before pushing.")
                return False

    if verbose:
        if ran_any_suite:
            print("[OK] Repository hygiene & automated verification checks passed.")
        else:
            print("[OK] Repository hygiene checks passed (skeleton/docs stage — no test suites wired yet).")
    return True


# ==============================================================================
# ZIP-DOWNLOAD MODE: Direct GitHub Updater + In-Place Upgrade to Git Clone
# ==============================================================================
def do_zip_update(zip_bytes: bytes | None = None) -> bool:
    """
    Pulls the latest `main` snapshot from GitHub directly via ZIP — works even without Git!
    Preserves local .env* files, virtualenvs, node_modules/, and caches.
    Backs up any overwritten local files into `.smartstudy_backups/zip-update-<stamp>/`.
    """
    if zip_bytes is None:
        print("\n[Update] Downloading latest SmartStudy Cloud files from GitHub (main)...")
        req = urllib.request.Request(
            MAIN_ZIP_URL,
            headers={"User-Agent": "SmartStudy-Cloud-Sync/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                zip_bytes = resp.read()
        except urllib.error.HTTPError as err:
            if err.code in (401, 403, 404):
                print(f"\n[!] GitHub returned HTTP {err.code} for direct ZIP download.")
                print("    This usually means the repository is currently set to PRIVATE.")
                print("    Options:")
                print("      1) Install Git (winget install -e --id Git.Git) and re-run sync.bat")
                print("         to link this folder with your GitHub login automatically, OR")
                print("      2) Download the fresh ZIP from GitHub while signed in and extract here.")
            else:
                print(f"\n[!] Download failed (HTTP {err.code}). Check your internet connection.")
            return False
        except Exception as exc:
            print(f"\n[!] Could not reach GitHub: {exc}")
            return False

    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except zipfile.BadZipFile:
        print("[!] Downloaded file was not a valid ZIP archive. Please try again.")
        return False

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_folder = LOCAL_BACKUP_DIR / f"zip-update-{stamp}"
    updated_count = 0
    added_count = 0
    backed_up_count = 0
    skipped_locked: list[str] = []

    with zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            parts = info.filename.replace("\\", "/").split("/", 1)
            if len(parts) < 2 or not parts[1]:
                continue
            rel = parts[1]
            if ".." in Path(rel).parts or _is_protected_relpath(rel):
                continue

            target = ROOT / rel
            if not _is_safe_target(target):
                continue

            incoming_bytes = zf.read(info.filename)
            if target.exists():
                try:
                    if target.read_bytes() == incoming_bytes:
                        continue
                except OSError:
                    pass
                bkp_target = backup_folder / rel
                bkp_target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(target, bkp_target)
                    backed_up_count += 1
                except OSError:
                    pass
                is_new = False
            else:
                is_new = True

            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(incoming_bytes)
                if is_new:
                    added_count += 1
                else:
                    updated_count += 1
            except PermissionError:
                skipped_locked.append(rel)

    if updated_count == 0 and added_count == 0 and not skipped_locked:
        print("[OK] Already up to date with the latest files on GitHub!")
        return True

    print(f"[OK] Updated {updated_count} file(s), added {added_count} new file(s).")
    print("     Local .env files, virtual environments, and node_modules were preserved.")
    if backed_up_count > 0:
        print(f"     Previous versions backed up to: .smartstudy_backups/zip-update-{stamp}/")
    if skipped_locked:
        print(f"     [Notice] Skipped locked file(s) currently in use: {', '.join(skipped_locked)}")
    return True


def convert_zip_to_git() -> bool:
    """
    Upgrades an extracted GitHub ZIP folder into a real Git repository IN-PLACE
    without touching local .env* files, virtualenvs, or node_modules/.
    """
    if not shutil.which("git"):
        print("[!] Git is not installed on this machine yet.")
        print("    Install it in PowerShell with: winget install -e --id Git.Git")
        return False

    print("\n[Upgrade] Linking this folder to GitHub in-place (preserving .env, venvs & node_modules)...")
    if not (ROOT / ".git").exists():
        res = run_git(["init"], check=False, capture=True)
        if res.returncode != 0:
            print(f"[!] git init failed: {(res.stderr or '').strip()}")
            return False

    if has_remote():
        run_git(["remote", "set-url", "origin", DEFAULT_REPO_URL], check=False)
    else:
        run_git(["remote", "add", "origin", DEFAULT_REPO_URL], check=False)

    print("  -> Fetching latest 'main' from GitHub...")
    fetch_res = run_git(["fetch", "origin", "main"], check=False)
    if fetch_res.returncode != 0:
        print("\n[!] Could not fetch from GitHub. Check your internet connection or GitHub login.")
        if (ROOT / ".git").exists() and run_git(["rev-parse", "--verify", "HEAD"], check=False, capture=True).returncode != 0:
            shutil.rmtree(ROOT / ".git", ignore_errors=True)
        return False

    ls_res = run_git(["ls-tree", "-r", "--name-only", "origin/main"], check=False, capture=True)
    tracked_files = [ln.strip() for ln in (ls_res.stdout or "").splitlines() if ln.strip()]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_folder = LOCAL_BACKUP_DIR / f"pre-git-link-{stamp}"
    backed_up = 0

    for rel in tracked_files:
        if _is_protected_relpath(rel):
            continue
        local_path = ROOT / rel
        if not local_path.is_file():
            continue
        show_res = subprocess.run(
            ["git", "show", f"origin/main:{rel}"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        if show_res.returncode == 0 and local_path.read_bytes() != show_res.stdout:
            bkp_target = backup_folder / rel
            bkp_target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(local_path, bkp_target)
            backed_up += 1

    co_res = run_git(["checkout", "-f", "-B", "main", "origin/main"], check=False)
    if co_res.returncode != 0:
        print("[!] Checkout failed. Close any program locking repository files and try again.")
        return False

    run_git(["branch", "--set-upstream-to=origin/main", "main"], check=False, capture=True)
    print("\n[OK] Linked & synced to latest GitHub 'main'!")
    print("     Local .env files, virtual environments, and node_modules were preserved.")
    if backed_up > 0:
        print(f"     {backed_up} modified file(s) backed up to: .smartstudy_backups/pre-git-link-{stamp}/")
    print("     You now have full Git sync (Pull, Feature Branches, Push & PRs) in this folder!")
    return True


def restore_local_backup() -> bool:
    """Restores a saved backup folder from `.smartstudy_backups/` (for ZIP-mode users)."""
    if not LOCAL_BACKUP_DIR.exists():
        print("\n[Info] No local ZIP-update backups found.")
        return False
    backups = sorted([p for p in LOCAL_BACKUP_DIR.iterdir() if p.is_dir()], reverse=True)
    if not backups:
        print("\n[Info] No local ZIP-update backups found.")
        return False

    print("\n--- Saved Local Update Backups ---")
    for idx, folder in enumerate(backups, 1):
        count = sum(1 for f in folder.rglob("*") if f.is_file())
        print(f"  {idx}. {folder.name} ({count} file(s))")
    pick = input("\nEnter backup number to restore (or press Enter to cancel): ").strip()
    if not pick.isdigit():
        return False
    idx = int(pick) - 1
    if idx < 0 or idx >= len(backups):
        print("Invalid selection.")
        return False

    chosen = backups[idx]
    restored = 0
    for src_file in chosen.rglob("*"):
        if not src_file.is_file():
            continue
        rel = src_file.relative_to(chosen)
        dst = ROOT / rel
        if not _is_safe_target(dst):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst)
        restored += 1
    print(f"[OK] Restored {restored} file(s) from '{chosen.name}'!")
    return True


# ==============================================================================
# GIT-CLONE MODE: Pull, Push, Branch & Stash Recovery
# ==============================================================================
def do_pull() -> bool:
    if not has_remote():
        print(f"[!] No GitHub remote linked yet. Run: git remote add origin {DEFAULT_REPO_URL}")
        return False
    if is_rebase_or_merge_in_progress():
        print("[!] Finish or abort your current Git merge/rebase before pulling.")
        return False

    branch = current_branch()
    target_remote_branch = branch if remote_branch_exists(branch) else ("main" if remote_branch_exists("main") else "")
    if not target_remote_branch:
        print(f"[Info] Remote branch 'origin/{branch}' does not exist yet — nothing to pull.")
        return True

    if target_remote_branch != branch:
        print(f"\n[Pull] Branch '{branch}' isn't on GitHub yet — syncing latest updates from 'origin/main'...")
    else:
        print(f"\n[Pull] Fetching latest updates from 'origin/{branch}'...")

    backup_tag = create_safety_backup("pre-pull")

    pull_res = run_git(["pull", "--rebase", "origin", target_remote_branch], check=False, capture=True)
    if pull_res.returncode != 0:
        print("\n[!] Pull hit a conflict with teammate changes. Aborting rebase cleanly so nothing breaks...")
        run_git(["rebase", "--abort"], check=False)
        if backup_tag:
            ref = find_stash_ref_by_tag(backup_tag)
            if ref:
                run_git(["stash", "apply", ref], check=False)
            print(f"  [Safe] Your local edits were restored AND kept in backup '{backup_tag}'.")
        print("  Tip: Commit your changes on a feature branch (Option 3) or review the conflicting file.")
        if pull_res.stderr:
            print(f"  Details: {pull_res.stderr.strip()[:300]}")
        return False

    if backup_tag:
        ref = find_stash_ref_by_tag(backup_tag)
        if ref:
            apply_res = run_git(["stash", "apply", ref], check=False, capture=True)
            if apply_res.returncode == 0:
                run_git(["stash", "drop", ref], check=False, capture=True)
                print("  [OK] Re-applied your local edits cleanly on top of the latest code.")
            else:
                print(
                    f"\n[Notice] Pull succeeded, but one of your local edits overlapped with a teammate's edit.\n"
                    f"  Your untouched original edits are 100% SAFE in backup '{backup_tag}' (use Option 5 anytime).\n"
                    f"  Resolve the marked conflict in your editor, or inspect it with 'git status'."
                )
                return False

    print("[OK] Repository is up to date with GitHub!")
    return True


def do_push(cli_message: str | None = None, auto_confirm: bool = False) -> bool:
    if not has_remote():
        print(f"[!] No GitHub remote linked yet. Run: git remote add origin {DEFAULT_REPO_URL}")
        return False

    if not ensure_git_identity():
        return False

    if not run_prepush_safety_checks(verbose=False):
        return False

    branch = current_branch()

    # Protect teammates from accidentally committing directly to protected `main` in interactive mode
    if branch == "main" and cli_message is None and not auto_confirm:
        print("\n[Branch Notice] You are currently on 'main' (protected by GitHub ruleset).")
        print("  - Teammates: type a feature branch name (e.g. eng/ENG-2-supabase-rls or ai/AI-1-logo-filter).")
        print("  - Repo Admin: press Enter to push directly to 'main'.")
        new_branch = input("Feature branch name (or Enter for main): ").strip()
        if new_branch:
            exists = run_git(["rev-parse", "--verify", new_branch], check=False, capture=True)
            if exists.returncode == 0:
                run_git(["checkout", new_branch])
            else:
                run_git(["checkout", "-b", new_branch])
            branch = current_branch()
            print(f"  [OK] Switched to '{branch}' — your edits came with you cleanly.")

    status_out = run_git(["status", "--porcelain"], check=False, capture=True).stdout or ""
    changed_lines = [ln for ln in status_out.splitlines() if ln.strip()]

    if not changed_lines:
        print(f"\nNothing new to commit. Pushing any unpushed commits on '{branch}'...")
        res = run_git(["push", "-u", "origin", branch], check=False)
        if res.returncode == 0 and branch != "main":
            print("\n[Next Step] Open your Pull Request on GitHub:")
            print(f"  {REPO_WEB_URL}/compare/main...{branch}?expand=1")
        return res.returncode == 0

    deleted_files = [ln[3:].strip() for ln in changed_lines if "D" in ln[:2]]
    print(f"\n--- Changes Ready to Commit ({len(changed_lines)} file(s)) on '{branch}' ---")
    run_git(["status", "-s"])

    if deleted_files and not auto_confirm:
        print(f"\n[WARNING] This commit DELETES {len(deleted_files)} tracked file(s) from GitHub:")
        for df in deleted_files[:10]:
            print(f"  - {df}")
        if len(deleted_files) > 10:
            print(f"  ... and {len(deleted_files) - 10} more.")
        confirm = input("Type YES to confirm deleting these files (anything else cancels): ").strip()
        if confirm != "YES":
            print("[Cancelled] Nothing was committed or deleted.")
            return False

    msg = cli_message if cli_message is not None else input("\nCommit message: ").strip()
    if not msg:
        print("[Cancelled] Empty commit message.")
        return False

    run_git(["add", "."])
    run_git(["commit", "-m", msg])

    if remote_branch_exists(branch):
        print(f"\n[Sync] Checking for newer commits on 'origin/{branch}' before pushing...")
        rebase_res = run_git(["pull", "--rebase", "origin", branch], check=False, capture=True)
        if rebase_res.returncode != 0:
            print("\n[!] Remote has conflicting changes on the same file(s). Aborting rebase safely.")
            run_git(["rebase", "--abort"], check=False)
            print("  [Safe] Your commit is still safely saved locally on your machine — nothing was lost.")
            print("  Switch to a feature branch (Option 3) to push safely without overwriting.")
            return False

    print(f"[Push] Pushing '{branch}' to GitHub...")
    push_res = run_git(["push", "-u", "origin", branch], check=False)
    if push_res.returncode != 0:
        print("\n[!] Push failed (your local commit is 100% safe).")
        if branch == "main":
            print("  If GitHub rejected this because 'main' is protected, use Option 3 to create a")
            print("  feature branch and push from there to open a Pull Request.")
        else:
            print("  Check your internet connection or GitHub authentication and try again.")
        return False

    print(f"[OK] Safely pushed '{branch}' to GitHub!")
    if branch != "main":
        print("\n[Next Step] Open a Pull Request into 'main' here:")
        print(f"  {REPO_WEB_URL}/compare/main...{branch}?expand=1")
    return True


def do_branch() -> None:
    if is_rebase_or_merge_in_progress():
        print("[!] Finish or abort your current Git merge/rebase before switching branches.")
        return
    print("\nExisting branches:")
    run_git(["branch", "-a"])
    name = input("\nEnter feature branch name (e.g. eng/ENG-2-supabase-rls or ai/AI-1-logo-filter): ").strip()
    if not name:
        return
    res = run_git(["rev-parse", "--verify", name], check=False, capture=True)
    if res.returncode == 0:
        run_git(["checkout", name])
    else:
        run_git(["checkout", "-b", name])
    print(f"[OK] Switched to branch '{current_branch()}'.")


def do_recover_backup() -> None:
    res = run_git(["stash", "list"], check=False, capture=True)
    entries = [ln for ln in (res.stdout or "").splitlines() if ln.strip()]
    has_local = LOCAL_BACKUP_DIR.exists() and any(p.is_dir() for p in LOCAL_BACKUP_DIR.iterdir())

    if not entries and not has_local:
        print("\n[Info] No saved safety backups found (your working tree has all current files).")
        return

    if entries:
        print("\n--- Saved Git Safety Backups ---")
        for idx, line in enumerate(entries, 1):
            print(f"  {idx}. {line}")
        pick = input("\nEnter Git backup number to restore (or press Enter to check local backups / cancel): ").strip()
        if pick.isdigit():
            idx = int(pick) - 1
            if 0 <= idx < len(entries):
                ref = entries[idx].split(":", 1)[0].strip()
                print(f"\nRestoring {ref} (keeping backup intact until you are happy)...")
                apply_res = run_git(["stash", "apply", ref], check=False)
                if apply_res.returncode == 0:
                    print("[OK] Backup restored cleanly to your workspace!")
                else:
                    print("[!] Restoring overlapped with current files — check 'git status' to compare changes.")
                return
            print("Invalid selection.")
            return

    if has_local:
        restore_local_backup()


def zip_mode_menu() -> bool:
    """Interactive menu when the repo was downloaded as a ZIP instead of `git clone`."""
    git_installed = bool(shutil.which("git"))
    while True:
        if git_installed and (ROOT / ".git").exists():
            return True

        print("\n============================================================")
        print("  SmartStudy Cloud Sync  |  Mode: Downloaded ZIP Folder")
        print("============================================================")
        print("  1. Pull latest updates from GitHub (Direct ZIP Update — no Git needed)")
        if git_installed:
            print("  2. Upgrade this folder to Full Git Sync in-place (enables Push/PRs)")
            print("  3. Restore a Saved Update Backup")
            print("  4. Exit")
            choice = input("\nChoose (1-4): ").strip()
            if choice == "1":
                do_zip_update()
            elif choice == "2":
                if convert_zip_to_git():
                    return True
            elif choice == "3":
                restore_local_backup()
            elif choice == "4":
                return False
        else:
            print("  2. Restore a Saved Update Backup")
            print("  3. Exit")
            print("\n  (Tip: To contribute code / Push via PRs, install Git: winget install Git.Git)")
            choice = input("\nChoose (1-3): ").strip()
            if choice == "1":
                do_zip_update()
            elif choice == "2":
                restore_local_backup()
            elif choice == "3":
                return False


def main() -> None:
    git_installed = bool(shutil.which("git"))
    is_git_repo = (ROOT / ".git").exists()

    # Fast CLI commands (`python git_sync.py pull`, `push`, `check`)
    if len(sys.argv) >= 2:
        cmd = sys.argv[1].lower()
        if cmd == "pull":
            if git_installed and is_git_repo:
                sys.exit(0 if do_pull() else 1)
            elif git_installed and not is_git_repo:
                ok = do_zip_update()
                if not ok:
                    ok = convert_zip_to_git()
                sys.exit(0 if ok else 1)
            else:
                sys.exit(0 if do_zip_update() else 1)
        if cmd == "push":
            if not git_installed or not is_git_repo:
                print("[!] Pushing changes requires Git. Run sync.bat -> Upgrade to Full Git Sync first.")
                sys.exit(1)
            msg = " ".join(sys.argv[2:]).strip() if len(sys.argv) > 2 else None
            sys.exit(0 if do_push(msg) else 1)
        if cmd == "check":
            sys.exit(0 if run_prepush_safety_checks() else 1)

    if not is_git_repo or not git_installed:
        if is_git_repo and not git_installed:
            print("\n[Notice] Git is not installed on this PC — switching to Direct ZIP Update mode.")
        upgraded = zip_mode_menu()
        if not upgraded:
            return

    while True:
        print("\n============================================================")
        print(f"  SmartStudy Cloud GitHub Sync  |  Branch: {current_branch()}")
        print("============================================================")
        print("  1. Pull latest updates from GitHub (auto-backs up local edits)")
        print("  2. Verify, Commit & Push changes to GitHub")
        print("  3. Create or Switch Feature Branch (required for PRs into main)")
        print("  4. Run Pre-Push Hygiene & Test Check")
        print("  5. Recover / Restore a Safety Backup")
        print("  6. Show Git Status")
        print("  7. Exit")
        choice = input("\nChoose (1-7): ").strip()

        if choice == "1":
            do_pull()
        elif choice == "2":
            do_push()
        elif choice == "3":
            do_branch()
        elif choice == "4":
            run_prepush_safety_checks()
        elif choice == "5":
            do_recover_backup()
        elif choice == "6":
            run_git(["status"])
        elif choice == "7":
            break


if __name__ == "__main__":
    main()
