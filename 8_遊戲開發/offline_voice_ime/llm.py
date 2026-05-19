from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from .config import LLMConfig


class LLMError(RuntimeError):
    pass


@dataclass(frozen=True)
class LLMResult:
    text: str
    backend: str
    model: str


class LLMProvider(Protocol):
    def polish(self, raw_text: str, system_prompt: str, user_prompt: str) -> LLMResult:
        ...

    def health(self) -> str:
        ...


class OllamaProvider:
    def __init__(self, config: LLMConfig):
        self.base_url = config.ollama.base_url.rstrip("/")
        self.model = config.ollama.model
        self.timeout = config.timeout_seconds

    def polish(self, raw_text: str, system_prompt: str, user_prompt: str) -> LLMResult:
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": 0.1, "num_predict": 512},
        }
        data = _post_json(f"{self.base_url}/api/chat", payload, self.timeout)
        message = data.get("message", {})
        text = str(message.get("content", "")).strip()
        if not text:
            raise LLMError("Ollama returned an empty response.")
        return LLMResult(text=text, backend="ollama", model=self.model)

    def health(self) -> str:
        data = _get_json(f"{self.base_url}/api/tags", min(self.timeout, 8))
        models = [item.get("name") for item in data.get("models", []) if isinstance(item, dict)]
        return "ok" if self.model in models else f"model_not_listed: {self.model}"


class LMStudioProvider:
    def __init__(self, config: LLMConfig):
        self.base_url = config.lmstudio.base_url.rstrip("/")
        self.model = config.lmstudio.model
        self.timeout = config.timeout_seconds

    def polish(self, raw_text: str, system_prompt: str, user_prompt: str) -> LLMResult:
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "max_tokens": 512,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = _post_json(f"{self.base_url}/chat/completions", payload, self.timeout)
        choices = data.get("choices", [])
        if not choices:
            raise LLMError("LM Studio returned no choices.")
        text = str(choices[0].get("message", {}).get("content", "")).strip()
        if not text:
            raise LLMError("LM Studio returned an empty response.")
        return LLMResult(text=text, backend="lmstudio", model=self.model)

    def health(self) -> str:
        data = _get_json(f"{self.base_url}/models", min(self.timeout, 8))
        ids = [item.get("id") for item in data.get("data", []) if isinstance(item, dict)]
        return "ok" if not ids or self.model in ids else f"model_not_listed: {self.model}"


def create_llm_provider(config: LLMConfig) -> LLMProvider:
    backend = config.backend.lower().replace("-", "_")
    if backend == "ollama":
        return OllamaProvider(config)
    if backend in {"lmstudio", "lm_studio", "openai_compatible"}:
        return LMStudioProvider(config)
    raise ValueError(f"Unsupported LLM backend: {config.backend}")


def _post_json(url: str, payload: dict, timeout: float) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise LLMError(str(exc)) from exc


def _get_json(url: str, timeout: float) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise LLMError(str(exc)) from exc
