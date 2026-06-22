"""
Layer A — mss → CGDisplayCreateImage

Captures the display framebuffer directly. Bypasses kCGWindowSharingNone
per-window flags. Does NOT create a ScreenCaptureKit or AVCapture session,
so it produces no recording indicator and is invisible to session-based
detection mechanisms.
"""

import io
import mss
from PIL import Image
from .base import CaptureMethod


class LevelA(CaptureMethod):
    layer = "A"
    name = "CGDisplayCreateImage (mss)"

    def grab(self, monitor: int, quality: int) -> bytes:
        with mss.mss() as sct:
            monitors = sct.monitors
            m = monitors[min(monitor, len(monitors) - 1)]
            shot = sct.grab(m)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=quality, optimize=False)
            return buf.getvalue()
