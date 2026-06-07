"""
LLM Client - OpenRouter primary with Ollama fallback
"""
import logging
import json
from typing import Optional, Dict, Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Unified LLM client with OpenRouter primary and Ollama fallback."""

    def __init__(self):
        self.openrouter_key = settings.OPENROUTER_API_KEY
        self.primary_model = settings.PRIMARY_MODEL
        self.fallback_model = settings.FALLBACK_MODEL

    async def _call_openrouter(
        self,
        messages: list,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 4000,
        system: Optional[str] = None,
    ) -> str:
        payload_messages = []
        if system:
            payload_messages.append({"role": "system", "content": system})
        payload_messages.extend(messages)

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{settings.OPENROUTER_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.openrouter_key}",
                    "HTTP-Referer": "https://research-system.local",
                    "X-Title": "Multi-Agent Research System",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": payload_messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _call_ollama(
        self,
        messages: list,
        model: str = None,
        temperature: float = 0.3,
        system: Optional[str] = None,
    ) -> str:
        model = model or settings.OLLAMA_MODEL
        payload_messages = []
        if system:
            payload_messages.append({"role": "system", "content": system})
        payload_messages.extend(messages)

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": model,
                    "messages": payload_messages,
                    "options": {"temperature": temperature},
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["message"]["content"]

    async def chat(
        self,
        messages: list,
        system: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4000,
        use_fallback: bool = True,
    ) -> str:
        """Chat with primary model, fall back to alternatives."""
        # Try OpenRouter if key provided
        if self.openrouter_key:
            for model in [self.primary_model, self.fallback_model]:
                try:
                    return await self._call_openrouter(
                        messages, model, temperature, max_tokens, system
                    )
                except Exception as e:
                    logger.warning(f"OpenRouter model {model} failed: {e}")
                    continue

        # Fallback to Ollama
        if use_fallback:
            try:
                logger.info("Falling back to Ollama")
                return await self._call_ollama(messages, temperature=temperature, system=system)
            except Exception as e:
                logger.error(f"Ollama fallback failed: {e}")

        raise RuntimeError("All LLM providers failed")

    async def chat_json(
        self,
        messages: list,
        system: Optional[str] = None,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        """Chat expecting JSON response."""
        json_system = (system or "") + "\n\nIMPORTANT: Respond ONLY with valid JSON. No markdown, no explanation."
        response = await self.chat(messages, system=json_system, temperature=temperature)

        # Clean response - strip markdown code blocks if present
        cleaned = response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1]) if lines[-1] == "```" else "\n".join(lines[1:])

        return json.loads(cleaned)


_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
