from __future__ import annotations
import os
import re
import sys
import time
import shutil
import hashlib
import urllib.request
import webbrowser
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV_DIR = BACKEND / ".venv"
PY_MARKER = VENV_DIR / ".deps_installed"
NODE_MARKER = FRONTEND / "node_modules" / ".pkg_hash"
REQ_FILE = BACKEND / "requirements.txt"
PKG_FILE = FRONTEND / "package.json"
SHUTDOWN_SIGNAL_FILE = ROOT / "data" / ".shutdown_signal"
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"

BACKEND_HEALTH_URL = "http://127.0.0.1:8000/api/health"
FRONTEND_URL = "http://localhost:5173"


def run(cmd, cwd=None):
    print(f"  -> {' '.join(map(str, cmd))}")
    subprocess.check_call(cmd, cwd=cwd)


def file_sha256(path: Path) -> str:
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_url_up(url: str, timeout: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def detect_nvidia_gpu_info():
    """Returns dict(name, compute_cap, driver_cuda) or None if no NVIDIA GPU."""
    if IS_MAC:
        return None
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return None
    try:
        q = subprocess.run(
            [nvsmi, "--query-gpu=name,compute_cap", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if q.returncode != 0 or not q.stdout.strip():
            return None
        first_line = q.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in first_line.split(",")]
        name = parts[0]
        cc = float(parts[1]) if len(parts) > 1 else 0.0

        driver_cuda = 0.0
        full = subprocess.run([nvsmi], capture_output=True, text=True, timeout=5)
        m = re.search(r"CUDA Version:\s*(\d+\.\d+)", full.stdout or "")
        if m:
            driver_cuda = float(m.group(1))
        return {"name": name, "compute_cap": cc, "driver_cuda": driver_cuda}
    except Exception:
        return None


def verify_torch_cuda_kernel(venv_py: Path) -> tuple[bool, str]:
    """Runs an actual CUDA matrix multiplication inside .venv to prove kernels match this GPU."""
    test_code = (
        "import torch; "
        "assert torch.cuda.is_available(), 'CUDA unavailable in PyTorch'; "
        "x = torch.ones((8, 8), device='cuda', dtype=torch.float32); "
        "y = (x @ x).sum().item(); "
        "torch.cuda.synchronize(); "
        "assert abs(y - 512.0) < 1e-3, f'Unexpected matmul result: {y}'; "
        "print(f'{torch.__version__}|{torch.cuda.get_device_name(0)}')"
    )
    try:
        res = subprocess.run(
            [str(venv_py), "-c", test_code],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode == 0:
            return True, res.stdout.strip()
        err = (res.stderr or res.stdout or "").strip()
        return False, err
    except Exception as exc:
        return False, str(exc)


def candidate_cuda_indices(gpu_info: dict) -> list[str]:
    cc = gpu_info.get("compute_cap", 0.0)
    drv = gpu_info.get("driver_cuda", 0.0)

    if cc >= 10.0:
        ordered = [
            (13.0, "https://download.pytorch.org/whl/cu130"),
            (12.8, "https://download.pytorch.org/whl/cu128"),
            (13.2, "https://download.pytorch.org/whl/cu132"),
            (13.4, "https://download.pytorch.org/whl/cu134"),
        ]
    else:
        ordered = [
            (12.8, "https://download.pytorch.org/whl/cu128"),
            (12.6, "https://download.pytorch.org/whl/cu126"),
            (12.4, "https://download.pytorch.org/whl/cu124"),
            (13.0, "https://download.pytorch.org/whl/cu130"),
        ]

    if drv > 0.0:
        compatible = [url for req, url in ordered if req <= drv + 0.01]
        fallback = [url for req, url in ordered if req > drv + 0.01]
        return compatible + fallback
    return [url for _, url in ordered]


def install_pytorch(venv_py: Path, gpu_info: dict | None, reinstall: bool = False):
    if gpu_info:
        print(
            f"  -> NVIDIA GPU detected: {gpu_info['name']} "
            f"(Compute Capability {gpu_info['compute_cap']}, Driver CUDA {gpu_info['driver_cuda'] or 'unknown'})"
        )
        if reinstall:
            subprocess.run(
                [str(venv_py), "-m", "pip", "uninstall", "-y", "torch", "torchvision"],
                check=False,
            )

        for index_url in candidate_cuda_indices(gpu_info):
            print(f"  -> Trying PyTorch CUDA wheel: {index_url} ...")
            try:
                run([
                    str(venv_py), "-m", "pip", "install",
                    "--no-cache-dir", "torch", "torchvision",
                    "--index-url", index_url,
                ])
                ok, detail = verify_torch_cuda_kernel(venv_py)
                if ok:
                    print(f"  -> [OK] Verified CUDA GPU execution: {detail}")
                    return
                print(f"  -> Installed from {index_url}, but GPU kernel check failed. Trying next build...")
                subprocess.run(
                    [str(venv_py), "-m", "pip", "uninstall", "-y", "torch", "torchvision"],
                    check=False,
                )
            except subprocess.CalledProcessError:
                print(f"  -> Wheel unavailable on {index_url}, trying next...")

        print("  -> [WARNING] Could not find a matching CUDA wheel; falling back to standard PyTorch.")
        run([str(venv_py), "-m", "pip", "install", "torch", "torchvision"])
    elif IS_MAC:
        print("  -> macOS detected! Installing PyTorch with Apple Silicon MPS support...")
        run([str(venv_py), "-m", "pip", "install", "torch", "torchvision"])
    else:
        print("  -> CPU-only machine detected! Installing standard PyTorch...")
        run([str(venv_py), "-m", "pip", "install", "torch", "torchvision"])


def wait_for_url(url: str, timeout_sec: float = 45.0, proc: subprocess.Popen | None = None) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
            return False
        if is_url_up(url, timeout=1.5):
            return True
        time.sleep(0.4)
    return False


def terminate_tree(proc: subprocess.Popen):
    if proc.poll() is not None:
        return
    if IS_WIN:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def ensure_setup():
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    env_file = ROOT / ".env"
    if not env_file.exists() and (ROOT / ".env.example").exists():
        shutil.copy(ROOT / ".env.example", env_file)
        print("[Setup] Created .env from .env.example")

    venv_py = VENV_DIR / ("Scripts/python.exe" if IS_WIN else "bin/python")
    force_reinstall = "--reinstall" in sys.argv
    req_hash = file_sha256(REQ_FILE)
    saved_py_hash = PY_MARKER.read_text(encoding="utf-8").strip() if PY_MARKER.exists() else ""
    gpu_info = detect_nvidia_gpu_info()

    if not venv_py.exists() or force_reinstall:
        print("\n============================================================")
        print("  SmartStudy v0.1 — First-Time Setup (Hardware Auto-Detect)")
        print("============================================================")
        if not venv_py.exists():
            print("[1/3] Creating virtual environment in backend/.venv ...")
            run([sys.executable, "-m", "venv", str(VENV_DIR)])
        run([str(venv_py), "-m", "pip", "install", "--upgrade", "pip"])

        print("[2/3] Installing PyTorch matched to your GPU/CPU...")
        install_pytorch(venv_py, gpu_info, reinstall=force_reinstall)

        print("[3/3] Installing backend libraries...")
        run([str(venv_py), "-m", "pip", "install", "-r", str(REQ_FILE)])
        PY_MARKER.write_text(req_hash, encoding="utf-8")
        print("[Setup] Backend environment is ready!\n")
    else:
        if gpu_info:
            ok, detail = verify_torch_cuda_kernel(venv_py)
            if not ok:
                print("\n============================================================")
                print(f"  [GPU Fix] Detected {gpu_info['name']} (CC {gpu_info['compute_cap']})")
                print("  Current PyTorch CUDA kernels do not support this GPU.")
                print("  Automatically installing a compatible CUDA PyTorch build...")
                print("============================================================")
                install_pytorch(venv_py, gpu_info, reinstall=True)
            else:
                print(f"[Hardware] GPU Verified Ready: {detail}")

        if saved_py_hash != req_hash:
            print("[Setup] requirements.txt updated — syncing Python dependencies...")
            run([str(venv_py), "-m", "pip", "install", "-r", str(REQ_FILE)])
            PY_MARKER.write_text(req_hash, encoding="utf-8")
            print("[Setup] Python dependencies synced!\n")

    npm_bin = shutil.which("npm.cmd" if IS_WIN else "npm")
    if PKG_FILE.exists():
        pkg_hash = file_sha256(PKG_FILE)
        saved_node_hash = NODE_MARKER.read_text(encoding="utf-8").strip() if NODE_MARKER.exists() else ""
        if not (FRONTEND / "node_modules").exists() or saved_node_hash != pkg_hash or force_reinstall:
            if not npm_bin:
                print("[ERROR] Node.js / npm is not installed. Please install Node.js 18+ and run again.")
                sys.exit(1)
            print("[Setup] Installing/syncing frontend Node packages...")
            run([npm_bin, "install"], cwd=FRONTEND)
            NODE_MARKER.parent.mkdir(parents=True, exist_ok=True)
            NODE_MARKER.write_text(pkg_hash, encoding="utf-8")

    return venv_py, npm_bin


def check_python_version():
    if sys.version_info < (3, 10):
        ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        print(f"[ERROR] SmartStudy requires Python 3.10+ (3.11+ recommended). Found Python {ver}.")
        print("        Install Python 3.11+ from https://www.python.org/downloads/ and try again.")
        sys.exit(1)


def main():
    check_python_version()
    # If SmartStudy is already running (e.g., user double-clicked start.bat twice), just open the browser!
    if is_url_up(BACKEND_HEALTH_URL, timeout=1.0) and is_url_up(FRONTEND_URL, timeout=1.0):
        print("[SmartStudy] Already running! Opening browser at http://localhost:5173 ...")
        webbrowser.open(FRONTEND_URL)
        return

    venv_py, npm_bin = ensure_setup()

    if not (BACKEND / "main.py").exists() or not PKG_FILE.exists():
        print("Setup complete, but backend/main.py or frontend/package.json is missing.")
        return

    if not npm_bin:
        print("[ERROR] Node.js / npm not found in PATH.")
        sys.exit(1)

    if SHUTDOWN_SIGNAL_FILE.exists():
        SHUTDOWN_SIGNAL_FILE.unlink(missing_ok=True)

    env = os.environ.copy()
    env["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    env["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
    env["SMARTSTUDY_SHUTDOWN_FILE"] = str(SHUTDOWN_SIGNAL_FILE)

    dev_reload = "--dev" in sys.argv
    uvicorn_cmd = [str(venv_py), "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"]
    if dev_reload:
        uvicorn_cmd.append("--reload")

    print("Starting SmartStudy Backend  -> http://127.0.0.1:8000")
    backend_proc = subprocess.Popen(uvicorn_cmd, cwd=BACKEND, env=env)

    print("Waiting for Backend API to finish booting...")
    if not wait_for_url(BACKEND_HEALTH_URL, timeout_sec=45.0, proc=backend_proc):
        print("[ERROR] Backend failed to start within 45 seconds. Check logs above.")
        terminate_tree(backend_proc)
        sys.exit(1)

    print("Backend is READY! Starting SmartStudy Frontend -> http://localhost:5173")
    frontend_proc = subprocess.Popen([npm_bin, "run", "dev"], cwd=FRONTEND, env=env)

    wait_for_url(FRONTEND_URL, timeout_sec=20.0, proc=frontend_proc)
    webbrowser.open(FRONTEND_URL)
    print("\nSmartStudy v0.1 is LIVE at http://localhost:5173")
    print("Use the 'Shut Down' button in the web app (or close the browser tab) to exit cleanly.\n")

    try:
        while True:
            if SHUTDOWN_SIGNAL_FILE.exists():
                print("\n[SmartStudy] Shutdown signal received from web app. Stopping servers...")
                SHUTDOWN_SIGNAL_FILE.unlink(missing_ok=True)
                break
            if backend_proc.poll() is not None:
                print("\n[SmartStudy] Backend server stopped.")
                break
            if frontend_proc.poll() is not None:
                print("\n[SmartStudy] Frontend server stopped.")
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[SmartStudy] Shutting down cleanly...")
    finally:
        terminate_tree(frontend_proc)
        terminate_tree(backend_proc)
        print("[SmartStudy] All processes stopped. Goodbye!")


if __name__ == "__main__":
    main()
