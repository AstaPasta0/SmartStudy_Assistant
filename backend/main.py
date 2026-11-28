from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import (
    DEVICE,
    HARDWARE_INFO,
    VISION_MODE,
    VISION_CHAT_MODEL,
    EMBEDDING_MODEL,
    RERANKER_MODEL,
    AUTO_SHUTDOWN_ON_CLOSE,
)
from core.database import init_db, SessionLocal, Lecture
from core.model_manager import models
from routers import notebooks, chat, study_tools, analytics, system


def _recover_interrupted_lectures():
    """Resets any lecture interrupted mid-processing/paused back to 'uploaded' on server restart."""
    db = SessionLocal()
    try:
        stale = db.query(Lecture).filter(Lecture.status.in_(["processing", "queued", "paused"])).all()
        for lec in stale:
            lec.status = "uploaded"
            lec.processed_pages = 0
            lec.error_message = None
        if stale:
            db.commit()
            print(f"[SmartStudy] Reset {len(stale)} unfinished lecture(s) back to 'uploaded'.")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _recover_interrupted_lectures()
    system.start_lifecycle_monitor()
    gpu_label = HARDWARE_INFO.get("gpu_name") or DEVICE.upper()
    print(f"[SmartStudy v0.1] Backend online | Device: {DEVICE.upper()} ({gpu_label}) | Vision Mode: {VISION_MODE}")
    yield


app = FastAPI(title="SmartStudy AI Assistant API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(notebooks.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(study_tools.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(system.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0",
        "device": DEVICE,
        "gpu_name": HARDWARE_INFO.get("gpu_name"),
        "compute_cap": HARDWARE_INFO.get("compute_cap"),
        "vram_gb": HARDWARE_INFO.get("vram_gb"),
        "cuda_verified": HARDWARE_INFO.get("cuda_verified", False),
        "hardware_warning": HARDWARE_INFO.get("warning"),
        "vision_mode": VISION_MODE,
        "auto_shutdown_on_close": AUTO_SHUTDOWN_ON_CLOSE,
        "models": {
            "vision_chat": VISION_CHAT_MODEL,
            "embedding": EMBEDDING_MODEL,
            "reranker": RERANKER_MODEL,
            **models.loaded_status(),
        },
    }
