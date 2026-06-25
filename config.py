# =============================================================================
# config.py — Central configuration for VisionWrite AI
# =============================================================================
# All tuneable constants live here so you never hunt through code to tweak
# a threshold or colour.  Import with:  from config import Config

import os

class Config:
    # ── Flask ─────────────────────────────────────────────────────────────────
    SECRET_KEY   = os.environ.get("SECRET_KEY", "visionwrite-dev-key-2024")
    DEBUG        = os.environ.get("DEBUG", "false").lower() == "true"
    HOST         = os.environ.get("HOST", "0.0.0.0")
    PORT         = int(os.environ.get("PORT", 5000))

    # ── Camera / streaming ────────────────────────────────────────────────────
    CAMERA_INDEX      = 0          # 0 = default webcam
    FRAME_WIDTH       = 640
    FRAME_HEIGHT      = 480
    JPEG_QUALITY      = 80         # 1-100; lower = faster stream, less detail
    TARGET_FPS        = 30

    # ── MediaPipe HandLandmarker ───────────────────────────────────────────────
    # Path to the bundled .task model file (copied into assets/ at startup)
    MODEL_ASSET_PATH  = os.path.join("assets", "hand_landmarker.task")
    NUM_HANDS         = 1          # track one hand for performance
    MIN_DETECT_CONF   = 0.7        # detection confidence threshold
    MIN_PRESENCE_CONF = 0.7        # landmark presence threshold
    MIN_TRACK_CONF    = 0.5        # inter-frame tracking threshold

    # ── Drawing defaults ──────────────────────────────────────────────────────
    DEFAULT_COLOR     = "#00FFAA"  # neon mint — shows nicely on dark canvas
    DEFAULT_BRUSH     = 5          # pixels
    DEFAULT_ERASER    = 30         # pixels
    CANVAS_BG         = (15, 15, 25)   # very dark navy (BGR for OpenCV)
    SMOOTHING_WINDOW  = 5          # points kept for exponential smoothing

    # ── Gesture thresholds ────────────────────────────────────────────────────
    # How many consecutive frames a gesture must be held before it triggers.
    # Increase to reduce false positives; decrease for snappier response.
    GESTURE_DEBOUNCE_FRAMES = 8

    # ── Save directory ────────────────────────────────────────────────────────
    SAVE_DIR = os.path.join(os.path.dirname(__file__), "saved")
    os.makedirs(SAVE_DIR, exist_ok=True)

    # ── Colour palette exposed to the UI ─────────────────────────────────────
    # Each entry: (label, hex).  Edit freely — the toolbar reads this list.
    PALETTE = [
        ("Neon Mint",   "#00FFAA"),
        ("Hot Pink",    "#FF2D78"),
        ("Electric Blu","#00C8FF"),
        ("Amber",       "#FFB300"),
        ("Lime",        "#AAFF00"),
        ("White",       "#FFFFFF"),
        ("Red",         "#FF4444"),
        ("Purple",      "#CC44FF"),
    ]
