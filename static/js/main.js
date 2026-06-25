// main.js — Status polling loop: keeps the UI header in sync with the backend
// ============================================================================
// Polls /api/status every 300 ms and updates:
//   • Hand-detected dot colour
//   • Gesture label in the top bar
//   • FPS badge
//   • Mode label in the canvas footer
//   • Gesture toast notifications

(function () {
  "use strict";

  const dotHand     = document.getElementById("dotHand");
  const gestureLabel= document.getElementById("gestureLabel");
  const fpsBadge    = document.getElementById("fpsBadge");
  const modeLabel   = document.getElementById("modeLabel");
  const toast       = document.getElementById("gestureToast");

  let lastGesture = null;
  let toastTimer  = null;

  const GESTURE_NAMES = {
    draw:  "✏  Drawing",
    pause: "✋  Paused",
    erase: "⬜  Erasing",
    clear: "🗑  Clearing…",
    save:  "💾  Saved!",
  };

  const GESTURE_TOAST_MSGS = {
    draw:  "✏  Draw mode",
    pause: "✋  Pen lifted",
    erase: "⬜  Erase mode",
    clear: "🗑  Canvas cleared",
    save:  "💾  Drawing saved!",
  };

  function showToast(msg) {
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 1800);
  }

  async function pollStatus() {
    try {
      const res  = await fetch("/api/status");
      const data = await res.json();

      // ── Hand dot ──────────────────────────────────────────────────────────
      dotHand.classList.toggle("active", data.hand_visible);

      // ── Gesture label ─────────────────────────────────────────────────────
      if (data.gesture) {
        gestureLabel.textContent = GESTURE_NAMES[data.gesture] || data.gesture;
      } else if (data.hand_visible) {
        gestureLabel.textContent = "Hand detected";
      } else {
        gestureLabel.textContent = "No hand detected";
      }

      // ── Toast on gesture change ───────────────────────────────────────────
      if (data.gesture && data.gesture !== lastGesture) {
        const msg = GESTURE_TOAST_MSGS[data.gesture];
        if (msg) showToast(msg);
      }
      lastGesture = data.gesture;

      // ── FPS ───────────────────────────────────────────────────────────────
      fpsBadge.textContent = `${data.fps} FPS`;

      // ── Mode label ────────────────────────────────────────────────────────
      modeLabel.textContent = `MODE: ${(data.tool || "draw").toUpperCase()}`;
      modeLabel.style.color = data.tool === "erase" ? "var(--accent3)" : "var(--accent)";

    } catch (_) {
      // Silently ignore network blips; stream is still running
    }
  }

  // Poll every 300 ms — light enough not to compete with the video stream
  setInterval(pollStatus, 300);
  pollStatus(); // immediate first call
})();
