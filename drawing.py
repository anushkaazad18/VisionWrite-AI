# =============================================================================
# drawing.py — Virtual canvas with brush, eraser, undo/redo
# =============================================================================

import cv2
import numpy as np
import os
import time
import logging
from collections import deque
from config import Config
from utils import hex_to_bgr, PointSmoother

logger = logging.getLogger(__name__)


class DrawingCanvas:
    """
    Manages a NumPy canvas and exposes draw / erase / undo / redo / save.

    The canvas is a uint8 BGR image the same size as the webcam frame.
    It is composited onto the live video frame before JPEG encoding.
    """

    MAX_HISTORY = 30   # maximum undo steps

    def __init__(self, width: int, height: int):
        self.width  = width
        self.height = height

        self._canvas  = self._blank()
        self._history: deque = deque(maxlen=self.MAX_HISTORY)
        self._future:  list  = []   # redo stack

        self._color      = hex_to_bgr(Config.DEFAULT_COLOR)
        self._brush_size = Config.DEFAULT_BRUSH
        self._eraser_size= Config.DEFAULT_ERASER
        self._mode       = "draw"   # "draw" | "erase"

        self._smoother   = PointSmoother(alpha=0.35)
        self._prev_point: tuple[int, int] | None = None
        self._pen_down   = False

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def color(self) -> tuple[int, int, int]:
        return self._color

    @color.setter
    def color(self, hex_str: str):
        self._color = hex_to_bgr(hex_str)

    @property
    def brush_size(self) -> int:
        return self._brush_size

    @brush_size.setter
    def brush_size(self, value: int):
        self._brush_size = max(1, min(50, int(value)))

    @property
    def eraser_size(self) -> int:
        return self._eraser_size

    @eraser_size.setter
    def eraser_size(self, value: int):
        self._eraser_size = max(5, min(100, int(value)))

    @property
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, m: str):
        if m in ("draw", "erase"):
            self._mode = m

    # ── Core drawing API ──────────────────────────────────────────────────────

    def pen_down(self, point: tuple[int, int]):
        """Called when the finger enters drawing state."""
        if not self._pen_down:
            self._save_history()
            self._pen_down = True
            self._smoother.reset()
        smooth = self._smoother.update(point)
        self._stroke(smooth)
        self._prev_point = smooth

    def pen_up(self):
        """Called when the finger leaves drawing state."""
        self._pen_down  = False
        self._prev_point = None
        self._smoother.reset()
        self._future.clear()   # new stroke invalidates redo stack

    def update_from_gesture(self, gesture: str, fingertip: tuple[int, int] | None):
        """
        Main entry point called once per frame from app.py.

        gesture:   string from GestureRecognizer.update()
        fingertip: pixel coordinates of INDEX_TIP (or None)
        """
        if gesture == "draw" and fingertip:
            self.pen_down(fingertip)
        elif gesture == "erase" and fingertip:
            self._mode = "erase"
            self.pen_down(fingertip)
            self._mode = "draw"   # auto-reset after one erase frame
        elif gesture == "clear":
            self.clear()
        else:
            self.pen_up()

    # ── Canvas operations ─────────────────────────────────────────────────────

    def clear(self):
        """Wipe the canvas."""
        self._save_history()
        self._canvas = self._blank()
        logger.info("Canvas cleared.")

    def undo(self):
        """Restore the previous canvas state."""
        if self._history:
            self._future.append(self._canvas.copy())
            self._canvas = self._history.pop()
            logger.info("Undo.")

    def redo(self):
        """Re-apply the next canvas state."""
        if self._future:
            self._history.append(self._canvas.copy())
            self._canvas = self._future.pop()
            logger.info("Redo.")

    def composite(self, frame: np.ndarray) -> np.ndarray:
        """
        Blend the drawing canvas onto a BGR webcam frame using alpha compositing.
        Canvas pixels that are still background colour are treated as
        transparent so the video shows through.
        """
        bg = np.array(Config.CANVAS_BG, dtype=np.uint8)
        mask = np.any(self._canvas != bg, axis=2)

        out = frame.copy()
        if mask.any():
            canvas_px = self._canvas[mask].reshape(-1, 1, 3).astype(np.float32)
            frame_px  = frame[mask].reshape(-1, 1, 3).astype(np.float32)
            blended   = (canvas_px * 0.85 + frame_px * 0.15).clip(0, 255).astype(np.uint8)
            out[mask] = blended.reshape(-1, 3)
        return out
        

    def save(self) -> str:
        """
        Save the current canvas as a PNG and return the file path.
        The background is kept dark (not transparent) for simplicity.
        """
        ts   = time.strftime("%Y%m%d_%H%M%S")
        path = os.path.join(Config.SAVE_DIR, f"drawing_{ts}.png")
        cv2.imwrite(path, self._canvas)
        logger.info(f"Saved drawing to {path}")
        return path

    def get_canvas_jpeg(self) -> bytes:
        """Return the raw canvas as JPEG bytes (for a separate canvas endpoint)."""
        _, buf = cv2.imencode(".jpg", self._canvas, [cv2.IMWRITE_JPEG_QUALITY, 90])
        return buf.tobytes()

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _blank(self) -> np.ndarray:
        canvas = np.full((self.height, self.width, 3), Config.CANVAS_BG, dtype=np.uint8)
        return canvas

    def _stroke(self, point: tuple[int, int]):
        """Draw a dot or a line segment from _prev_point to point."""
        if self._mode == "erase":
            color = Config.CANVAS_BG
            size  = self._eraser_size
        else:
            color = self._color
            size  = self._brush_size

        if self._prev_point:
            cv2.line(self._canvas, self._prev_point, point, color, size, lineType=cv2.LINE_AA)
        else:
            cv2.circle(self._canvas, point, size // 2, color, -1, lineType=cv2.LINE_AA)

    def _save_history(self):
        """Push current canvas onto the undo stack."""
        self._history.append(self._canvas.copy())
