"""LLM backend wrappers for local Ollama and hosted Gemini."""

import os
import re
import time
from abc import ABC, abstractmethod

import requests


class BackendUnavailableError(RuntimeError):
    """Raised when a configured backend is unreachable or lacks credentials."""


class Backend(ABC):
    name: str
    model: str
    is_hosted: bool = False
    # Privacy step: mask emails, phones and amounts before text leaves the laptop.
    redact: bool = False
    pseudonymize: bool = False
    # Add worked examples to the prompts (used for the small local model ablation).
    few_shot: bool = False
    # Ask for the message's category before the promise list (ollama_decide specs).
    decide: bool = False
    # Ask what the new message does before naming a promise to close (ollama_decide_close spec).
    close_decide: bool = False

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the backend can accept requests."""

    @abstractmethod
    def complete(self, prompt: str, json_schema: dict | None = None) -> tuple[str, int, int, float]:
        """Run completion and return (text, input_tokens, output_tokens, seconds).

        json_schema, when given, fixes the shape of the JSON the model may return.
        """


def sanitize_ollama_backend_name(model: str) -> str:
    """Turn an Ollama model name such as 'llama3.2:3b' into 'ollama_llama3_2_3b'."""
    return "ollama_" + re.sub(r"[^A-Za-z0-9]", "_", model)


class OllamaBackend(Backend):
    name = "ollama"
    is_hosted = False

    def __init__(
        self,
        model: str | None = None,
        base_url: str = "http://localhost:11434",
        name: str | None = None,
        think: bool = False,
    ):
        self.model = model or os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
        self.base_url = base_url.rstrip("/")
        if name is not None:
            self.name = name
        self.think = think
        self._thinking: bool | None = None

    def _supports_thinking(self) -> bool:
        if self._thinking is None:
            try:
                resp = requests.post(
                    f"{self.base_url}/api/show", json={"model": self.model}, timeout=10
                )
                resp.raise_for_status()
                self._thinking = "thinking" in resp.json().get("capabilities", [])
            except (requests.RequestException, ValueError, AttributeError, TypeError):
                self._thinking = False
        return self._thinking

    def is_available(self) -> bool:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def complete(self, prompt: str, json_schema: dict | None = None) -> tuple[str, int, int, float]:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            # Plain "json" mode only allows a JSON object, so a small model asked for an
            # array or for null answered "{}" most of the time. A schema lets it say
            # "no promise" ({"promises": []}) or "no closure" ({"pid": null, ...}).
            "format": json_schema or "json",
            # Greedy decoding; other sampling settings stay at each model's Ollama defaults.
            # num_predict caps a runaway answer (the longest qwen2.5:3b answer was 165 tokens).
            # A thinking run needs room for its reasoning tokens, so it gets a larger context.
            "options": (
                {"temperature": 0, "num_ctx": 8192, "num_predict": 4096}
                if self.think
                else {"temperature": 0, "num_predict": 512}
            ),
        }
        # Models with a thinking capability get think set explicitly (off unless the
        # ollama_think spec); other models get no think field.
        if self._supports_thinking():
            payload["think"] = self.think
        start = time.perf_counter()
        try:
            resp = requests.post(url, json=payload, timeout=600 if self.think else 120)
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise BackendUnavailableError(f"Ollama request failed: {exc}") from exc
        elapsed = time.perf_counter() - start
        data = resp.json()
        text = data.get("message", {}).get("content", "")
        input_tokens = int(data.get("prompt_eval_count") or 0)
        output_tokens = int(data.get("eval_count") or 0)
        return text, input_tokens, output_tokens, elapsed


class GeminiBackend(Backend):
    name = "gemini"
    is_hosted = True
    redact = True

    def __init__(self, model: str | None = None):
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
        # GEMINI_API_KEYS (comma separated) lets a run move to the next key when
        # one hits its free tier daily cap. Falls back to GEMINI_API_KEY.
        keys = os.environ.get("GEMINI_API_KEYS", "") or os.environ.get("GEMINI_API_KEY", "")
        self.api_keys = [k.strip() for k in keys.split(",") if k.strip()]
        self.api_key = self.api_keys[0] if self.api_keys else ""
        self._client = None

    def is_available(self) -> bool:
        if not self.api_key:
            return False
        try:
            from google import genai  # noqa: F401
        except ImportError:
            return False
        return True

    def _get_client(self):
        if self._client is None:
            if not self.api_key:
                raise BackendUnavailableError("GEMINI_API_KEY is not set.")
            try:
                from google import genai
            except ImportError as exc:
                raise BackendUnavailableError("google-genai package is not installed.") from exc
            # v1beta: the "latest" aliases and newer models are only served there.
            self._client = genai.Client(api_key=self.api_key, http_options={"api_version": "v1beta"})
        return self._client

    def _call_with_retry(self, client, prompt, config):
        # Free tier allows only a few requests per minute: wait between calls,
        # and on a 429 wait and retry a few times. A daily quota error is raised.
        wait = float(os.environ.get("GEMINI_MIN_INTERVAL", "6"))
        gap = time.monotonic() - getattr(self, "_last_call", 0.0)
        if gap < wait:
            time.sleep(wait - gap)
        for attempt in range(6):
            try:
                self._last_call = time.monotonic()
                return client.models.generate_content(model=self.model, contents=prompt, config=config)
            except Exception as exc:
                text = str(exc)
                # 429 = rate limit, 500/503 = server busy: both are worth a retry.
                daily = "perday" in text.lower() or "per day" in text.lower()
                retryable = ("429" in text and not daily) or "503" in text or "500" in text
                if daily and self.api_keys.index(self.api_key) + 1 < len(self.api_keys):
                    self.api_key = self.api_keys[self.api_keys.index(self.api_key) + 1]
                    self._client = None
                    client = self._get_client()
                    continue
                if not retryable or attempt == 5:
                    raise
                time.sleep(20 * (attempt + 1))

    def complete(self, prompt: str, json_schema: dict | None = None) -> tuple[str, int, int, float]:
        # json_schema is not sent: Gemini's JSON mode can return an array or null, and its
        # measured runs used plain JSON mode, so adding a schema would change the setup.
        from google.genai import types

        client = self._get_client()
        config = types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
        )
        try:
            resp = self._call_with_retry(client, prompt, config)
        except Exception as exc:
            raise BackendUnavailableError(f"Gemini request failed: {exc}") from exc
        # Latency of the successful request only, not the free tier pacing wait.
        elapsed = time.monotonic() - self._last_call
        text = resp.text or ""
        usage = getattr(resp, "usage_metadata", None)
        input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        # Thinking tokens are billed as output, so count them.
        output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0) + int(
            getattr(usage, "thoughts_token_count", 0) or 0
        )
        return text, input_tokens, output_tokens, elapsed


class GeminiNoRedactBackend(GeminiBackend):
    """Same model with the privacy step off, only to measure what redaction costs."""

    name = "gemini_noredact"
    redact = False


class GeminiPseudoBackend(GeminiBackend):
    """Gemini with PII redaction plus participant name pseudonymization."""

    name = "gemini_pseudo"
    redact = True
    pseudonymize = True

    def __init__(self, model: str | None = None, participant_names: list[str] | None = None):
        super().__init__(model=model)
        self.participant_names = list(participant_names or [])
