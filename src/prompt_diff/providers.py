"""Model provider contract, the fake provider, and name resolution."""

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


PROVIDERS: dict[str, type] = {"fake": FakeProvider}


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
