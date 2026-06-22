"""
Layer B — PyObjC Quartz direct (CGDisplayCreateImage)

Calls CGDisplayCreateImage through PyObjC instead of mss, using a
different code path and process footprint. This avoids mss's Python
module signature while keeping the same framebuffer-level capture.
Useful when protection software fingerprints mss-specific patterns.
"""

import io
from PIL import Image
from .base import CaptureMethod


class LevelB(CaptureMethod):
    layer = "B"
    name = "CGDisplayCreateImage (PyObjC Quartz)"

    def grab(self, monitor: int, quality: int) -> bytes:
        import Quartz.CoreGraphics as CG

        err, display_ids, _ = CG.CGGetActiveDisplayList(32, None, None)
        if err != 0 or not display_ids:
            raise RuntimeError(f"CGGetActiveDisplayList error: {err}")

        display_id = display_ids[min(monitor, len(display_ids) - 1)]
        cg_image = CG.CGDisplayCreateImage(display_id)
        if cg_image is None:
            raise RuntimeError("CGDisplayCreateImage returned None")

        width = CG.CGImageGetWidth(cg_image)
        height = CG.CGImageGetHeight(cg_image)

        provider = CG.CGImageGetDataProvider(cg_image)
        raw = CG.CGDataProviderCopyData(provider)

        img = Image.frombuffer("RGBA", (width, height), bytes(raw), "raw", "BGRA", 0, 1)
        img = img.convert("RGB")

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=False)
        return buf.getvalue()
