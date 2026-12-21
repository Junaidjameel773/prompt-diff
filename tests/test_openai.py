import io
import json
import urllib.error
import urllib.request

import pytest

from prompt_diff.providers import OpenAIProvider, ProviderError, get_provider


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def sent(monkeypatch):
    """Capture outgoing requests and answer with a canned completion."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    requests = []

    def urlopen(req, timeout):
        requests.append(req)
        body = {"choices": [{"message": {"content": "Paris"}}]}
        return FakeResponse(json.dumps(body).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return requests


def test_complete_sends_request_and_returns_content(sent):
    out = OpenAIProvider().complete("capital?", "gpt-4o-mini", {"max_tokens": 5})
    assert out == "Paris"
    req = sent[0]
    body = json.loads(req.data)
    assert body == {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "capital?"}],
        "temperature": 0,
        "max_tokens": 5,
    }
    assert req.get_header("Authorization") == "Bearer sk-test"


def test_temperature_override(sent):
    OpenAIProvider().complete("q", "m", {"temperature": 0.7})
    assert json.loads(sent[0].data)["temperature"] == 0.7


def test_missing_key_fails_before_request(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    def urlopen(*a, **k):
        raise AssertionError("no request expected")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    with pytest.raises(ProviderError, match="OPENAI_API_KEY"):
        OpenAIProvider().complete("q", "m", {})


def test_http_error_surfaces_status_and_message(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    err_body = json.dumps({"error": {"message": "Invalid model"}}).encode()

    def urlopen(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, io.BytesIO(err_body))

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    with pytest.raises(ProviderError, match="HTTP 404: Invalid model"):
        OpenAIProvider().complete("q", "m", {})


def test_registered_as_openai():
    assert isinstance(get_provider("openai"), OpenAIProvider)
