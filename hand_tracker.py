# =============================================================================
# hand_tracker.py — MediaPipe HandLandmarker wrapper
# =============================================================================
# Uses the NEW mediapipe.tasks API (mediapipe >= 0.10) which is compatible
# with Python 3.11–3.13.  The older `mp.solutions.hands` API is NOT used
# because it relies on TensorFlow Lite internals that break on Python 3.13.
#
# Landmark index reference (21 points per hand):
#   0  WRIST
#   4  THUMB_TIP
#   8  INDEX_FINGER_TIP
#   12 MIDDLE_FINGER_TIP
#   16 RING_FINGER_TIP
#   20 PINKY_TIP
#   (Full list: https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)

import logging
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

from config import Config
from utils import ensure_model, landmark_to_pixel

logger = logging.getLogger(__name__)


class HandTracker:
    """
    Wraps MediaPipe HandLandmarker in VIDEO mode.

    Typical usage:
        tracker = HandTracker()
        results = tracker.detect(bgr_frame, timestamp_ms)
        landmarks = tracker.get_landmarks(results, frame_w, frame_h)
    """

    # Landmark indices we care about
    WRIST       = 0
    THUMB_TIP   = 4
    INDEX_TIP   = 8
    INDEX_PIP   = 6   # second knuckle of index finger (used for bend detection)
    MIDDLE_TIP  = 12
    MIDDLE_PIP  = 10
    RING_TIP    = 16
    RING_PIP    = 14
    PINKY_TIP   = 20
    PINKY_PIP   = 18

    def __init__(self):
        # Download the .task model file if missing
        if not ensure_model(Config.MODEL_ASSET_PATH):
            raise RuntimeError(
                "HandLandmarker model could not be downloaded. "
                "Check your internet connection or place the model manually at "
                f"{Config.MODEL_ASSET_PATH}"
            )

        # Build the landmarker options
        base_options = mp_python.BaseOptions(
            model_asset_path=Config.MODEL_ASSET_PATH
        )
        options = mp_vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=Config.NUM_HANDS,
            min_hand_detection_confidence=Config.MIN_DETECT_CONF,
            min_hand_presence_confidence=Config.MIN_PRESENCE_CONF,
            min_tracking_confidence=Config.MIN_TRACK_CONF,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)
        logger.info("HandTracker initialised (VIDEO mode).")

    # ── Public API ────────────────────────────────────────────────────────────

    def detect(self, bgr_frame, timestamp_ms: int):
        """
        Run landmark detection on a single BGR frame.

        Args:
            bgr_frame:    numpy array (H, W, 3) in BGR order (straight from cv2).
            timestamp_ms: monotonically-increasing timestamp in milliseconds.
                          Use int(time.time() * 1000).

        Returns:
            A HandLandmarkerResult object (may contain zero hands).
        """
        import mediapipe as mp
        # Convert BGR → RGB for MediaPipe
        rgb = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=bgr_frame[:, :, ::-1].copy()   # flip colour channels
        )
        return self._landmarker.detect_for_video(rgb, timestamp_ms)

    def get_landmarks(self, results, frame_w: int, frame_h: int):
        """
        Extract pixel-space (x, y) for all 21 landmarks of the first detected
        hand.

        Returns:
            list of (int, int) tuples if a hand is found, else None.
        """
        if not results.hand_landmarks:
            return None
        lms = results.hand_landmarks[0]   # first hand only
        return [landmark_to_pixel(lm, frame_w, frame_h) for lm in lms]

    def is_finger_extended(self, landmarks, tip_idx: int, pip_idx: int) -> bool:
        """
        A finger is considered *extended* when its tip is above (lower y value
        in image coordinates) its PIP joint.

        Works for all four fingers.  Thumb uses a different comparison — see
        gestures.py.
        """
        if landmarks is None:
            return False
        tip_y = landmarks[tip_idx][1]
        pip_y = landmarks[pip_idx][1]
        return tip_y < pip_y   # tip higher on screen → finger up

    def close(self):
        """Release MediaPipe resources."""
        self._landmarker.close()
        logger.info("HandTracker closed.")
