"""Central reusable AI service with configurable OpenAI client, caching, usage limits, and graceful fallback."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import date
from typing import Any

from app_core.config import get_config

logger = logging.getLogger("apex_ai_service")


class AIService:
    """Reusable central AI service shared across all 10 workspaces and 3 intelligence layers."""

    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._daily_date: date = date.today()
        self._daily_calls: int = 0

    def _reset_daily_counter_if_needed(self) -> None:
        today = date.today()
        if today != self._daily_date:
            self._daily_date = today
            self._daily_calls = 0

    def is_available(self) -> bool:
        """Return True if an OpenAI API key is configured."""
        return get_config().ai_enabled

    def usage_status(self) -> dict[str, Any]:
        """Return current AI availability, model, and daily call budget metrics."""
        cfg = get_config()
        self._reset_daily_counter_if_needed()
        return {
            "ai_enabled": cfg.ai_enabled,
            "model": cfg.openai_model,
            "calls_today": self._daily_calls,
            "daily_limit": cfg.ai_daily_call_limit,
            "cached_entries": len(self._cache),
        }

    def _make_cache_key(self, kind: str, domain: str, context_json: str, user_prompt: str) -> str:
        raw = f"{kind}::{domain}::{context_json}::{user_prompt}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def invoke_json(
        self,
        domain: str,
        system_prompt: str,
        user_prompt: str,
        context_payload: dict[str, Any],
        kind: str = "insight",
    ) -> dict[str, Any]:
        """Call OpenAI chat completions returning parsed JSON, or structured status if unavailable."""
        cfg = get_config()
        context_json = json.dumps(context_payload, sort_keys=True, default=str)
        cache_key = self._make_cache_key(kind, domain, context_json, user_prompt)

        now = time.time()
        if cache_key in self._cache:
            ts, cached_val = self._cache[cache_key]
            if now - ts <= cfg.ai_cache_ttl_seconds:
                return {**cached_val, "_cached": True}

        if not cfg.ai_enabled:
            return {"_status": "fallback_no_api_key", "_error": None, "data": None}

        self._reset_daily_counter_if_needed()
        if self._daily_calls >= cfg.ai_daily_call_limit:
            return {"_status": "fallback_rate_limit", "_error": "Daily AI call limit reached.", "data": None}

        try:
            from openai import OpenAI

            client = OpenAI(api_key=cfg.openai_api_key)
            resp = client.chat.completions.create(
                model=cfg.openai_model,
                temperature=cfg.openai_temperature,
                max_tokens=cfg.openai_max_tokens,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": f"{user_prompt}\n\nVALIDATED STAGE-A ANALYTICAL EVIDENCE (JSON):\n{context_json}",
                    },
                ],
            )
            self._daily_calls += 1
            content = resp.choices[0].message.content or "{}"
            parsed = json.loads(content)
            out = {
                "_status": "llm_ok",
                "_model": cfg.openai_model,
                "_cached": False,
                "data": parsed,
            }
            self._cache[cache_key] = (now, out)
            return out
        except Exception as exc:
            logger.warning("OpenAI invocation failed for %s: %s", domain, exc)
            return {"_status": "fallback_error", "_error": str(exc), "data": None}

    def invoke_text(
        self,
        domain: str,
        system_prompt: str,
        question: str,
        context_payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Call OpenAI for natural-language domain assistant responses."""
        cfg = get_config()
        context_json = json.dumps(context_payload, sort_keys=True, default=str)
        cache_key = self._make_cache_key("chat", domain, context_json, question)

        now = time.time()
        if cache_key in self._cache:
            ts, cached_val = self._cache[cache_key]
            if now - ts <= cfg.ai_cache_ttl_seconds:
                return {**cached_val, "_cached": True}

        if not cfg.ai_enabled:
            return {"_status": "fallback_no_api_key", "_error": None, "answer": None}

        self._reset_daily_counter_if_needed()
        if self._daily_calls >= cfg.ai_daily_call_limit:
            return {"_status": "fallback_rate_limit", "_error": "Daily AI call limit reached.", "answer": None}

        try:
            from openai import OpenAI

            client = OpenAI(api_key=cfg.openai_api_key)
            resp = client.chat.completions.create(
                model=cfg.openai_model,
                temperature=cfg.openai_temperature,
                max_tokens=900,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": (
                            f"QUESTION: {question}\n\n"
                            f"VALIDATED STAGE-A EVIDENCE (JSON):\n{context_json}"
                        ),
                    },
                ],
            )
            self._daily_calls += 1
            answer = (resp.choices[0].message.content or "").strip()
            out = {"_status": "llm_ok", "_model": cfg.openai_model, "_cached": False, "answer": answer}
            self._cache[cache_key] = (now, out)
            return out
        except Exception as exc:
            logger.warning("OpenAI chat failed for %s: %s", domain, exc)
            return {"_status": "fallback_error", "_error": str(exc), "answer": None}


_SERVICE = AIService()


def get_ai_service() -> AIService:
    """Return singleton central AI service instance."""
    return _SERVICE
