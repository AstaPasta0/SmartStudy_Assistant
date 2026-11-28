"""
SmartStudy — Safe Team GitHub Sync Helper (Windows, Mac & Linux)
================================================================
Designed so nobody can accidentally lose work or get stuck on protected `main`:
  - Never touches your local data/ (PDFs, SQLite DB) or .env (protected by .gitignore).
  - Automatically creates a timestamped safety backup BEFORE pulling if you have local edits.
  - Aborts cleanly on pull conflicts and preserves backups (restorable via Option 5).
  - Aware of the `protect-main` branch ruleset: prompts teammates on `main` to branch off
    before committing and prints the direct GitHub Pull Request link after pushing.
  - Warns and requires typing YES before committing tracked file deletions.
  - Blocks huge binaries (>25 MB) & forbidden files, and runs `stress_test.py --quick`.

Usage:
  Interactive menu:   sync.bat  (Windows)  |  python3 git_sync.py  (Mac/Linux)
  Fast CLI commands:  python git_sync.py pull
                      python git_sync.py push "Your commit message"
                      python git_sync.py check
"""
from __future__ import annotations

import os
import sys
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IS_WIN = os.name == "nt"
DEFAULT_REPO_URL = "https://github.com/AstaPasta0/SmartStudy_Assistant.git"
REPO_WEB_URL = "https://github.com/AstaPasta0/SmartStudy_Assistant"

FORBIDDEN_PREFIXES = ("backend/.venv/", ".venv/", "frontend/node_modules/", "frontend/dist/", "data/", ".cache/")
FORBIDDEN_SUFFIXES = (".zip", ".db", ".db-wal", ".db-shm", ".sqlite3", ".safetensors", ".pt", ".pth")


def run_git(args, check=True, capture=False):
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


def run_prepush_safety_checks(skip_tests: bool = False) -> bool:
    if is_rebase_or_merge_in_progress():
        print("\n[BLOCKED] A Git merge or rebase is still unfinished.")
        print("  Fix any conflict markers, or run 'git rebase --abort' / Option 5 to recover safely.")
        return False

    res = run_git(["status", "--porcelain"], check=False, capture=True)
    issues = []
    for line in (res.stdout or "").splitlines():
        if len(line) < 4:
            continue
        status_code = line[:2]
        if "D" in status_code:
            continue
        rel = line[3:].strip().strip('"').replace("\\", "/")
        if " -> " in rel:
            rel = rel.split(" -> ", 1)[1].strip().strip('"')
        if rel == ".env" or rel.startswith(FORBIDDEN_PREFIXES) or rel.endswith(FORBIDDEN_SUFFIXES):
            issues.append(f"Forbidden runtime/archive file would be committed: {rel}")
            continue
        p = ROOT / rel
        if p.is_file() and p.stat().st_size > 25 * 1024 * 1024:
            issues.append(f"File exceeds 25 MB GitHub safety cap: {rel} ({p.stat().st_size / (1024*1024):.1f} MB)")

    if issues:
        print("\n[BLOCKED] Fix these repository hygiene issues before pushing:")
        for item in issues:
            print(f"  - {item}")
        return False

    if not skip_tests:
        venv_py = ROOT / "backend" / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python")
        quick_test = ROOT / "backend" / "stress_test.py"
        if venv_py.exists() and quick_test.exists():
            print("\n[Pre-Push Check] Running fast verification (backend + TypeScript)...")
            r = subprocess.run([str(venv_py), str(quick_test), "--quick"], cwd=ROOT)
            if r.returncode != 0:
                print("[BLOCKED] Pre-push verification failed! Fix errors above before pushing.")
                return False
    return True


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

    print("[OK] Up to date with GitHub! Launch start.bat to auto-sync any new packages.")
    return True


def do_push(cli_message: str | None = None, auto_confirm: bool = False) -> bool:
    if not has_remote():
        print(f"[!] No GitHub remote linked yet. Run: git remote add origin {DEFAULT_REPO_URL}")
        return False

    if not ensure_git_identity():
        return False

    if not run_prepush_safety_checks():
        return False

    branch = current_branch()

    # Protect teammates from accidentally committing directly to protected `main` in interactive mode
    if branch == "main" and cli_message is None and not auto_confirm:
        print("\n[Branch Notice] You are currently on 'main' (protected by GitHub ruleset).")
        print("  - Teammates: type a new feature branch name (e.g. feat/stage0-lora) to push for a Pull Request.")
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
            print(f"\n[Next Step] Open your Pull Request on GitHub:")
            print(f"  {REPO_WEB_URL}/compare/main...{branch}?expand=1")
        return res.returncode == 0

    deleted_files = [ln[3:].strip() for ln in changed_lines if "D" in ln[:2]]
    print(f"\n--- Changes Ready to Commit ({len(changed_lines)} file(s)) on '{branch}' ---")
    run_git(["status", "-s"])

    if deleted_files and not auto_confirm:
        print(f"\n[WARNING] This commit DELETES {len(deleted_files)} tracked file(s) from GitHub:")
        for df in deleted_files[:10]:
            print(f"  - {df}")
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
        print(f"\n[Next Step] Open a Pull Request into 'main' here:")
        print(f"  {REPO_WEB_URL}/compare/main...{branch}?expand=1")
    return True


def do_branch():
    if is_rebase_or_merge_in_progress():
        print("[!] Finish or abort your current Git merge/rebase before switching branches.")
        return
    print("\nExisting branches:")
    run_git(["branch", "-a"])
    name = input("\nEnter feature branch name (e.g. feat/stage0-lora): ").strip()
    if not name:
        return
    res = run_git(["rev-parse", "--verify", name], check=False, capture=True)
    if res.returncode == 0:
        run_git(["checkout", name])
    else:
        run_git(["checkout", "-b", name])
    print(f"[OK] Switched to branch '{current_branch()}'.")


def do_recover_backup():
    res = run_git(["stash", "list"], check=False, capture=True)
    entries = [ln for ln in (res.stdout or "").splitlines() if ln.strip()]
    if not entries:
        print("\n[Info] No saved safety backups found in stash (your working tree has all current files).")
        return

    print("\n--- Saved Safety Backups ---")
    for idx, line in enumerate(entries, 1):
        print(f"  {idx}. {line}")
    pick = input("\nEnter backup number to restore (or press Enter to cancel): ").strip()
    if not pick.isdigit():
        return
    idx = int(pick) - 1
    if idx < 0 or idx >= len(entries):
        print("Invalid selection.")
        return

    ref = entries[idx].split(":", 1)[0].strip()
    print(f"\nRestoring {ref} (keeping backup intact until you are happy)...")
    apply_res = run_git(["stash", "apply", ref], check=False)
    if apply_res.returncode == 0:
        print("[OK] Backup restored cleanly to your workspace!")
    else:
        print("[!] Restoring overlapped with current files — check 'git status' to compare changes.")


def main():
    if not shutil.which("git"):
        print("[ERROR] Git is not installed or not in PATH.")
        sys.exit(1)
    if not (ROOT / ".git").exists():
        print("[!] This folder was downloaded as a ZIP (not cloned with Git).")
        print("    SmartStudy runs normally via start.bat, but sync.bat only works on a Git clone.")
        print("    To pull/push updates with the team, follow Option B (Git Clone) in README.md.")
        sys.exit(1)

    if len(sys.argv) >= 2:
        cmd = sys.argv[1].lower()
        if cmd == "pull":
            sys.exit(0 if do_pull() else 1)
        if cmd == "push":
            msg = " ".join(sys.argv[2:]).strip() if len(sys.argv) > 2 else None
            sys.exit(0 if do_push(msg) else 1)
        if cmd == "check":
            sys.exit(0 if run_prepush_safety_checks() else 1)

    while True:
        print("\n============================================================")
        print(f"  SmartStudy Safe GitHub Sync  |  Branch: {current_branch()}")
        print("============================================================")
        print("  1. Pull latest updates from GitHub (auto-backs up local edits)")
        print("  2. Verify, Commit & Push changes to GitHub")
        print("  3. Create or Switch Feature Branch (required for PRs into main)")
        print("  4. Run Fast Pre-Push Check (Backend + TypeScript)")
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
