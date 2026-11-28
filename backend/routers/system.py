import time
import threading
from typing import Dict
from fastapi import APIRouter, Query
from core.config import SHUTDOWN_SIGNAL_FILE, AUTO_SHUTDOWN_ON_CLOSE

router = APIRouter(prefix="/system", tags=["System Lifecycle"])

_LOCK = threading.Lock()
_ACTIVE_TABS: Dict[str, float] = {}
_HAD_CLIENT = False
_ALL_CLOSED_SINCE: float | None = None
_SHUTDOWN_TRIGGERED = False
_MONITOR_STARTED = False


def trigger_clean_shutdown(reason: str = "User requested shutdown"):
    global _SHUTDOWN_TRIGGERED
    with _LOCK:
        if _SHUTDOWN_TRIGGERED:
            return
        _SHUTDOWN_TRIGGERED = True
    print(f"[System] Triggering clean shutdown: {reason}")
    try:
        SHUTDOWN_SIGNAL_FILE.parent.mkdir(parents=True, exist_ok=True)
        SHUTDOWN_SIGNAL_FILE.write_text(reason, encoding="utf-8")
    except Exception as exc:
        print(f"[System] Failed to write shutdown signal: {exc}")


def _monitor_loop():
    """
    Shuts down SmartStudy cleanly ~8s after all browser tabs close (survives F5 refreshes).
    Uses a 125s stale-heartbeat timeout so backgrounded browser tabs (which Chrome/Edge throttle
    to 1 timer/min) are NEVER falsely killed while still open.
    """
    global _ALL_CLOSED_SINCE
    while True:
        time.sleep(1.5)
        if not AUTO_SHUTDOWN_ON_CLOSE:
            continue
        now = time.time()
        should_stop = False
        reason = ""
        with _LOCK:
            if _SHUTDOWN_TRIGGERED or not _HAD_CLIENT:
                continue
            stale = [cid for cid, ts in _ACTIVE_TABS.items() if now - ts > 125.0]
            for cid in stale:
                _ACTIVE_TABS.pop(cid, None)

            if len(_ACTIVE_TABS) == 0:
                if _ALL_CLOSED_SINCE is None:
                    _ALL_CLOSED_SINCE = now
                elif now - _ALL_CLOSED_SINCE >= 8.0:
                    should_stop = True
                    reason = "All browser tabs closed"
            else:
                _ALL_CLOSED_SINCE = None

        if should_stop:
            trigger_clean_shutdown(reason)
            return


def start_lifecycle_monitor():
    global _MONITOR_STARTED
    with _LOCK:
        if _MONITOR_STARTED:
            return
        t = threading.Thread(target=_monitor_loop, name="SmartStudy-AutoShutdown", daemon=True)
        t.start()
        _MONITOR_STARTED = True


@router.post("/heartbeat")
def heartbeat(client_id: str = Query(..., min_length=2)):
    global _HAD_CLIENT, _ALL_CLOSED_SINCE
    with _LOCK:
        _HAD_CLIENT = True
        _ACTIVE_TABS[client_id] = time.time()
        _ALL_CLOSED_SINCE = None
    return {"ok": True}


@router.post("/tab-closed")
def tab_closed(client_id: str = Query(..., min_length=2)):
    global _ALL_CLOSED_SINCE
    with _LOCK:
        _ACTIVE_TABS.pop(client_id, None)
        if _HAD_CLIENT and len(_ACTIVE_TABS) == 0:
            _ALL_CLOSED_SINCE = time.time()
    return {"ok": True}


@router.post("/shutdown")
def shutdown_now():
    trigger_clean_shutdown("Shut Down button clicked in web app")
    return {"shutting_down": True}
