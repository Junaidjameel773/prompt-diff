import json

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.diff import render_diff
from prompt_diff.judge import judge, parse_verdict
from prompt_diff.providers import PROVIDERS
from prompt_diff.report import render_report
from prompt_diff.runner import load_run
from prompt_diff.testset import TestSetError, load_testset

TESTSET = """
cases:
  - id: judged
    vars: {q: one}
    expect: {judge: "Which is more polite?"}
  - id: plain
    vars: {q: two}
"""


class PoliteJudge:
    """Fake provider: echoes prompts, and as a judge prefers the response starting `please`."""

    def __init__(self):
        self.judge_prompts = []

    def complete(self, prompt, model, params):
        if model != "judge":
            return prompt
        self.judge_prompts.append(prompt)
        return "A" if "<response_a>\nplease" in prompt else "B"


@pytest.fixture
def fake(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROMPT_DIFF_CACHE_DIR", raising=False)
    monkeypatch.delenv("PROMPT_DIFF_JUDGE_MODEL", raising=False)
    (tmp_path / "t.yaml").write_text(TESTSET, encoding="utf-8")
    (tmp_path / "a.txt").write_text("give {q}", encoding="utf-8")
    (tmp_path / "b.txt").write_text("please give {q}", encoding="utf-8")
    provider = PoliteJudge()
    monkeypatch.setitem(PROVIDERS, "fake", lambda: provider)
    return provider


def run(*extra):
    args = ["run", "t.yaml", "--a", "a.txt", "--b", "b.txt", "--model", "fake:echo", *extra]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    return result


@pytest.mark.parametrize(
    ("reply", "verdict"),
    [
        ("A", "A"),
        (" b.\n", "B"),
        ("**Tie**", "tie"),
        ("A is better", "invalid"),
        ("", "invalid"),
    ],
)
def test_parse_verdict(reply, verdict):
    assert parse_verdict(reply) == verdict


def test_judge_order_varies_by_case_and_verdict_maps_back():
    prompts = []

    def prefer_good(prompt):
        prompts.append(prompt)
        return "A" if "<response_a>\ngood" in prompt else "B"

    verdicts = {judge(prefer_good, f"c{i}", "x", {}, "good", "bad") for i in range(20)}
    assert verdicts == {"A"}
    shown_first = {"<response_a>\ngood" in p for p in prompts}
    assert shown_first == {True, False}


def test_judge_order_is_stable_across_runs():
    prompts = []
    for _ in range(2):
        judge(lambda p: prompts.append(p) or "tie", "c1", "x", {}, "1", "2")
    assert prompts[0] == prompts[1]


def test_identical_outputs_tie_without_a_call():
    def fail(prompt):
        raise AssertionError("judge should not be called")

    assert judge(fail, "c", "x", {}, "same", "same") == "tie"


def test_per_case_judge_reaches_diff_and_report(fake):
    result = run("--judge-model", "fake:judge")
    assert "judge: A 0, B 1, tie 0" in result.output
    [prompt] = fake.judge_prompts
    assert "Criteria: Which is more polite?" in prompt
    saved = load_run("latest")
    assert saved["cases"][0]["judge"] == "B"
    assert "judge" not in saved["cases"][1]
    assert "== judged  A: unscored  B: unscored  judge: B" in render_diff(saved, 80)
    report = render_report(saved)
    assert "Judge verdicts (`fake:judge`): A 0, B 1, tie 0." in report
    assert report.count("**Judge:** B") == 1


def test_global_judge_uses_env_model_and_cache(fake, monkeypatch):
    monkeypatch.setenv("PROMPT_DIFF_JUDGE_MODEL", "fake:judge")
    assert "judge: A 0, B 2, tie 0" in run("--judge").output
    run("--judge")
    assert len(fake.judge_prompts) == 2
    run("--judge", "--no-cache")
    assert len(fake.judge_prompts) == 4


@pytest.mark.parametrize("flags", [[], ["--judge"]])
def test_no_judge_model_skips_with_one_warning(fake, flags):
    result = run(*flags)
    assert result.output.count("warning: judge checks skipped") == 1
    assert fake.judge_prompts == []
    assert "Judge" not in render_report(load_run("latest"))


def test_bad_judge_model_fails_before_any_call(fake, tmp_path):
    args = ["run", "t.yaml", "--a", "a.txt", "--b", "b.txt", "--model", "fake:echo"]
    result = CliRunner().invoke(app, [*args, "--judge-model", "nope:x"])
    assert result.exit_code == 1
    assert "unknown provider 'nope'" in result.output
    assert not (tmp_path / ".prompt-diff").exists()


@pytest.mark.parametrize("value", ["", "  ", 5, ["x"]])
def test_judge_criteria_must_be_text(tmp_path, value):
    path = tmp_path / "t.yaml"
    path.write_text(json.dumps({"cases": [{"id": "c", "expect": {"judge": value}}]}))
    with pytest.raises(TestSetError, match="'judge' must be a non-empty string"):
        load_testset(path)
