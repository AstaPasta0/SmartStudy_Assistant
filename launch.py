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


def find_nvidia_smi() -> str | None:
    """Locates nvidia-smi even on Windows laptops where NVSMI is not added to PATH."""
    found = shutil.which("nvidia-smi")
    if found:
        return found
    if IS_WIN:
        sys_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        prog_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        prog_w64 = Path(os.environ.get("ProgramW6432", r"C:\Program Files"))
        candidates = [
            sys_root / "System32" / "nvidia-smi.exe",
            prog_files / "NVIDIA Corporation" / "NVSMI" / "nvidia-smi.exe",
            prog_w64 / "NVIDIA Corporation" / "NVSMI" / "nvidia-smi.exe",
        ]
        for cand in candidates:
            if cand.exists():
                return str(cand)
    return None


def detect_windows_nvidia_adapter_name() -> str | None:
    """Fallback WMI probe to catch NVIDIA GPUs whose drivers are missing/broken."""
    if not IS_WIN:
        return None
    try:
        res = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                "(Get-CimInstance Win32_VideoController | Where-Object { $_.Name -match 'NVIDIA' } | Select-Object -First 1 -ExpandProperty Name)",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        name = (res.stdout or "").strip()
        return name if name else None
    except Exception:
        return None


def detect_nvidia_gpu_info():
    """Returns dict(name, compute_cap, driver_cuda, vram_mb) or None if no working NVIDIA driver."""
    if IS_MAC:
        return None
    nvsmi = find_nvidia_smi()
    if not nvsmi:
        adapter = detect_windows_nvidia_adapter_name()
        if adapter:
            print("\n============================================================")
            print(f"  [Driver WARNING] Found '{adapter}', but nvidia-smi is missing!")
            print("  Please install/update the official NVIDIA Driver so SmartStudy can use your GPU.")
            print("============================================================\n")
        return None
    try:
        q = subprocess.run(
            [nvsmi, "--query-gpu=name,compute_cap,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if q.returncode != 0 or not q.stdout.strip():
            # Fallback query without memory.total for very old drivers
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
        cc = 0.0
        if len(parts) > 1:
            try:
                cc = float(parts[1])
            except ValueError:
                cc = 0.0
        vram_mb = 0
        if len(parts) > 2:
            try:
                vram_mb = int(float(parts[2]))
            except ValueError:
                vram_mb = 0

        driver_cuda = 0.0
        full = subprocess.run([nvsmi], capture_output=True, text=True, timeout=5)
        m = re.search(r"CUDA Version:\s*(\d+\.\d+)", full.stdout or "")
        if m:
            driver_cuda = float(m.group(1))
        return {"name": name, "compute_cap": cc, "driver_cuda": driver_cuda, "vram_mb": vram_mb}
    except Exception:
        return None


def verify_torch_cuda_kernel(venv_py: Path) -> tuple[bool, str]:
    """Runs an actual CUDA matrix multiplication inside .venv to prove kernels match this GPU."""
    test_code = (
        "import torch; "
        "assert torch.cuda.is_available(), f'CUDA unavailable in PyTorch {torch.__version__}'; "
        "x = torch.ones((8, 8), device='cuda', dtype=torch.float32); "
        "y = (x @ x).sum().item(); "
        "torch.cuda.synchronize(); "
        "assert abs(y - 512.0) < 1e-3, f'Unexpected matmul result: {y}'; "
        "free_b, total_b = torch.cuda.mem_get_info(0); "
        "print(f'{torch.__version__}|{torch.cuda.get_device_name(0)}|{free_b/1024**3:.1f}/{total_b/1024**3:.1f} GB free')"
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
    """
    Returns ordered PyTorch CUDA wheel index URLs matched to GPU compute capability
    AND NVIDIA driver CUDA ceiling (never wasting GBs on wheels newer than the driver).
    """
    cc = gpu_info.get("compute_cap", 0.0)
    drv = gpu_info.get("driver_cuda", 0.0)

    if cc >= 10.0:
        # RTX 50-series (Blackwell, sm_120+) requires CUDA 12.8+
        ordered = [
            (13.0, "https://download.pytorch.org/whl/cu130"),
            (12.8, "https://download.pytorch.org/whl/cu128"),
            (13.2, "https://download.pytorch.org/whl/cu132"),
            (13.4, "https://download.pytorch.org/whl/cu134"),
        ]
    else:
        # RTX 40xx / 30xx / 20xx / GTX 16xx (including RTX 4060 Laptop sm_89)
        ordered = [
            (12.8, "https://download.pytorch.org/whl/cu128"),
            (13.2, "https://download.pytorch.org/whl/cu132"),
            (13.0, "https://download.pytorch.org/whl/cu130"),
            (12.6, "https://download.pytorch.org/whl/cu126"),
            (12.4, "https://download.pytorch.org/whl/cu124"),
            (12.1, "https://download.pytorch.org/whl/cu121"),
            (13.4, "https://download.pytorch.org/whl/cu134"),
            (11.8, "https://download.pytorch.org/whl/cu118"),
        ]

    if drv > 0.0:
        compatible = [url for req, url in ordered if req <= drv + 0.01]
        if compatible:
            return compatible
        # Driver is older than every supported wheel (e.g. Blackwell on CUDA 12.6 driver)
        return [url for _, url in ordered[:2]]
    return [url for _, url in ordered]


def install_pytorch(venv_py: Path, gpu_info: dict | None, reinstall: bool = False):
    if gpu_info:
        vram_note = f", {gpu_info['vram_mb'] / 1024:.1f} GB VRAM" if gpu_info.get("vram_mb") else ""
        print(
            f"  -> NVIDIA GPU detected: {gpu_info['name']} "
            f"(CC {gpu_info['compute_cap']}, Driver CUDA {gpu_info['driver_cuda'] or 'unknown'}{vram_note})"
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
                print(f"  -> Installed from {index_url}, but GPU kernel check failed ({detail[:140]}). Trying next...")
                subprocess.run(
                    [str(venv_py), "-m", "pip", "uninstall", "-y", "torch", "torchvision"],
                    check=False,
                )
            except subprocess.CalledProcessError:
                print(f"  -> Wheel unavailable on {index_url}, trying next...")

        print("\n============================================================")
        print("  [WARNING] Could not verify a matching CUDA PyTorch wheel!")
        print(f"  Detected GPU: {gpu_info['name']} | Driver CUDA: {gpu_info.get('driver_cuda') or 'unknown'}")
        print("  Fix: Update your NVIDIA Driver via the NVIDIA App (https://www.nvidia.com/drivers)")
        print("       then run:  python launch.py --reinstall")
        print("  Falling back to CPU PyTorch for now (use 'Fast' mode in the UI).")
        print("============================================================\n")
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


def warn_if_onedrive():
    if IS_WIN and "onedrive" in str(ROOT).lower():
        print("\n[Tip] SmartStudy is running inside a OneDrive-synced folder:")
        print(f"      {ROOT}")
        print("      OneDrive can slow down installs or lock SQLite files. For best speed,")
        print("      move the project to a regular local folder like C:\\Projects\\SmartStudy_Assistant.\n")


def run_gpu_diagnostics():
    print("\n============================================================")
    print("  SmartStudy Hardware & CUDA Diagnostics")
    print("============================================================")
    print(f"  Project Folder : {ROOT}")
    print(f"  Python         : {sys.version.split()[0]} ({sys.executable})")
    nvsmi = find_nvidia_smi()
    print(f"  nvidia-smi     : {nvsmi or 'NOT FOUND'}")
    gpu_info = detect_nvidia_gpu_info()
    print(f"  Detected GPU   : {gpu_info or 'None (CPU/MPS)'}")
    venv_py = VENV_DIR / ("Scripts/python.exe" if IS_WIN else "bin/python")
    if venv_py.exists():
        ok, detail = verify_torch_cuda_kernel(venv_py)
        print(f"  .venv CUDA OK  : {ok} -> {detail}")
    else:
        print("  .venv Status   : Not created yet (run start.bat first)")
    print("============================================================\n")


def ensure_setup():
    warn_if_onedrive()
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

        if gpu_info:
            ok, detail = verify_torch_cuda_kernel(venv_py)
            if not ok:
                print("[GPU Repair] Re-locking CUDA PyTorch build after library sync...")
                install_pytorch(venv_py, gpu_info, reinstall=True)
            else:
                print(f"[Hardware] GPU Verified Ready: {detail}")
        print("[Setup] Backend environment is ready!\n")
    else:
        if saved_py_hash != req_hash:
            print("[Setup] requirements.txt updated — syncing Python dependencies...")
            run([str(venv_py), "-m", "pip", "install", "-r", str(REQ_FILE)])
            PY_MARKER.write_text(req_hash, encoding="utf-8")
            print("[Setup] Python dependencies synced!\n")

        if gpu_info:
            ok, detail = verify_torch_cuda_kernel(venv_py)
            if not ok:
                print("\n============================================================")
                print(f"  [GPU Auto-Fix] Detected {gpu_info['name']} (CC {gpu_info['compute_cap']})")
                print(f"  Current .venv PyTorch cannot run CUDA ({detail[:120]}).")
                print("  Automatically installing a matching CUDA PyTorch build...")
                print("============================================================")
                install_pytorch(venv_py, gpu_info, reinstall=True)
            else:
                print(f"[Hardware] GPU Verified Ready: {detail}")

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
    if "--check-gpu" in sys.argv:
        run_gpu_diagnostics()
        return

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
    else:
        # Keep terminal clean so Stage 0 logs & Hugging Face download progress bars aren't mangled by /status polling
        uvicorn_cmd.append("--no-access-log")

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
