// canvas.js — Save overlay and download logic
// ============================================================================

(function () {
  "use strict";

  const btnSave    = document.getElementById("btnSave");
  const saveOverlay = document.getElementById("saveOverlay");
  const saveLink   = document.getElementById("saveLink");

  async function doSave() {
    const res  = await window.VW.post("/api/save", {});
    if (!res || !res.ok) return;

    // Show overlay
    saveLink.href     = `/saved/${res.filename}`;
    saveLink.download = res.filename;
    saveOverlay.classList.add("show");

    // Auto-dismiss after 3 s
    setTimeout(() => saveOverlay.classList.remove("show"), 3000);
  }

  btnSave.addEventListener("click", doSave);

  // Click outside to dismiss early
  saveOverlay.addEventListener("click", (e) => {
    if (e.target === saveOverlay) saveOverlay.classList.remove("show");
  });
})();
