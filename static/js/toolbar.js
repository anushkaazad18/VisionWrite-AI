// toolbar.js — Colour palette, brush/eraser sliders, wired to Flask API
// ============================================================================

(function () {
  "use strict";

  // ── API helpers ─────────────────────────────────────────────────────────────
  async function post(endpoint, body) {
    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      return res.json();
    } catch (err) {
      console.warn(`POST ${endpoint} failed:`, err);
    }
  }

  // ── Colour palette ──────────────────────────────────────────────────────────
  const swatches = document.querySelectorAll(".swatch");
  const customPicker = document.getElementById("customColor");

  function setColor(hex) {
    post("/api/color", { color: hex });
  }

  swatches.forEach((swatch) => {
    swatch.addEventListener("click", () => {
      swatches.forEach((s) => s.classList.remove("swatch--active"));
      swatch.classList.add("swatch--active");
      setColor(swatch.dataset.color);
      customPicker.value = swatch.dataset.color;
    });
  });

  customPicker.addEventListener("input", () => {
    swatches.forEach((s) => s.classList.remove("swatch--active"));
    setColor(customPicker.value);
  });

  // ── Brush slider ─────────────────────────────────────────────────────────────
  const brushSlider = document.getElementById("brushSlider");
  const brushVal = document.getElementById("brushVal");

  brushSlider.addEventListener("input", () => {
    const v = brushSlider.value;
    brushVal.textContent = v;
    post("/api/brush", { size: parseInt(v, 10) });
  });

  // ── Eraser slider ─────────────────────────────────────────────────────────────
  const eraserSlider = document.getElementById("eraserSlider");
  const eraserVal = document.getElementById("eraserVal");

  eraserSlider.addEventListener("input", () => {
    const v = eraserSlider.value;
    eraserVal.textContent = v;
    post("/api/eraser", { size: parseInt(v, 10) });
  });

  // ── Toolbar buttons ───────────────────────────────────────────────────────────
  document.getElementById("btnUndo").addEventListener("click", () => post("/api/undo", {}));
  document.getElementById("btnRedo").addEventListener("click", () => post("/api/redo", {}));
  document.getElementById("btnClear").addEventListener("click", () => post("/api/clear", {}));

  // ── Keyboard shortcuts ────────────────────────────────────────────────────────
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "z") {
      e.preventDefault();
      post("/api/undo", {});
    }
    if ((e.ctrlKey || e.metaKey) && (e.key === "y" || (e.shiftKey && e.key === "z"))) {
      e.preventDefault();
      post("/api/redo", {});
    }
  });

  // Export setColor so main.js can call it when a gesture changes colour (future)
  window.VW = window.VW || {};
  window.VW.post = post;
})();
