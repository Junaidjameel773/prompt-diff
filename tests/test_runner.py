import json

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.prompts import PromptError
from prompt_diff.providers import PROVIDERS, FakeProvider, ProviderError
from prompt_diff.runner import run_ab, save_run

TESTSET = """
cases:
  - id: c1
    vars: {q: one}
  - id: c2
    vars: {q: two}
    expect: {exact: two}
"""


@pytest.fixture
def files(tmp_path, monkeypatch):
    """Test set and two prompts in a temp cwd, with a shared fake provider."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "t.yaml").write_text(TESTSET, encoding="utf-8")
    (tmp_path / "a.txt").write_text("A {q}", encoding="utf-8")
    (tmp_path / "b.txt").write_text("B {q}", encoding="utf-8")
    fake = FakeProvider({"A two": "B two"})
    monkeypatch.setitem(PROVIDERS, "fake", lambda: fake)
    return fake


def prompts_variants(model="fake:echo"):
    return {"a": {"prompt": "a.txt", "model": model}, "b": {"prompt": "b.txt", "model": model}}


def test_run_ab_prompt_vs_prompt(files):
    run = run_ab("t.yaml", prompts_variants())
    assert run["testset"] == "t.yaml"
    assert run["variants"] == prompts_variants()
    unscored = {"a": "unscored", "b": "unscored"}
    failed = {"a": "fail", "b": "fail"}
    assert run["cases"] == [
        {"id": "c1", "vars": {"q": "one"}, "expect": {}, "a": "A one", "b": "B one"}
        | {"score": unscored},
        {"id": "c2", "vars": {"q": "two"}, "expect": {"exact": "two"}, "a": "B two", "b": "B two"}
        | {"score": failed},
    ]
    assert run["totals"]["a"] == {"pass": 0, "fail": 1, "unscored": 1}
    assert files.calls == 4


def test_run_ab_uses_cache_unless_disabled(files):
    run_ab("t.yaml", prompts_variants())
    run_ab("t.yaml", prompts_variants())
    assert files.calls == 4
    run_ab("t.yaml", prompts_variants(), use_cache=False)
    assert files.calls == 8


def test_run_ab_fails_before_any_call(files, tmp_path):
    (tmp_path / "b.txt").write_text("B {missing}", encoding="utf-8")
    with pytest.raises(PromptError, match="missing"):
        run_ab("t.yaml", prompts_variants())
    with pytest.raises(ProviderError, match="unknown provider"):
        run_ab("t.yaml", prompts_variants("nope:x"))
    assert files.calls == 0


def test_save_run(tmp_path):
    run = {"run_id": "r1", "cases": []}
    path = save_run(run, tmp_path / "runs")
    assert path == tmp_path / "runs" / "r1.json"
    assert json.loads(path.read_text(encoding="utf-8")) == run


def test_cli_run_prompts(files, tmp_path):
    result = CliRunner().invoke(
        app, ["run", "t.yaml", "--a", "a.txt", "--b", "b.txt", "--model", "fake:echo"]
    )
    assert result.exit_code == 0, result.output
    assert "2 cases, 1 differ" in result.output
    assert "A: 0 pass, 1 fail, 1 unscored" in result.output
    [saved] = (tmp_path / ".prompt-diff" / "runs").glob("*.json")
    run = json.loads(saved.read_text(encoding="utf-8"))
    assert run["run_id"] in result.output
    assert [c["id"] for c in run["cases"]] == ["c1", "c2"]


def test_cli_run_models(files, tmp_path):
    args = ["run", "t.yaml", "--prompt", "a.txt", "--model-a", "fake:x", "--model-b", "fake:y"]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    assert "2 cases, 0 differ" in result.output


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["--a", "a.txt", "--b", "b.txt"],
        ["--a", "a.txt", "--b", "b.txt", "--model", "fake:x", "--model-a", "fake:y"],
        ["--prompt", "a.txt", "--model-a", "fake:x"],
        ["--prompt", "a.txt", "--model-a", "fake:x", "--model-b", "fake:y", "--a", "a.txt"],
    ],
)
def test_cli_run_bad_flag_combinations_exit_2(files, args):
    result = CliRunner().invoke(app, ["run", "t.yaml", *args])
    assert result.exit_code == 2
    assert "--model-a" in result.output
    assert files.calls == 0
