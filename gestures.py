# =============================================================================
# gestures.py — Finger counting + gesture recognition
# =============================================================================
# To add a new gesture:
#   1. Write a new method _detect_<name>(self, lms) -> bool
#   2. Add it to the _GESTURE_CHECKS list in __init__
#   3. Handle the returned gesture string in drawing.py

import logging
from config import Config
from hand_tracker import HandTracker

logger = logging.getLogger(__name__)


class GestureRecognizer:
    """
    Converts raw landmark positions into named gesture strings.

    Gesture contract (what each gesture triggers):
        "draw"    – 1 finger up  → draw with index fingertip
        "pause"   – 2 fingers up → lift pen (stop drawing)
        "erase"   – 3 fingers up → switch to eraser
        "clear"   – 4 fingers up → clear the entire canvas
        "save"    – thumb up only → save current drawing as PNG
        None      – fist / unrecognised pose → do nothing
    """

    # Maps gesture name → required debounce frames before triggering.
    # "clear" and "save" need a longer hold to prevent accidents.
    _DEBOUNCE = {
        "draw":  2,
        "pause": 2,
        "erase": 4,
        "clear": Config.GESTURE_DEBOUNCE_FRAMES,
        "save":  Config.GESTURE_DEBOUNCE_FRAMES,
    }

    def __init__(self, tracker: HandTracker):
        self._tracker  = tracker
        self._counter: dict[str, int] = {}   # pending frames per gesture
        self._current: str | None = None     # last confirmed gesture

    # ── Public API ────────────────────────────────────────────────────────────

    def update(self, landmarks) -> str | None:
        """
        Feed in the latest landmarks and get back the confirmed gesture (or
        None if nothing is recognised / debounce not yet met).

        Call once per frame.
        """
        raw = self._raw_gesture(landmarks)

        if raw is None:
            self._counter.clear()
            self._current = None
            return None

        # Increment the counter for this gesture; reset all others
        for g in list(self._counter.keys()):
            if g != raw:
                self._counter[g] = 0
        self._counter[raw] = self._counter.get(raw, 0) + 1

        needed = self._DEBOUNCE.get(raw, Config.GESTURE_DEBOUNCE_FRAMES)
        if self._counter[raw] >= needed:
            self._current = raw
            return raw

        return None   # still counting frames

    @property
    def current(self) -> str | None:
        """Last confirmed gesture (useful for UI overlays)."""
        return self._current

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _raw_gesture(self, landmarks) -> str | None:
        """Return an unconfirmed gesture name from current landmarks."""
        if landmarks is None:
            return None

        t = self._tracker   # shorthand

        # Thumb: extended when tip is to the left of the IP joint (mirrored frame)
        thumb_up = landmarks[HandTracker.THUMB_TIP][0] < landmarks[3][0]

        index_up  = t.is_finger_extended(landmarks, HandTracker.INDEX_TIP,  HandTracker.INDEX_PIP)
        middle_up = t.is_finger_extended(landmarks, HandTracker.MIDDLE_TIP, HandTracker.MIDDLE_PIP)
        ring_up   = t.is_finger_extended(landmarks, HandTracker.RING_TIP,   HandTracker.RING_PIP)
        pinky_up  = t.is_finger_extended(landmarks, HandTracker.PINKY_TIP,  HandTracker.PINKY_PIP)

        fingers = [index_up, middle_up, ring_up, pinky_up]
        count = sum(fingers)

        # ── Gesture rules (order matters — most specific first) ────────────────
        if thumb_up and count == 0:
            return "save"

        if count == 1 and index_up:
            return "draw"

        if count == 2 and index_up and middle_up:
            return "pause"

        if count == 3 and index_up and middle_up and ring_up:
            return "erase"

        if count == 4:
            return "clear"

        return None   # fist or mixed pose
