import os
from pathlib import Path
from dotenv import load_dotenv
import torch

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
load_dotenv(ROOT_DIR / ".env")

os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"

_custom_cache = os.getenv("HF_CACHE_DIR", "").strip()
if _custom_cache:
    _cache_path = (ROOT_DIR / _custom_cache).resolve()
    _cache_path.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(_cache_path)

DATA_DIR = ROOT_DIR / "data"
SUBJECTS_DIR = DATA_DIR / "subjects"
DATA_DIR.mkdir(parents=True, exist_ok=True)
SUBJECTS_DIR.mkdir(parents=True, exist_ok=True)

SHUTDOWN_SIGNAL_FILE = Path(
    os.getenv("SMARTSTUDY_SHUTDOWN_FILE", str(DATA_DIR / ".shutdown_signal"))
)
AUTO_SHUTDOWN_ON_CLOSE = os.getenv("AUTO_SHUTDOWN_ON_CLOSE", "true").strip().lower() in (
    "1", "true", "yes", "on"
)


def _resolve_db_url() -> str:
    raw = os.getenv("DATABASE_URL", "").strip()
    if not raw or raw.startswith("sqlite:///../data/"):
        return f"sqlite:///{(DATA_DIR / 'smartstudy.db').as_posix()}"
    return raw


def _probe_hardware():
    """Detects and live-tests GPU execution so incompatible CUDA wheels never silently crash."""
    mode = os.getenv("DEVICE_MODE", "auto").strip().lower()
    info = {
        "device": "cpu",
        "gpu_name": None,
        "compute_cap": None,
        "vram_gb": None,
        "free_vram_gb": None,
        "cuda_verified": False,
        "warning": None,
    }

    want_cuda = mode == "cuda" or (mode == "auto" and torch.cuda.is_available())
    if want_cuda and torch.cuda.is_available():
        try:
            props = torch.cuda.get_device_properties(0)
            info["gpu_name"] = props.name
            info["compute_cap"] = f"{props.major}.{props.minor}"
            info["vram_gb"] = round(props.total_memory / (1024 ** 3), 1)
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            if hasattr(torch, "set_float32_matmul_precision"):
                torch.set_float32_matmul_precision("high")
            x = torch.ones((4, 4), device="cuda", dtype=torch.float32)
            _ = (x @ x).sum().item()
            torch.cuda.synchronize()
            try:
                free_b, _ = torch.cuda.mem_get_info(0)
                info["free_vram_gb"] = round(free_b / (1024 ** 3), 1)
            except Exception:
                info["free_vram_gb"] = info["vram_gb"]
            info["device"] = "cuda"
            info["cuda_verified"] = True
            return info
        except Exception as exc:
            info["warning"] = (
                f"CUDA kernel test failed on {info['gpu_name'] or 'GPU'}: {exc}. "
                "Falling back to CPU. Run start.bat to auto-install a compatible CUDA PyTorch wheel."
            )
            print(f"[Hardware WARNING] {info['warning']}")

    want_mps = mode == "mps" or (
        mode == "auto" and hasattr(torch.backends, "mps") and torch.backends.mps.is_available()
    )
    if want_mps and hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        info["device"] = "mps"
        info["gpu_name"] = "Apple Silicon (MPS)"
        return info

    return info


def _resolve_vision_batch_size(hw_info: dict) -> int:
    """
    Auto-scales Vision batch size using BOTH total and currently free VRAM.
    Prevents Windows WDDM Shared-GPU-Memory spillover (10x-20x slowdown) on 6-8 GB laptops
    like RTX 4060 Laptop while keeping 12 GB+ GPUs (e.g. RTX 5070) at full batch=6.
    """
    raw = os.getenv("VISION_BATCH_SIZE", "auto").strip().lower()
    if raw.isdigit():
        return max(1, min(8, int(raw)))
    if hw_info["device"] == "cuda":
        vram = hw_info.get("vram_gb") or 0.0
        free_vram = hw_info.get("free_vram_gb")
        if free_vram is None:
            free_vram = vram
        if vram >= 10.5:
            if free_vram >= 8.5:
                return 6
            if free_vram >= 6.5:
                return 3
            return 1
        if vram >= 7.5:
            # 8 GB GPUs (RTX 4060/3070 Laptop): Qwen3-VL-2B (~4.3 GB) + Windows (~1.2 GB)
            # leaves ~2.2-2.5 GB headroom -> batch=2 when clean, batch=1 if VRAM is busy.
            return 2 if free_vram >= 6.3 else 1
        return 1
    return 1


HARDWARE_INFO = _probe_hardware()
DATABASE_URL = _resolve_db_url()
DEVICE = HARDWARE_INFO["device"]
VISION_MODE = os.getenv("VISION_MODE", "auto").strip().lower()  # auto | on | off

VISION_CHAT_MODEL = os.getenv("VISION_CHAT_MODEL", "Qwen/Qwen3-VL-2B-Instruct")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

STAGE0_LORA_PATH = ROOT_DIR / os.getenv("STAGE0_LORA_PATH", "backend/adapters/stage0_vision_lora")
STAGE2_LORA_PATH = ROOT_DIR / os.getenv("STAGE2_LORA_PATH", "backend/adapters/stage2_quiz_lora")

RERANK_THRESHOLD = float(os.getenv("RERANK_THRESHOLD", "0.20"))
TOP_K_RETRIEVAL = int(os.getenv("TOP_K_RETRIEVAL", "10"))
TOP_K_CONTEXT = int(os.getenv("TOP_K_CONTEXT", "5"))
MAX_SLIDE_IMAGE_PX = int(os.getenv("MAX_SLIDE_IMAGE_PX", "640"))
MAX_FIGURE_IMAGE_PX = int(os.getenv("MAX_FIGURE_IMAGE_PX", "560"))
VISION_MAX_TOKENS = int(os.getenv("VISION_MAX_TOKENS", "240"))
VISION_FIGURE_MAX_TOKENS = int(os.getenv("VISION_FIGURE_MAX_TOKENS", "115"))
VISION_BATCH_SIZE = _resolve_vision_batch_size(HARDWARE_INFO)
