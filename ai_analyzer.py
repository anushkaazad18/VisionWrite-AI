# =============================================================================
# ai_analyzer.py — Gemini Vision integration for VisionWrite AI
# =============================================================================

import os
import logging
import google.generativeai as genai
from PIL import Image

logger = logging.getLogger(__name__)


class AIAnalyzer:

    PROMPT = """You are a creative AI assistant analyzing a hand-drawn sketch.

Look at this drawing and provide:

1. **What I see**: Describe what the drawing looks like in 1-2 sentences.
2. **It could be**: List 3 creative possibilities of what this drawing might represent.
3. **Creative title**: Give this artwork a fun, imaginative title.
4. **Poem**: Write a tiny 2-line poem inspired by the drawing.

Keep the total response under 150 words. Be enthusiastic and encouraging!"""

    def __init__(self):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env file.")
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel("gemini-1.5-flash")
        logger.info("AIAnalyzer initialised with Gemini 1.5 Flash.")

    def analyze(self, image_path: str) -> dict:
        try:
            img = Image.open(image_path).convert("RGB")
            response = self._model.generate_content([self.PROMPT, img])
            text = response.text.strip()
            logger.info(f"Gemini analysis complete for {image_path}")
            return {"success": True, "description": text}
        except Exception as exc:
            logger.error(f"Gemini analysis failed: {exc}")
            return {"success": False, "error": str(exc)}