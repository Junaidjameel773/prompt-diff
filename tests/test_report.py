from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.report import render_report
from prompt_diff.runner import save_run

VARIANTS = {
    "a": {"prompt": "a.txt", "model": "fake:x"},
    "b": {"prompt": "b.txt", "model": "fake:y"},
}


def case(case_id, a, b, score_a, score_b):
    return {"id": case_id, "a": a, "b": b, "score": {"a": score_a, "b": score_b}}


RUN = {
    "run_id": "20260101-000000-aaaa",
    "created": "2026-01-01T09:30:00",
    "testset": "t.yaml",
    "variants": VARIANTS,
    "cases": [
        case("a-wins", "Paris", "Lyon", "pass", "fail"),
        case("tie", "1969", "1969", "pass", "pass"),
        case("b-wins", "x", "y", "fail", "pass"),
        case("b-wins-2", "x", "y", "fail", "pass"),
        case("free-form", "hi", "hello", "unscored", "unscored"),
    ],
}


def test_header_and_summary():
    md = render_report(RUN)
    assert md.startswith("# prompt-diff report: 20260101-000000-aaaa\n")
    assert "- **Test set:** `t.yaml`" in md
    assert "- **A:** `a.txt on fake:x`" in md
    assert "- **B:** `b.txt on fake:y`" in md
    assert "- **Date:** 2026-01-01 09:30:00" in md
    assert "| A | 2/4 (50%) | 1 | 2 | 1 |" in md
    assert "| B | 3/4 (75%) | 2 | 1 | 1 |" in md
    assert "Unscored cases: 1 of 5." in md


def test_per_case_sections():
    md = render_report(RUN)
    assert "### a-wins\n\n**A** (pass)\n\n```\nParis\n```\n\n**B** (fail)\n\n```\nLyon\n```" in md
    assert "**A** (unscored)" in md


def test_pass_rate_without_scored_cases():
    run = RUN | {"cases": [case("free", "a", "b", "unscored", "unscored")]}
    assert "| A | n/a | 0 | 0 | 0 |" in render_report(run)


def test_output_with_code_fence_gets_longer_fence():
    run = RUN | {"cases": [case("code", "```py\nx = 1\n```\n", "plain", "unscored", "unscored")]}
    md = render_report(run)
    assert "````\n```py\nx = 1\n```\n````" in md


def test_cli_report_stdout_and_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    save_run(RUN, tmp_path / ".prompt-diff" / "runs")
    result = CliRunner().invoke(app, ["report", "latest"])
    assert result.exit_code == 0, result.output
    assert result.output == render_report(RUN)
    result = CliRunner().invoke(app, ["report", RUN["run_id"], "-o", "out.md"])
    assert result.exit_code == 0, result.output
    assert "wrote out.md" in result.output
    assert (tmp_path / "out.md").read_text(encoding="utf-8") == render_report(RUN)


def test_cli_report_errors(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    missing = CliRunner().invoke(app, ["report", "nope"])
    assert missing.exit_code == 2
    assert "error: no run 'nope'" in missing.output
    save_run(RUN, tmp_path / ".prompt-diff" / "runs")
    unwritable = CliRunner().invoke(app, ["report", "latest", "-o", "no/such/dir/r.md"])
    assert unwritable.exit_code == 2
    assert "error:" in unwritable.output
