"""Gemini API client wrapper with multi-model fallback cascade."""

import asyncio
import logging
import google.generativeai as genai
from backend.config.settings import settings

logger = logging.getLogger(__name__)

# Active verified Gemini models in priority order (no retired 1.5/2.0/2.5 entries)
MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
]


class GeminiClient:
    """Thin async wrapper around the google-generativeai SDK with automatic model cascade."""

    def __init__(self):
        self.model = None
        self._current_model_name = None

    def _ensure_configured(self):
        if not settings.gemini_api_key or settings.gemini_api_key.startswith("your_"):
            raise ValueError(
                "Gemini API key is not configured. "
                "Please enter a valid GEMINI_API_KEY in the Settings page or in config/.env."
            )
        genai.configure(api_key=settings.gemini_api_key)

        if self.model is None:
            for m in MODELS_TO_TRY:
                try:
                    self.model = genai.GenerativeModel(m)
                    self._current_model_name = m
                    break
                except Exception:
                    continue
            if self.model is None:
                self.model = genai.GenerativeModel("gemini-3.5-flash-lite")
                self._current_model_name = "gemini-3.5-flash-lite"

    def _discover_fallback_models(self, already_tried: set[str]) -> list[str]:
        """Dynamically list flash generateContent models from API if primary cascade fails."""
        extra = []
        try:
            for m in genai.list_models():
                name = (m.name or "").replace("models/", "")
                if (
                    "generateContent" in (m.supported_generation_methods or [])
                    and "flash" in name.lower()
                    and "tts" not in name.lower()
                    and "image" not in name.lower()
                    and name not in already_tried
                ):
                    extra.append(name)
        except Exception as exc:
            logger.debug("Dynamic model discovery skipped: %s", exc)
        return extra[:5]

    async def generate(self, prompt: str) -> str:
        """
        Generate text from `prompt` using Gemini with automatic multi-model failover.
        Cycles through MODELS_TO_TRY (and dynamic API discovery if needed) on errors.
        """
        self._ensure_configured()
        loop = asyncio.get_event_loop()

        candidates = []
        if self._current_model_name:
            candidates.append(self._current_model_name)
        for m in MODELS_TO_TRY:
            if m not in candidates:
                candidates.append(m)

        last_error = None
        tried: set[str] = set()
        for m_name in candidates:
            tried.add(m_name)
            try:
                logger.info("Attempting content generation with Gemini model: %s", m_name)
                model = genai.GenerativeModel(m_name)
                response = await loop.run_in_executor(
                    None,
                    lambda mdl=model: mdl.generate_content(prompt, request_options={"timeout": 40})
                )
                if response and response.text:
                    self.model = model
                    self._current_model_name = m_name
                    logger.info("Successfully generated content with Gemini model: %s", m_name)
                    return response.text
            except Exception as exc:
                logger.warning("Gemini model %s encountered error: %s — cascading to next model", m_name, exc)
                last_error = exc
                continue

        # Secondary pass via dynamic list_models() in case model names rotated
        for m_name in self._discover_fallback_models(tried):
            try:
                logger.info("Attempting dynamic fallback Gemini model: %s", m_name)
                model = genai.GenerativeModel(m_name)
                response = await loop.run_in_executor(
                    None,
                    lambda mdl=model: mdl.generate_content(prompt, request_options={"timeout": 40})
                )
                if response and response.text:
                    self.model = model
                    self._current_model_name = m_name
                    return response.text
            except Exception as exc:
                last_error = exc
                continue

        raise RuntimeError(f"All Gemini models in fallback cascade failed. Last error: {last_error}")
