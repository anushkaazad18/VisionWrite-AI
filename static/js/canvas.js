// canvas.js — Save overlay and download logic
// ============================================================================

(function () {
  "use strict";

  const btnSave    = document.getElementById("btnSave");
  const saveOverlay = document.getElementById("saveOverlay");
  const saveLink   = document.getElementById("saveLink");

  async function doSave() {
    const res = await window.VW.post("/api/save", {});
    if (!res || !res.ok) return;

    // Show save overlay
    saveLink.href     = `/saved/${res.filename}`;
    saveLink.download = res.filename;
    saveOverlay.classList.add("show");
    setTimeout(() => saveOverlay.classList.remove("show"), 3000);

    // Trigger Gemini analysis
    const aiBody = document.getElementById("aiBody");
    if (aiBody) {
      aiBody.innerHTML = '<p class="ai-loading">✦ Gemini is analyzing your drawing...</p>';
      const analysis = await window.VW.post("/api/analyze", { filename: res.filename });
      if (analysis && analysis.success) {
        aiBody.innerText = analysis.description;
      } else {
        aiBody.innerHTML = '<p class="ai-placeholder">Analysis failed. Check your API key.</p>';
      }
    }
  }

  btnSave.addEventListener("click", doSave);

  // Click outside to dismiss early
  saveOverlay.addEventListener("click", (e) => {
    if (e.target === saveOverlay) saveOverlay.classList.remove("show");
  });
})();
