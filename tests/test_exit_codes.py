"""Exit codes of `run` as a CI gate: 0 ok, 1 regression, 2 usage or config error."""

import json

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app


@pytest.fixture
def gate(tmp_path, monkeypatch):
    """Run 20 cases where A always passes and B fails the first `b_fails`."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROMPT_DIFF_CACHE_DIR", raising=False)
    monkeypatch.delenv("PROMPT_DIFF_JUDGE_MODEL", raising=False)
    (tmp_path / "good.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "mixed.txt").write_text("{word}", encoding="utf-8")

    def run(*flags, b_fails=0, a="good.txt", b="mixed.txt", expect=None):
        cases = [
            {
                "id": f"c{i}",
                "vars": {"word": "bad" if i < b_fails else "ok"},
                "expect": {"exact": "ok"} if expect is None else expect,
            }
            for i in range(20)
        ]
        (tmp_path / "t.yaml").write_text(json.dumps({"cases": cases}), encoding="utf-8")
        args = ["run", "t.yaml", "--a", a, "--b", b, "--model", "fake:x", *flags]
        return CliRunner().invoke(app, args)

    return run


def test_equal_pass_rate_exits_0(gate):
    result = gate("--fail-on-regression")
    assert result.exit_code == 0, result.output


def test_improvement_exits_0(gate):
    result = gate("--fail-on-regression", b_fails=5, a="mixed.txt", b="good.txt")
    assert result.exit_code == 0, result.output


def test_regression_exits_1_and_still_saves_the_run(gate, tmp_path):
    result = gate("--fail-on-regression", b_fails=1)
    assert result.exit_code == 1
    assert "regression: pass rate fell from 100.0% to 95.0% (allowed drop 0.0%)" in result.output
    assert len(list((tmp_path / ".prompt-diff" / "runs").glob("*.json"))) == 1


def test_regression_without_the_flag_exits_0(gate):
    assert gate(b_fails=5).exit_code == 0


@pytest.mark.parametrize(("b_fails", "code"), [(1, 0), (2, 1)])
def test_max_drop_allows_a_drop_up_to_the_limit(gate, b_fails, code):
    result = gate("--fail-on-regression", "--max-drop", "0.05", b_fails=b_fails)
    assert result.exit_code == code, result.output


def test_nothing_scored_exits_2(gate):
    result = gate("--fail-on-regression", expect={})
    assert result.exit_code == 2
    assert "needs cases with exact or regex checks" in result.output


@pytest.mark.parametrize(
    "flags",
    [["--max-drop", "0.05"], ["--fail-on-regression", "--max-drop", "5"]],
)
def test_bad_max_drop_exits_2(gate, tmp_path, flags):
    assert gate(*flags).exit_code == 2
    assert not (tmp_path / ".prompt-diff").exists()


def test_missing_prompt_file_exits_2(gate):
    assert gate("--fail-on-regression", b="nope.txt").exit_code == 2


def test_unwritable_output_folder_exits_2(gate, tmp_path):
    (tmp_path / ".prompt-diff").write_text("a file, not a folder", encoding="utf-8")
    result = gate("--fail-on-regression")
    assert result.exit_code == 2
    assert "error:" in result.output
