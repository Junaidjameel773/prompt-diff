"""End-to-end tests of the v0.1 pipeline through the Typer CLI, using the fake provider."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.providers import PROVIDERS, FakeProvider

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "basic.yaml"


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """Temp cwd with two prompt files; cache and runs land under it."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROMPT_DIFF_CACHE_DIR", raising=False)
    (tmp_path / "a.txt").write_text("Answer briefly: {question}", encoding="utf-8")
    (tmp_path / "b.txt").write_text("Q: {question}\nA:", encoding="utf-8")
    return tmp_path


def use_fake(monkeypatch) -> FakeProvider:
    """Route `fake:` models to one inspectable instance."""
    fake = FakeProvider()
    monkeypatch.setitem(PROVIDERS, "fake", lambda: fake)
    return fake


def run(*extra):
    args = ["run", str(EXAMPLE), "--a", "a.txt", "--b", "b.txt", "--model", "fake:echo", *extra]
    return CliRunner().invoke(app, args)


def saved_runs(workdir):
    return sorted((workdir / ".prompt-diff" / "runs").glob("*.json"))


def test_run_writes_json_with_every_case(workdir, monkeypatch):
    fake = use_fake(monkeypatch)
    result = run()
    assert result.exit_code == 0, result.output
    [path] = saved_runs(workdir)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["run_id"] in result.output
    assert [c["id"] for c in data["cases"]] == ["capital-france", "year-format"]
    assert data["cases"][0]["a"].startswith("Answer briefly: What is the capital of France?")
    assert data["cases"][0]["b"].startswith("Q: What is the capital of France?")
    assert data["cases"][1]["expect"] == {"regex": "^1969$"}
    assert fake.calls == 4


def test_second_identical_run_hits_cache(workdir, monkeypatch):
    use_fake(monkeypatch)
    assert run().exit_code == 0
    fresh = use_fake(monkeypatch)
    result = run()
    assert result.exit_code == 0, result.output
    assert fresh.calls == 0
    first, second = (json.loads(p.read_text(encoding="utf-8")) for p in saved_runs(workdir))
    assert first["cases"] == second["cases"]


def test_no_cache_forces_fresh_calls(workdir, monkeypatch):
    use_fake(monkeypatch)
    assert run().exit_code == 0
    fresh = use_fake(monkeypatch)
    assert run("--no-cache").exit_code == 0
    assert fresh.calls == 4


def test_bad_testset_path_is_readable_error(workdir):
    args = ["run", "missing.yaml", "--a", "a.txt", "--b", "b.txt", "--model", "fake:echo"]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "error: cannot read missing.yaml" in result.output
    assert "Traceback" not in result.output
    assert saved_runs(workdir) == []


def test_bad_provider_is_readable_error(workdir):
    args = ["run", str(EXAMPLE), "--prompt", "a.txt", "--model-a", "fake:x", "--model-b", "nope:y"]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "error: unknown provider 'nope' (valid: " in result.output
    assert saved_runs(workdir) == []
