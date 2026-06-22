"""
Analyzes captured frames to detect protection-triggered black screens.

Samples pixels at a stride for performance on large resolutions.
A frame is considered "black" if >BLACK_RATIO of sampled pixels are
near-black (R,G,B all < 15). Five consecutive black frames triggers
a layer fallback in main.py.
"""

import io
from PIL import Image

BLACK_RATIO = 0.90
PIXEL_STRIDE = 8   # sample 1 of every N pixels
BLACK_FRAMES_TO_FALLBACK = 5


def analyze(jpeg_bytes: bytes) -> dict:
    img = Image.open(io.BytesIO(jpeg_bytes)).convert("RGB")
    w, h = img.size
    pixels = list(img.getdata())

    sampled = pixels[::PIXEL_STRIDE]
    total = len(sampled)
    black_count = sum(1 for r, g, b in sampled if r < 15 and g < 15 and b < 15)
    ratio = black_count / total if total else 0.0

    return {
        "is_black": ratio >= BLACK_RATIO,
        "black_ratio": ratio,
        "resolution": (w, h),
        "size_kb": len(jpeg_bytes) // 1024,
    }
