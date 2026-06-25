# =============================================================================
# utils.py — Shared helper functions
# =============================================================================

import os
import urllib.request
import logging

logger = logging.getLogger(__name__)

# ─── MediaPipe model downloader ───────────────────────────────────────────────
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

def ensure_model(model_path: str) -> bool:
    """
    Download the MediaPipe HandLandmarker .task file if it is not already
    present on disk.  Returns True on success, False on failure.

    The model is ~25 MB and only downloaded once.
    """
    if os.path.exists(model_path):
        logger.info(f"Model already present at {model_path}")
        return True

    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    logger.info(f"Downloading HandLandmarker model → {model_path}")
    try:
        urllib.request.urlretrieve(MODEL_URL, model_path)
        logger.info("Model download complete.")
        return True
    except Exception as exc:
        logger.error(f"Model download failed: {exc}")
        return False


# ─── Colour conversion ────────────────────────────────────────────────────────

def hex_to_bgr(hex_color: str) -> tuple[int, int, int]:
    """
    Convert a CSS hex colour ("#RRGGBB" or "#RGB") to an OpenCV BGR tuple.

    Example:
        hex_to_bgr("#FF2D78")  →  (120, 45, 255)
    """
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return (b, g, r)   # OpenCV uses BGR


def bgr_to_hex(bgr: tuple[int, int, int]) -> str:
    """Convert an OpenCV BGR tuple back to a CSS hex string."""
    b, g, r = bgr
    return f"#{r:02X}{g:02X}{b:02X}"


# ─── Coordinate helpers ───────────────────────────────────────────────────────

def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp *value* to the inclusive range [lo, hi]."""
    return max(lo, min(hi, value))


def landmark_to_pixel(lm, frame_w: int, frame_h: int) -> tuple[int, int]:
    """
    Convert a normalised MediaPipe landmark (x, y in [0, 1]) to pixel
    coordinates for a frame of size (frame_w × frame_h).

    The x-axis is **mirrored** so the drawing canvas feels like a mirror
    (natural for the user).
    """
    px = int(lm.x * frame_w)
    py = int(lm.y * frame_h)
    return (px, py)


# ─── Exponential moving-average smoother ─────────────────────────────────────

class PointSmoother:
    """
    Keeps a short rolling buffer and returns a smoothed (x, y) using
    exponential moving average.  Reduces jitter from hand tremor.

    Usage:
        smoother = PointSmoother(alpha=0.4)
        smooth_pt = smoother.update((raw_x, raw_y))
    """

    def __init__(self, alpha: float = 0.4):
        """
        alpha: smoothing factor in (0, 1].
               Lower  → smoother but more lag.
               Higher → less smooth but more responsive.
        """
        self.alpha = alpha
        self._sx: float | None = None
        self._sy: float | None = None

    def update(self, point: tuple[int, int]) -> tuple[int, int]:
        x, y = point
        if self._sx is None:
            self._sx, self._sy = float(x), float(y)
        else:
            self._sx = self.alpha * x + (1 - self.alpha) * self._sx
            self._sy = self.alpha * y + (1 - self.alpha) * self._sy
        return (int(self._sx), int(self._sy))

    def reset(self):
        """Call this whenever the pen lifts so there is no position memory."""
        self._sx = self._sy = None
