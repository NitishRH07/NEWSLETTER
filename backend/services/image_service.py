"""Optional Gemini image generator for tool illustrations (auto-embeds if quota allows)."""

import logging
import httpx
from backend.config.settings import settings

logger = logging.getLogger(__name__)

IMAGE_MODELS = [
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-image",
]


class ToolImageService:
    """Attempts to generate workplace illustrations via Gemini Image API; gracefully skips on free-tier 429."""

    def __init__(self):
        self._quota_exhausted = False

    async def generate_image_b64(self, prompt: str) -> str | None:
        """Return a data:image/png;base64,... URI if Gemini Image API succeeds, else None."""
        if self._quota_exhausted or not prompt:
            return None
        if not settings.gemini_api_key or settings.gemini_api_key.startswith("your_"):
            return None

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"]},
        }

        async with httpx.AsyncClient(timeout=12.0) as client:
            for model_name in IMAGE_MODELS:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model_name}:generateContent?key={settings.gemini_api_key}"
                )
                try:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        parts = (
                            resp.json()
                            .get("candidates", [{}])[0]
                            .get("content", {})
                            .get("parts", [])
                        )
                        for part in parts:
                            inline = part.get("inlineData")
                            if inline and inline.get("data"):
                                mime = inline.get("mimeType", "image/png")
                                return f"data:{mime};base64,{inline['data']}"
                    elif resp.status_code in (429, 403):
                        logger.info("Gemini image generation skipped (quota/tier %d on %s)", resp.status_code, model_name)
                        self._quota_exhausted = True
                        return None
                except Exception as exc:
                    logger.debug("Gemini image generation attempt failed (%s): %s", model_name, exc)
                    continue
        return None
