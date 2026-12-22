import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.scoring import score, totals
from prompt_diff.testset import TestSetError, load_testset


@pytest.mark.parametrize(
    ("output", "expect", "want"),
    [
        ("Paris", {"exact": "Paris"}, "pass"),
        ("  Paris\n", {"exact": "Paris "}, "pass"),
        ("paris", {"exact": "Paris"}, "fail"),
        ("PARIS", {"exact": "paris", "ignore_case": True}, "pass"),
        ("Paris.", {"exact": "Paris"}, "fail"),
        ("1969", {"exact": 1969}, "pass"),
    ],
)
def test_exact(output, expect, want):
    assert score(output, expect) == want


@pytest.mark.parametrize(
    ("output", "pattern", "want"),
    [
        ("It was 1969.", r"\b1969\b", "pass"),
        ("1968", "1969", "fail"),
        ("1969\n", "^1969$", "pass"),
        ("x 1969", "^1969$", "fail"),
    ],
)
def test_regex(output, pattern, want):
    assert score(output, {"regex": pattern}) == want


def test_exact_and_regex_must_both_pass():
    assert score("Paris", {"exact": "Paris", "regex": "^P"}) == "pass"
    assert score("Paris", {"exact": "Paris", "regex": "^L"}) == "fail"


@pytest.mark.parametrize("expect", [{}, {"ignore_case": True}])
def test_no_check_is_unscored(expect):
    assert score("anything", expect) == "unscored"


def test_totals():
    cases = [{"score": {"a": s, "b": "pass"}} for s in ("pass", "fail", "unscored", "fail")]
    assert totals(cases, "a") == {"pass": 1, "fail": 2, "unscored": 1}
    assert totals(cases, "b") == {"pass": 4, "fail": 0, "unscored": 0}


def test_invalid_regex_rejected_by_loader(tmp_path):
    path = tmp_path / "t.yaml"
    path.write_text('cases:\n  - id: bad\n    expect: {regex: "(unclosed"}\n', encoding="utf-8")
    with pytest.raises(TestSetError, match="case 'bad': invalid regex"):
        load_testset(path)
    result = CliRunner().invoke(app, ["validate", str(path)])
    assert result.exit_code == 1
    assert "invalid regex" in result.output
