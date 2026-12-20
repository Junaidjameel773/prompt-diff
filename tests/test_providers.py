import pytest

from prompt_diff.providers import FakeProvider, ProviderError, get_provider, parse_model


def test_fake_echoes_and_counts():
    p = FakeProvider()
    assert p.complete("hello", "echo", {}) == "hello"
    assert p.complete("hello", "echo", {}) == "hello"
    assert p.calls == 2


def test_fake_canned_answers():
    p = FakeProvider({"q": "a"})
    assert p.complete("q", "echo", {}) == "a"
    assert p.complete("other", "echo", {}) == "other"


def test_get_provider_fake():
    assert isinstance(get_provider("fake"), FakeProvider)


def test_get_provider_unknown_lists_valid_names():
    with pytest.raises(ProviderError, match=r"'nope'.*valid: .*fake"):
        get_provider("nope")


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("fake:echo", ("fake", "echo")),
        ("openai:gpt-4o-mini", ("openai", "gpt-4o-mini")),
        ("x:a:b", ("x", "a:b")),
    ],
)
def test_parse_model(spec, expected):
    assert parse_model(spec) == expected


@pytest.mark.parametrize("spec", ["gpt-4o", ":gpt-4o", "openai:", ""])
def test_parse_model_invalid(spec):
    with pytest.raises(ProviderError, match="provider:model"):
        parse_model(spec)
