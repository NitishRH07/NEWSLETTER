"""Gemini API client wrapper with multi-model cascade & live OpenRouter/Groq fallback."""

import asyncio
import logging
import httpx
import google.generativeai as genai
from backend.config.settings import settings

logger = logging.getLogger(__name__)

# Active verified Gemini models in priority order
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

# Active verified Groq text models (December 2026)
GROQ_MODELS_TO_TRY = [
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
]


class GeminiClient:
    """Thin async wrapper around Gemini SDK with fast geo-block detection & Groq/OpenRouter fallback."""

    def __init__(self):
        self.model = None
        self._current_model_name = None
        self._gemini_geo_blocked = False

    def _ensure_configured(self):
        if not settings.gemini_api_key or settings.gemini_api_key.startswith("your_"):
            raise ValueError(
                "Gemini API key is not configured. "
                "Please enter a valid GEMINI_API_KEY in config/.env or server environment."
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

    async def _try_openai_compatible_fallback(self, prompt: str) -> str | None:
        """Fallback to Groq or OpenRouter if Gemini fails or is geo-blocked."""
        providers: list[tuple[str, str, str, str]] = []

        if settings.groq_api_key and not settings.groq_api_key.startswith("your_"):
            for groq_model in GROQ_MODELS_TO_TRY:
                providers.append((
                    "Groq",
                    "https://api.groq.com/openai/v1/chat/completions",
                    settings.groq_api_key,
                    groq_model,
                ))

        if settings.openrouter_api_key and not settings.openrouter_api_key.startswith("your_"):
            providers.append((
                "OpenRouter",
                "https://openrouter.ai/api/v1/chat/completions",
                settings.openrouter_api_key,
                "deepseek/deepseek-chat-v3-0324:free",
            ))

        for label, url, api_key, model_id in providers:
            try:
                logger.info("Trying %s fallback model %s...", label, model_id)
                body = {
                    "model": model_id,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.35,
                    "max_tokens": 6000,
                }
                if "json" in prompt.lower():
                    body["response_format"] = {"type": "json_object"}
                async with httpx.AsyncClient(timeout=45.0) as client:
                    resp = await client.post(
                        url,
                        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                        json=body,
                    )
                    if resp.status_code == 400 and "response_format" in body:
                        body.pop("response_format", None)
                        resp = await client.post(
                            url,
                            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                            json=body,
                        )
                    if resp.status_code == 200:
                        text = resp.json()["choices"][0]["message"]["content"]
                        if text:
                            logger.info("Successfully generated content with %s (%s)", label, model_id)
                            return text
                    else:
                        logger.warning("%s model %s returned HTTP %d: %s", label, model_id, resp.status_code, resp.text[:200])
            except Exception as exc:
                logger.warning("%s fallback (%s) failed: %s", label, model_id, exc)
        return None

    async def generate(self, prompt: str) -> str:
        """
        Generate text from `prompt` using Gemini, breaking early on geo-blocks
        and falling back to Groq/OpenRouter if configured.
        """
        last_error = None

        if not self._gemini_geo_blocked and settings.gemini_api_key and not settings.gemini_api_key.startswith("your_"):
            self._ensure_configured()
            loop = asyncio.get_event_loop()

            candidates = []
            if self._current_model_name:
                candidates.append(self._current_model_name)
            for m in MODELS_TO_TRY:
                if m not in candidates:
                    candidates.append(m)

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
                    msg = str(exc)
                    last_error = exc
                    if "location is not supported" in msg.lower():
                        logger.warning("Gemini API blocked in server region (%s) — skipping remaining Gemini models.", msg)
                        self._gemini_geo_blocked = True
                        break
                    logger.warning("Gemini model %s encountered error: %s — cascading to next model", m_name, exc)
                    continue

            if not self._gemini_geo_blocked:
                for m_name in self._discover_fallback_models(tried):
                    try:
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

        alt_text = await self._try_openai_compatible_fallback(prompt)
        if alt_text:
            return alt_text

        raise RuntimeError(f"All AI models failed to generate content. Last error: {last_error}")
