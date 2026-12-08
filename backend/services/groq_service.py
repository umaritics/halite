import json
import logging
import os
import threading
import time

import httpx

logger = logging.getLogger(__name__)

_TRANSIENT_HTTP_STATUS = {429, 500, 502, 503, 504}
_GEMINI_FAILOVER_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
)

_GEMINI_PREFERRED_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3-flash",
    "gemini-3.0-flash",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-001",
    "gemini-flash-latest",
)
_GEMINI_EXCLUDED_SUBSTRINGS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "audio",
    "aqa",
    "lyria",
    "robotics",
    "computer-use",
    "deep-research",
    "learnlm",
    "gemma",
    "image",
    "transcribe",
    "live",
    "moderation",
)


def select_best_gemini_model(raw_ids: list[str], current_model: str = "") -> str | None:
    """Choose the best active Gemini chat model from a /models response."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in raw_ids:
        mid = str(raw or "").strip()
        if mid.startswith("models/"):
            mid = mid[len("models/"):]
        low = mid.lower()
        if not low.startswith("gemini-") or low in seen:
            continue
        if any(bad in low for bad in _GEMINI_EXCLUDED_SUBSTRINGS):
            continue
        seen.add(low)
        cleaned.append(mid)
    if not cleaned:
        return None
    by_lower = {m.lower(): m for m in cleaned}
    for pref in _GEMINI_PREFERRED_MODELS:
        if pref in by_lower and pref != (current_model or "").strip().lower():
            return by_lower[pref]
    flash_candidates = [
        m for m in cleaned
        if "flash" in m.lower() and m.lower() != (current_model or "").strip().lower()
    ]
    if flash_candidates:
        stable = [m for m in flash_candidates if "exp" not in m.lower() and "preview" not in m.lower()]
        pool = stable or flash_candidates
        return sorted(pool, reverse=True)[0]
    others = [m for m in cleaned if m.lower() != (current_model or "").strip().lower()]
    return sorted(others, reverse=True)[0] if others else cleaned[0]


class GroqService:
    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-oss-20b",
        demo_mode: bool = False,
        *,
        provider: str = "groq",
        openai_compat_base_url: str = "",
        request_timeout_s: float = 120.0,
        is_rich_chat: bool = False,
    ):
        self.api_key = api_key
        self.model = model
        self.provider = (provider or "groq").strip().lower()
        self.openai_compat_base_url = (openai_compat_base_url or "").rstrip("/")
        self.request_timeout_s = float(request_timeout_s)
        self.is_rich_chat = bool(is_rich_chat)
        self.demo_mode = demo_mode
        self.client = None
        self._http_lock = threading.Lock()
        self._http_client = None
        self._http_client_cls = None
        self.fallback_invocations: int = 0  # §7: incremented every time _demo_response is used
        if self.demo_mode:
            return
        if self.provider == "openai_compatible":
            if not self.openai_compat_base_url or not self.api_key:
                logger.error("OpenAI-compatible LLM missing base URL or API key")
                self.demo_mode = True
            return
        try:
            from groq import Groq

            self.client = Groq(api_key=api_key)
        except Exception as exc:
            logger.error("Failed to init Groq client: %s", exc)
            self.demo_mode = True

    @property
    def is_live(self) -> bool:
        """True when a real provider is configured and not in demo mode."""
        if self.demo_mode:
            return False
        if self.provider == "openai_compatible":
            return bool(self.openai_compat_base_url and self.api_key)
        return self.client is not None

    def chat(
        self, messages: list, system_prompt: str | None = None, max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> str:
        return self.chat_with_usage(messages, system_prompt, max_tokens, json_mode=json_mode)["content"]

    def _get_http_client(self):
        """Reuse one pooled httpx.Client when Client factory is unchanged."""
        client_cls = httpx.Client
        with self._http_lock:
            if self._http_client is None or self._http_client_cls is not client_cls:
                if self._http_client is not None:
                    try:
                        self._http_client.close()
                    except Exception:
                        pass
                self._http_client = client_cls(timeout=self.request_timeout_s)
                self._http_client_cls = client_cls
            return self._http_client

    def close(self) -> None:
        with self._http_lock:
            if self._http_client is not None:
                try:
                    self._http_client.close()
                except Exception:
                    pass
                self._http_client = None
                self._http_client_cls = None

    def _discover_gemini_model(self, client, headers: dict) -> str | None:
        """Query Gemini /models to auto-select a live Flash model when a configured model returns 404."""
        endpoints = [
            (f"{self.openai_compat_base_url}/models", headers),
            (
                "https://generativelanguage.googleapis.com/v1beta/models",
                {"x-goog-api-key": self.api_key},
            ),
        ]
        for models_url, req_headers in endpoints:
            try:
                resp = client.get(models_url, headers=req_headers)
                if getattr(resp, "status_code", 0) != 200:
                    continue
                data = resp.json()
                raw_ids: list[str] = []
                for item in data.get("data") or []:
                    if isinstance(item, dict) and item.get("id"):
                        raw_ids.append(str(item["id"]))
                for item in data.get("models") or []:
                    if isinstance(item, dict) and item.get("name"):
                        methods = item.get("supportedGenerationMethods") or []
                        if not methods or "generateContent" in methods:
                            raw_ids.append(str(item["name"]))
                chosen = select_best_gemini_model(raw_ids, current_model=self.model)
                if chosen:
                    return chosen
            except Exception as exc:
                logger.warning("Gemini model discovery via %s failed: %s", models_url, exc)
        return None

    def _chat_openai_compatible(
        self, messages: list, system_prompt: str | None = None, max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> dict:
        full_messages: list[dict] = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)
        url = f"{self.openai_compat_base_url}/chat/completions"
        is_gemini = "googleapis.com" in self.openai_compat_base_url.lower()
        payload = {
            "model": self.model,
            "messages": full_messages,
            "max_tokens": max_tokens,
            "temperature": 0.3,
            "stream": False,
        }
        # Ollama OpenAI-compat uses "none" to disable thinking; Google Gemini 3.x rejects
        # "none" and uses "low" for bounded fast reasoning. Skip response_format=json_object
        # on Gemini because strict JSON schema mode causes 30-80s latency stalls on Flash 3.x;
        # prompt-instructed JSON parses cleanly via _parse_json_object().
        if is_gemini:
            payload["reasoning_effort"] = "low"
        else:
            payload["reasoning_effort"] = "none"
        if json_mode and not is_gemini:
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        client = self._get_http_client()
        max_attempts = 3 if is_gemini else 1
        in_test = "PYTEST_CURRENT_TEST" in os.environ
        alternate_models = [m for m in _GEMINI_FAILOVER_MODELS if m != self.model]
        response = None
        last_exc = None

        for attempt in range(max_attempts):
            try:
                response = client.post(url, json=payload, headers=headers)
            except (httpx.TimeoutException, httpx.ConnectError, httpx.RemoteProtocolError) as exc:
                last_exc = exc
                if attempt + 1 >= max_attempts:
                    raise
                logger.warning(
                    "Transient network/timeout error for model=%s (attempt %d/%d): %s",
                    payload["model"],
                    attempt + 1,
                    max_attempts,
                    exc,
                )
                if not in_test:
                    time.sleep(0.8 * (attempt + 1))
                if is_gemini and attempt + 1 == max_attempts - 1 and alternate_models:
                    payload["model"] = alternate_models[0]
                    logger.warning("Failing over Gemini request to sibling model '%s'", payload["model"])
                continue

            status_code = getattr(response, "status_code", 200)
            if is_gemini and status_code == 400:
                err_low = str(getattr(response, "text", "") or "").lower()
                if "thinking" in err_low or "reasoning_effort" in err_low:
                    payload.pop("reasoning_effort", None)
                    response = client.post(url, json=payload, headers=headers)
                    status_code = getattr(response, "status_code", 200)
            if is_gemini and status_code == 404:
                fallback_model = self._discover_gemini_model(client, headers)
                if fallback_model and fallback_model != payload["model"]:
                    logger.warning(
                        "Gemini model '%s' returned 404; auto-switched to live model '%s'",
                        payload["model"],
                        fallback_model,
                    )
                    self.model = fallback_model
                    payload["model"] = fallback_model
                    response = client.post(url, json=payload, headers=headers)
                    status_code = getattr(response, "status_code", 200)

            if is_gemini and status_code in _TRANSIENT_HTTP_STATUS and attempt + 1 < max_attempts:
                logger.warning(
                    "Transient Gemini HTTP %s for model=%s (attempt %d/%d); retrying",
                    status_code,
                    payload["model"],
                    attempt + 1,
                    max_attempts,
                )
                if not in_test:
                    time.sleep(0.8 * (attempt + 1))
                # On final retry, fail over to a sibling fast Flash model if the primary is still overloaded.
                if attempt + 1 == max_attempts - 1 and alternate_models:
                    payload["model"] = alternate_models[0]
                    logger.warning("Failing over overloaded Gemini request to '%s'", payload["model"])
                continue
            break

        if response is None and last_exc is not None:
            raise last_exc
        status_code = getattr(response, "status_code", 200)
        if isinstance(status_code, int) and status_code >= 400:
            err_snippet = str(getattr(response, "text", "") or "")[:400]
            logger.error(
                "OpenAI-compatible LLM HTTP %s for model=%s: %s",
                status_code,
                payload["model"],
                err_snippet,
            )
        response.raise_for_status()
        body = response.json()
        choices = body.get("choices") or []
        if not choices:
            raise RuntimeError("OpenAI-compatible LLM returned no choices")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if content is None or not str(content).strip():
            finish_reason = choices[0].get("finish_reason", "unknown")
            raise RuntimeError(
                f"OpenAI-compatible LLM returned empty content (finish_reason={finish_reason})"
            )
        if not json_mode and choices[0].get('finish_reason') == 'length':
            raise RuntimeError('Model prose reached its token limit; incomplete content was withheld.')
        usage_raw = body.get("usage") or {}
        usage = {
            "prompt_tokens": usage_raw.get("prompt_tokens"),
            "completion_tokens": usage_raw.get("completion_tokens"),
            "total_tokens": usage_raw.get("total_tokens"),
            "reasoning_tokens": None,
        }
        return {"content": str(content), "usage": usage}

    def chat_with_usage(
        self, messages: list, system_prompt: str | None = None, max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> dict:
        """Return content plus provider token accounting when Groq supplies it."""
        if self.demo_mode:
            self.fallback_invocations += 1
            return {"content": self._demo_response(messages, system_prompt), "usage": {}}
        if self.provider == "openai_compatible":
            try:
                return self._chat_openai_compatible(messages, system_prompt, max_tokens, json_mode=json_mode)
            except Exception as exc:
                logger.error("OpenAI-compatible LLM error: %s", exc)
                raise RuntimeError(f"LLM error: {exc}") from exc
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)
        try:
            request_options = {
                "model": self.model,
                "messages": full_messages,
                "max_tokens": max_tokens,
                "temperature": 0.3,
            }
            if json_mode:
                request_options["response_format"] = {"type": "json_object"}
            # GPT-OSS counts private reasoning against the completion budget.
            # Groq SDK 0.9 accepts newer API fields through extra_body.
            if self.model.startswith("openai/gpt-oss-"):
                request_options["extra_body"] = {
                    "include_reasoning": False,
                    "reasoning_effort": "low",
                }
            response = self.client.chat.completions.create(
                **request_options,
            )
            content = response.choices[0].message.content
            if content is None or not str(content).strip():
                finish_reason = getattr(response.choices[0], "finish_reason", "unknown")
                raise RuntimeError(
                    "Groq returned an empty model response "
                    f"(model={self.model}, finish_reason={finish_reason})."
                )
            if not json_mode and getattr(response.choices[0], 'finish_reason', None) == 'length':
                raise RuntimeError('Model prose reached its token limit; incomplete content was withheld.')
            response_usage = getattr(response, "usage", None)
            usage = {
                "prompt_tokens": getattr(response_usage, "prompt_tokens", None),
                "completion_tokens": getattr(response_usage, "completion_tokens", None),
                "total_tokens": getattr(response_usage, "total_tokens", None),
            }
            completion_details = getattr(response_usage, "completion_tokens_details", None)
            usage["reasoning_tokens"] = getattr(
                completion_details, "reasoning_tokens",
                getattr(response_usage, "reasoning_tokens", None),
            )
            return {"content": str(content), "usage": usage}
        except Exception as exc:
            if "rate limit" in str(exc).lower() or "429" in str(exc):
                from config import settings
                if settings.GROQ_API_KEY_FALLBACK and settings.GROQ_API_KEY_FALLBACK != self.api_key:
                    logger.warning("Rate limit hit! Switching to GROQ_API_KEY_FALLBACK.")
                    self.api_key = settings.GROQ_API_KEY_FALLBACK
                    self.client.api_key = self.api_key
                    return self.chat_with_usage(messages, system_prompt, max_tokens, json_mode=json_mode)
            
            logger.error("Groq API error: %s", exc)
            if self.demo_mode:
                self.fallback_invocations += 1
                return self._demo_response(messages, system_prompt)
            raise RuntimeError(f"Groq API error: {exc}") from exc

    def extract_json(self, prompt: str, system_prompt: str | None = None, max_tokens: int = 800) -> str:
        return self.chat(
            messages=[{"role": "user", "content": prompt}],
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            json_mode=True,
        )

    def extract_json_with_usage(
        self, prompt: str, system_prompt: str | None = None, max_tokens: int = 800
    ) -> dict:
        return self.chat_with_usage(
            messages=[{"role": "user", "content": prompt}],
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            json_mode=True,
        )

    def _demo_response(self, messages: list, system_prompt: str | None) -> str:  # noqa: C901
        user_msg = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user_msg = m.get("content", "").lower()
                break

        if system_prompt and "extract" in system_prompt.lower():
            if "decision" in user_msg or "document" in user_msg:
                return json.dumps(
                    {
                        "decisions": [
                            {
                                "title": "Use event-driven architecture",
                                "reasoning": "Decouples services and improves scalability for async workflows.",
                                "related_components": ["ApiGateway"],
                            }
                        ]
                    }
                )
            return json.dumps({"entities": ["AuthModule", "JWT"]})

        if "jwt" in user_msg or "auth" in user_msg:
            return (
                "Based on the **JWT over sessions** decision (AuthModule): the team chose JWT because "
                "the client needs a mobile app with offline-capable auth tokens. Stateless tokens also "
                "simplify horizontal scaling.\n\n"
                "**Sources:** Decision — JWT over sessions; Component — AuthModule"
            )
        if "postgres" in user_msg or "database" in user_msg or "mongo" in user_msg:
            return (
                "Based on the **PostgreSQL over MongoDB** decision (DatabaseLayer): relational data with "
                "strict ACID requirements for billing and user accounts drove this choice. PostgreSQL "
                "provides mature tooling plus JSON columns where flexibility is needed.\n\n"
                "**Sources:** Decision — PostgreSQL over MongoDB; Component — DatabaseLayer"
            )
        return (
            "I'm Halite, your project knowledge assistant. Based on the available graph context, "
            "I can help explain architectural decisions and how they relate to components. "
            "Try asking about JWT, authentication, or database choices."
        )
