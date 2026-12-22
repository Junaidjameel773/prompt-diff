"""Model provider contract, the fake / OpenAI / Anthropic providers, and name resolution."""

import json
import os
import urllib.error
import urllib.request
from typing import Any, Protocol


class ProviderError(ValueError):
    """Raised for unknown providers, bad model strings, or failed completions."""


class Provider(Protocol):
    def complete(self, prompt: str, model: str, params: dict[str, Any]) -> str: ...


class FakeProvider:
    """Offline provider: returns a canned answer for known prompts, else echoes the prompt."""

    def __init__(self, answers: dict[str, str] | None = None) -> None:
        self.answers = answers or {}
        self.calls = 0

    def complete(self, prompt: str, model: str, params: dict[str, Any]) -> str:
        self.calls += 1
        return self.answers.get(prompt, prompt)


class OpenAIProvider:
    """OpenAI Chat Completions over stdlib urllib. Params default to `temperature=0`."""

    url = "https://api.openai.com/v1/chat/completions"

    def complete(self, prompt: str, model: str, params: dict[str, Any]) -> str:
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ProviderError("OPENAI_API_KEY is not set")
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            **params,
        }
        data = _post_json("openai", self.url, body, {"Authorization": f"Bearer {key}"})
        return data["choices"][0]["message"]["content"]


class AnthropicProvider:
    """Anthropic Messages API over stdlib urllib. Defaults: `temperature=0`, `max_tokens=1024`."""

    url = "https://api.anthropic.com/v1/messages"

    def complete(self, prompt: str, model: str, params: dict[str, Any]) -> str:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        body = {
            "model": model,
            "max_tokens": 1024,  # required by the API
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            **params,
        }
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        data = _post_json("anthropic", self.url, body, headers)
        return "".join(block["text"] for block in data["content"] if block["type"] == "text")


def _post_json(name: str, url: str, body: dict, headers: dict[str, str]) -> Any:
    """POST `body` as JSON and return the parsed reply; failures become ProviderError."""
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={**headers, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise ProviderError(f"{name} HTTP {e.code}: {_api_error(e)}") from e
    except urllib.error.URLError as e:
        raise ProviderError(f"{name} request failed: {e.reason}") from e


def _api_error(e: urllib.error.HTTPError) -> str:
    """Pull `error.message` out of an API error body, falling back to the raw text."""
    raw = e.read().decode(errors="replace")
    try:
        return json.loads(raw)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return raw or str(e.reason)


PROVIDERS: dict[str, type] = {
    "anthropic": AnthropicProvider,
    "fake": FakeProvider,
    "openai": OpenAIProvider,
}


def get_provider(name: str) -> Provider:
    """Instantiate the provider registered under `name`."""
    if name not in PROVIDERS:
        valid = ", ".join(sorted(PROVIDERS))
        raise ProviderError(f"unknown provider {name!r} (valid: {valid})")
    return PROVIDERS[name]()


def parse_model(spec: str) -> tuple[str, str]:
    """Split a `provider:model` string, e.g. `openai:gpt-4o-mini` -> ("openai", "gpt-4o-mini")."""
    provider, sep, model = spec.partition(":")
    if not sep or not provider or not model:
        raise ProviderError(f"model must look like 'provider:model', got {spec!r}")
    return provider, model
