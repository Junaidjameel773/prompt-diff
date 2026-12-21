from typer.testing import CliRunner

from prompt_diff.cache import cache_dir, cache_key, cached_complete, clear_cache
from prompt_diff.cli import app
from prompt_diff.providers import FakeProvider


def test_second_call_makes_zero_provider_calls(tmp_path):
    p = FakeProvider({"q": "a"})
    assert cached_complete(p, "fake", "echo", "q", {}, tmp_path) == "a"
    assert p.calls == 1
    fresh = FakeProvider()
    assert cached_complete(fresh, "fake", "echo", "q", {}, tmp_path) == "a"
    assert fresh.calls == 0


def test_key_covers_every_input():
    variants = [
        ("fake", "echo", "q", {"temperature": 0}),
        ("openai", "echo", "q", {"temperature": 0}),
        ("fake", "other", "q", {"temperature": 0}),
        ("fake", "echo", "q2", {"temperature": 0}),
        ("fake", "echo", "q", {"temperature": 1}),
    ]
    assert len({cache_key(*v) for v in variants}) == len(variants)
    assert cache_key(*variants[0]) == cache_key(*variants[0])


def test_key_ignores_param_order():
    assert cache_key("p", "m", "q", {"a": 1, "b": 2}) == cache_key("p", "m", "q", {"b": 2, "a": 1})


def test_one_json_file_per_entry(tmp_path):
    p = FakeProvider()
    cached_complete(p, "fake", "echo", "q1", {}, tmp_path)
    cached_complete(p, "fake", "echo", "q2", {}, tmp_path)
    assert sorted(f.suffix for f in tmp_path.iterdir()) == [".json", ".json"]


def test_corrupt_entry_is_recomputed(tmp_path):
    p = FakeProvider()
    cached_complete(p, "fake", "echo", "q", {}, tmp_path)
    next(tmp_path.glob("*.json")).write_text("not json", encoding="utf-8")
    assert cached_complete(p, "fake", "echo", "q", {}, tmp_path) == "q"
    assert p.calls == 2


def test_cache_dir_env(monkeypatch, tmp_path):
    monkeypatch.delenv("PROMPT_DIFF_CACHE_DIR", raising=False)
    assert str(cache_dir()) == ".prompt-diff/cache"
    monkeypatch.setenv("PROMPT_DIFF_CACHE_DIR", str(tmp_path))
    assert cache_dir() == tmp_path


def test_clear_keeps_unrelated_files(tmp_path):
    cached_complete(FakeProvider(), "fake", "echo", "q", {}, tmp_path)
    (tmp_path / "notes.txt").write_text("mine", encoding="utf-8")
    assert clear_cache(tmp_path) == 1
    assert [f.name for f in tmp_path.iterdir()] == ["notes.txt"]


def test_clear_missing_dir(tmp_path):
    assert clear_cache(tmp_path / "nope") == 0


def test_cli_cache_clear(monkeypatch, tmp_path):
    cache = tmp_path / "cache"
    monkeypatch.setenv("PROMPT_DIFF_CACHE_DIR", str(cache))
    for q in ("a", "b"):
        cached_complete(FakeProvider(), "fake", "echo", q, {})
    result = CliRunner().invoke(app, ["cache", "clear"])
    assert result.exit_code == 0
    assert "removed 2 cached entries" in result.output
    assert not cache.exists()
