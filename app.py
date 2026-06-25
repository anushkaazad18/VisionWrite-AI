# =============================================================================
# app.py — Flask application + MJPEG video stream
# =============================================================================
# Run with:   python app.py
# Production: gunicorn -w 1 -b 0.0.0.0:5000 app:app
#
# Architecture
# ────────────
#   /              → serves index.html
#   /video_feed    → MJPEG stream (multipart/x-mixed-replace)
#   /api/color     → POST { color }    → update brush colour
#   /api/brush     → POST { size }     → update brush size
#   /api/eraser    → POST { size }     → update eraser size
#   /api/undo      → POST             → undo last stroke
#   /api/redo      → POST             → redo
#   /api/clear     → POST             → clear canvas
#   /api/save      → POST             → save PNG, returns { path, filename }
#   /api/status    → GET              → current tool state (for UI sync)

import cv2
import time
import threading
import logging
import json
from flask import Flask, Response, render_template, request, jsonify, send_from_directory
from dotenv import load_dotenv
load_dotenv()

from config       import Config
from hand_tracker import HandTracker
from gestures     import GestureRecognizer
from drawing      import DrawingCanvas
from utils        import landmark_to_pixel
from ai_analyzer  import AIAnalyzer

_analyzer = None
try:
    _analyzer = AIAnalyzer()
except Exception as e:
    logging.warning(f"AIAnalyzer not available: {e}")

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s"
)
logger = logging.getLogger(__name__)

# ── Flask app ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

# ── Shared mutable state (protected by a threading.Lock) ─────────────────────
state_lock = threading.Lock()

_state = {
    "gesture":   None,
    "fingertip": None,
    "fps":       0.0,
    "hand_visible": False,
    "tool":      "draw",   # "draw" | "erase"
}

# ── Global objects (initialised lazily in stream_frames) ─────────────────────
_tracker    = None
_recognizer = None
_canvas     = None
_cap        = None


def _init_globals():
    """Create all heavy objects once (called from the first streaming thread)."""
    global _tracker, _recognizer, _canvas, _cap

    _tracker    = HandTracker()
    _recognizer = GestureRecognizer(_tracker)
    _canvas     = DrawingCanvas(Config.FRAME_WIDTH, Config.FRAME_HEIGHT)

    _cap = cv2.VideoCapture(Config.CAMERA_INDEX)
    _cap.set(cv2.CAP_PROP_FRAME_WIDTH,  Config.FRAME_WIDTH)
    _cap.set(cv2.CAP_PROP_FRAME_HEIGHT, Config.FRAME_HEIGHT)
    _cap.set(cv2.CAP_PROP_FPS,          Config.TARGET_FPS)
    logger.info("Camera and pipeline initialised.")


# ── MJPEG frame generator ─────────────────────────────────────────────────────

def stream_frames():
    """
    Generator that yields MJPEG frames.

    Each iteration:
    1. Read frame from webcam
    2. Run hand detection
    3. Recognise gesture
    4. Update canvas
    5. Composite canvas onto frame
    6. Draw HUD overlay (gesture label, FPS, cursor)
    7. Encode to JPEG
    8. Yield as multipart chunk
    """
    global _tracker, _recognizer, _canvas, _cap

    if _tracker is None:
        _init_globals()

    t_prev = time.time()

    while True:
        ok, frame = _cap.read()
        if not ok:
            logger.warning("Frame read failed — retrying.")
            time.sleep(0.05)
            continue

        # ── Resize to configured resolution ───────────────────────────────────
        frame = cv2.resize(frame, (Config.FRAME_WIDTH, Config.FRAME_HEIGHT))
        frame = cv2.flip(frame, 1)

        # ── Hand detection ────────────────────────────────────────────────────
        ts_ms     = int(time.time() * 1000)
        results   = _tracker.detect(frame, ts_ms)
        landmarks = _tracker.get_landmarks(results, Config.FRAME_WIDTH, Config.FRAME_HEIGHT)

        # ── Gesture + drawing ─────────────────────────────────────────────────
        gesture  = _recognizer.update(landmarks)
        fingertip = landmarks[8] if landmarks else None   # index tip

        # Handle "save" gesture without calling canvas.update_from_gesture
        if gesture == "save":
            _canvas.save()
            gesture = None   # don't treat as draw

        _canvas.update_from_gesture(gesture, fingertip)

        # ── Composite canvas onto video ───────────────────────────────────────
        output = _canvas.composite(frame)

        # ── HUD overlay ───────────────────────────────────────────────────────
        _draw_hud(output, gesture, fingertip, landmarks)

        # ── FPS calculation ────────────────────────────────────────────────────
        t_now = time.time()
        fps   = 1.0 / max(t_now - t_prev, 1e-6)
        t_prev = t_now

        # ── Update shared state ────────────────────────────────────────────────
        with state_lock:
            _state["gesture"]      = gesture
            _state["fingertip"]    = fingertip
            _state["fps"]          = round(fps, 1)
            _state["hand_visible"] = landmarks is not None
            _state["tool"]         = _canvas.mode

        # ── JPEG encode ────────────────────────────────────────────────────────
        _, buf = cv2.imencode(
            ".jpg", output,
            [cv2.IMWRITE_JPEG_QUALITY, Config.JPEG_QUALITY]
        )
        frame_bytes = buf.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )


def _draw_hud(frame, gesture, fingertip, landmarks):
    """Draw gesture label, FPS counter, and fingertip cursor onto *frame* in-place."""
    h, w = frame.shape[:2]

    # ── Gesture badge ──────────────────────────────────────────────────────────
    label_map = {
        "draw":  ("DRAW",   (0, 255, 170)),
        "pause": ("PAUSE",  (255, 200, 0)),
        "erase": ("ERASE",  (255, 100, 100)),
        "clear": ("CLEAR",  (255, 50,  50)),
        "save":  ("SAVED!", (100, 255, 100)),
    }
    if gesture in label_map:
        text, color = label_map[gesture]
        cv2.putText(frame, text, (12, 38),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2, cv2.LINE_AA)

    # ── FPS ────────────────────────────────────────────────────────────────────
    with state_lock:
        fps_val = _state.get("fps", 0)
    cv2.putText(frame, f"{fps_val:.0f} FPS", (w - 90, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (180, 180, 180), 1, cv2.LINE_AA)

    # ── Fingertip cursor ───────────────────────────────────────────────────────
    if fingertip and gesture == "draw":
        cv2.circle(frame, fingertip, 10, (0, 255, 170), 2, cv2.LINE_AA)
        cv2.circle(frame, fingertip,  3, (0, 255, 170), -1)

    if fingertip and gesture == "erase":
        cv2.circle(frame, fingertip, 30, (200, 100, 100), 2, cv2.LINE_AA)

    # ── Hand skeleton ──────────────────────────────────────────────────────────
    if landmarks:
        connections = [
            (0,1),(1,2),(2,3),(3,4),
            (0,5),(5,6),(6,7),(7,8),
            (5,9),(9,10),(10,11),(11,12),
            (9,13),(13,14),(14,15),(15,16),
            (13,17),(17,18),(18,19),(19,20),(0,17),
        ]
        for a, b in connections:
            cv2.line(frame, landmarks[a], landmarks[b], (60, 60, 80), 1, cv2.LINE_AA)
        for pt in landmarks:
            cv2.circle(frame, pt, 3, (100, 100, 130), -1)

    # ── Gesture badge ──────────────────────────────────────────────────────────
    label_map = {
        "draw":  ("DRAW",  (0, 255, 170)),
        "pause": ("PAUSE", (255, 200, 0)),
        "erase": ("ERASE", (255, 100, 100)),
        "clear": ("CLEAR", (255, 50,  50)),
        "save":  ("SAVE",  (100, 255, 100)),
    }
    if gesture in label_map:
        text, color = label_map[gesture]
        cv2.putText(frame, text, (12, 38),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2, cv2.LINE_AA)

    # ── FPS ────────────────────────────────────────────────────────────────────
    with state_lock:
        fps_val = _state.get("fps", 0)
    cv2.putText(frame, f"{fps_val:.0f} FPS", (w - 90, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (180, 180, 180), 1, cv2.LINE_AA)

    # ── Fingertip cursor ───────────────────────────────────────────────────────
    if fingertip and gesture == "draw":
        cv2.circle(frame, fingertip, 10, (0, 255, 170), 2, cv2.LINE_AA)
        cv2.circle(frame, fingertip,  3, (0, 255, 170), -1)

    if fingertip and gesture == "erase":
        with state_lock:
            esz = Config.DEFAULT_ERASER  # simplification; real value from canvas
        cv2.circle(frame, fingertip, esz // 2, (200, 100, 100), 2, cv2.LINE_AA)

    # ── Hand skeleton (subtle) ─────────────────────────────────────────────────
    if landmarks:
        connections = [
            (0,1),(1,2),(2,3),(3,4),
            (0,5),(5,6),(6,7),(7,8),
            (5,9),(9,10),(10,11),(11,12),
            (9,13),(13,14),(14,15),(15,16),
            (13,17),(17,18),(18,19),(19,20),(0,17),
        ]
        for a, b in connections:
            cv2.line(frame, landmarks[a], landmarks[b], (60, 60, 80), 1, cv2.LINE_AA)
        for pt in landmarks:
            cv2.circle(frame, pt, 3, (100, 100, 130), -1)


# ── Flask routes ──────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", palette=Config.PALETTE)


@app.route("/video_feed")
def video_feed():
    return Response(
        stream_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/api/color", methods=["POST"])
def api_color():
    data  = request.get_json(force=True)
    color = data.get("color", Config.DEFAULT_COLOR)
    if _canvas:
        _canvas.color = color
    return jsonify(ok=True, color=color)


@app.route("/api/brush", methods=["POST"])
def api_brush():
    data = request.get_json(force=True)
    size = int(data.get("size", Config.DEFAULT_BRUSH))
    if _canvas:
        _canvas.brush_size = size
    return jsonify(ok=True, size=size)


@app.route("/api/eraser", methods=["POST"])
def api_eraser():
    data = request.get_json(force=True)
    size = int(data.get("size", Config.DEFAULT_ERASER))
    if _canvas:
        _canvas.eraser_size = size
    return jsonify(ok=True, size=size)


@app.route("/api/undo", methods=["POST"])
def api_undo():
    if _canvas:
        _canvas.undo()
    return jsonify(ok=True)


@app.route("/api/redo", methods=["POST"])
def api_redo():
    if _canvas:
        _canvas.redo()
    return jsonify(ok=True)


@app.route("/api/clear", methods=["POST"])
def api_clear():
    if _canvas:
        _canvas.clear()
    return jsonify(ok=True)


@app.route("/api/save", methods=["POST"])
def api_save():
    if _canvas:
        path = _canvas.save()
        filename = os.path.basename(path)
        return jsonify(ok=True, path=path, filename=filename)
    return jsonify(ok=False, error="Canvas not initialised"), 500

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """Send the most recent saved drawing to Gemini for AI analysis."""
    if not _analyzer:
        return jsonify(ok=False, error="Gemini API key not configured."), 500

    data     = request.get_json(force=True)
    filename = data.get("filename")
    if not filename:
        return jsonify(ok=False, error="No filename provided."), 400

    path   = os.path.join(Config.SAVE_DIR, filename)
    result = _analyzer.analyze(path)
    return jsonify(**result)


@app.route("/api/status")
def api_status():
    with state_lock:
        return jsonify(**_state)


@app.route("/saved/<filename>")
def serve_saved(filename):
    """Serve a saved PNG for download."""
    return send_from_directory(Config.SAVE_DIR, filename)


# ── Entry point ───────────────────────────────────────────────────────────────

import os  # already imported above but explicit for clarity

if __name__ == "__main__":
    logger.info(f"Starting VisionWrite AI on http://{Config.HOST}:{Config.PORT}")
    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
        threaded=True,
    )
