import asyncio
import json
import time

# ANSI colors
_C = {
    "A": "\033[34m", "B": "\033[35m", "C": "\033[33m", "D": "\033[31m",
    "OK": "\033[32m", "INFO": "\033[37m", "WARN": "\033[33m", "ERROR": "\033[31m",
    "RST": "\033[0m",
}

_queue: asyncio.Queue | None = None


def init() -> None:
    global _queue
    _queue = asyncio.Queue(maxsize=256)


def _emit(layer: str, level: str, message: str) -> None:
    ts = time.strftime("%H:%M:%S")
    lc = _C.get(layer, "")
    vc = _C.get(level, "")
    r = _C["RST"]
    print(f"[{ts}] [{lc}Layer {layer}{r}] [{vc}{level}{r}] {message}")

    if _queue is not None:
        event = json.dumps({
            "type": "telemetry",
            "layer": layer,
            "level": level,
            "message": message,
            "ts": time.time(),
        })
        try:
            _queue.put_nowait(event)
        except asyncio.QueueFull:
            pass


def ok(layer: str, msg: str) -> None:    _emit(layer, "OK", msg)
def info(layer: str, msg: str) -> None:  _emit(layer, "INFO", msg)
def warn(layer: str, msg: str) -> None:  _emit(layer, "WARN", msg)
def error(layer: str, msg: str) -> None: _emit(layer, "ERROR", msg)


async def drain(ws) -> None:
    """Flush all pending telemetry events over the WebSocket."""
    if _queue is None:
        return
    while not _queue.empty():
        try:
            event = _queue.get_nowait()
            await ws.send(event)
        except Exception:
            break
