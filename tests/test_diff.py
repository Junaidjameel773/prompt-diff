import json

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.diff import render_diff, side_by_side
from prompt_diff.runner import RunError, load_run, save_run

VARIANTS = {
    "a": {"prompt": "a.txt", "model": "fake:x"},
    "b": {"prompt": "b.txt", "model": "fake:x"},
}


def make_run(run_id="20260101-000000-aaaa", cases=None):
    cases = cases or [
        {"id": "same", "expect": {"exact": "Paris"}, "a": "Paris", "b": "Paris"},
        {"id": "changed", "expect": {"exact": "Paris"}, "a": "Paris", "b": "Lyon"},
    ]
    for c in cases:
        c.setdefault("score", {"a": "pass", "b": "fail"})
    return {"run_id": run_id, "testset": "t.yaml", "variants": VARIANTS, "cases": cases}


def test_side_by_side_marks():
    rows = side_by_side("same\nold\ngone", "same\nnew", width=23)
    assert rows == ["same         same", "old        | new", "gone       <"]
    assert side_by_side("x", "x\nadded", width=23)[-1] == "           > added"


def test_side_by_side_wraps_long_lines_to_column_width():
    rows = side_by_side("short", "word " * 10, width=33)
    assert len(rows) > 1
    assert all(len(r) <= 33 for r in rows)
    assert rows[0].startswith("short") and rows[1].startswith(" " * 16 + "|")


def test_side_by_side_color_only_on_changes():
    plain = side_by_side("a", "a", width=23, color=True)
    assert "\x1b[" not in plain[0]
    colored = side_by_side("a", "b", width=23, color=True)
    assert "\x1b[31m" in colored[0] and "\x1b[32m" in colored[0]


def test_render_diff_headers_and_only_changed():
    out = render_diff(make_run(), width=40)
    assert "A: a.txt on fake:x" in out
    assert "== same  A: pass  B: fail" in out
    assert "== changed" in out
    filtered = render_diff(make_run(), width=40, only_changed=True)
    assert "== same" not in filtered and "== changed" in filtered
    identical = make_run(cases=[{"id": "x", "a": "1", "b": "1"}])
    assert "no cases with differing outputs" in render_diff(identical, 40, only_changed=True)


def test_load_run_latest_and_errors(tmp_path):
    save_run(make_run("20260101-000000-aaaa"), tmp_path)
    save_run(make_run("20260102-000000-aaaa"), tmp_path)
    assert load_run("latest", tmp_path)["run_id"] == "20260102-000000-aaaa"
    with pytest.raises(RunError, match="no run 'nope'"):
        load_run("nope", tmp_path)
    with pytest.raises(RunError, match="no runs"):
        load_run("latest", tmp_path / "empty")
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    with pytest.raises(RunError, match="cannot parse"):
        load_run("bad", tmp_path)


def test_load_run_scores_runs_saved_before_scoring(tmp_path):
    run = make_run()
    for c in run["cases"]:
        del c["score"]
    (tmp_path / "old.json").write_text(json.dumps(run), encoding="utf-8")
    cases = load_run("old", tmp_path)["cases"]
    assert [c["score"] for c in cases] == [{"a": "pass", "b": "pass"}, {"a": "pass", "b": "fail"}]


def test_cli_diff(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("COLUMNS", "40")
    save_run(make_run(), tmp_path / ".prompt-diff" / "runs")
    result = CliRunner().invoke(app, ["diff", "latest", "--only-changed"])
    assert result.exit_code == 0, result.output
    assert "Paris              | Lyon" in result.output
    assert "== same" not in result.output
    missing = CliRunner().invoke(app, ["diff", "nope"])
    assert missing.exit_code == 1
    assert "error: no run 'nope'" in missing.output
