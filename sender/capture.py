"""
Screen capture using CGDisplayCreateImage (macOS framebuffer level).

mss on macOS calls CGDisplayCreateImage under the hood, which captures
directly from the display framebuffer — bypassing kCGWindowSharingNone
flags that apps like Zoom, Discord, Netflix, etc. set on their windows.
This is fundamentally different from CGWindowListCreateImage which
respects per-window sharing restrictions.
"""

import mss
import mss.tools
from PIL import Image
import io


def list_monitors() -> list[dict]:
    with mss.mss() as sct:
        # monitors[0] is the virtual full-desktop monitor (all screens combined)
        # monitors[1..n] are individual physical displays
        return list(sct.monitors)


def capture_frame(monitor_index: int = 0, quality: int = 70) -> bytes:
    """
    Capture a single frame and return JPEG bytes.

    monitor_index=0 -> all monitors combined
    monitor_index=1 -> primary display
    """
    with mss.mss() as sct:
        monitors = sct.monitors
        if monitor_index >= len(monitors):
            monitor_index = 0
        monitor = monitors[monitor_index]
        shot = sct.grab(monitor)
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=False)
        return buf.getvalue()
