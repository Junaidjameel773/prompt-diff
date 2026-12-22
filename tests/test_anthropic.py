import io
import json
import urllib.error
import urllib.request

import pytest

from prompt_diff.providers import AnthropicProvider, ProviderError, get_provider


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def sent(monkeypatch):
    """Capture outgoing requests and answer with a canned Messages API reply."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    requests = []

    def urlopen(req, timeout):
        requests.append(req)
        body = {
            "content": [
                {"type": "thinking", "thinking": "hmm"},
                {"type": "text", "text": "Par"},
                {"type": "text", "text": "is"},
            ]
        }
        return FakeResponse(json.dumps(body).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return requests


def test_complete_sends_request_and_joins_text_blocks(sent):
    out = AnthropicProvider().complete("capital?", "claude-haiku-5-5", {})
    assert out == "Paris"
    req = sent[0]
    assert req.full_url == "https://api.anthropic.com/v1/messages"
    assert json.loads(req.data) == {
        "model": "claude-haiku-5-5",
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": "capital?"}],
        "temperature": 0,
    }
    assert req.get_header("X-api-key") == "sk-ant-test"
    assert req.get_header("Anthropic-version") == "2023-06-01"
    assert req.get_header("Content-type") == "application/json"


def test_params_override_defaults(sent):
    AnthropicProvider().complete("q", "m", {"temperature": 0.5, "max_tokens": 10})
    body = json.loads(sent[0].data)
    assert (body["temperature"], body["max_tokens"]) == (0.5, 10)


def test_missing_key_fails_before_request(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    def urlopen(*a, **k):
        raise AssertionError("no request expected")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    with pytest.raises(ProviderError, match="ANTHROPIC_API_KEY is not set"):
        AnthropicProvider().complete("q", "m", {})


def test_http_error_surfaces_status_and_message(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    err = {"type": "error", "error": {"type": "not_found_error", "message": "model: nope"}}

    def urlopen(req, timeout):
        body = io.BytesIO(json.dumps(err).encode())
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, body)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    with pytest.raises(ProviderError, match="anthropic HTTP 404: model: nope"):
        AnthropicProvider().complete("q", "nope", {})


def test_network_error_is_provider_error(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")

    def urlopen(req, timeout):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    with pytest.raises(ProviderError, match="anthropic request failed: connection refused"):
        AnthropicProvider().complete("q", "m", {})


def test_registered_as_anthropic():
    assert isinstance(get_provider("anthropic"), AnthropicProvider)
