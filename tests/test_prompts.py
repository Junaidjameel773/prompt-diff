import pytest

from prompt_diff.prompts import PromptError, load_prompt, render
from prompt_diff.testset import Case


def test_render_fills_vars():
    case = Case(id="c1", vars={"question": "2+2?", "n": 3})
    assert render("Q: {question} ({n})", case) == "Q: 2+2? (3)"


def test_render_missing_var_names_case_and_key():
    with pytest.raises(PromptError, match=r"'c1'.*'question'"):
        render("Q: {question}", Case(id="c1"))


def test_render_escaped_braces():
    case = Case(id="c1", vars={"x": "1"})
    assert render('{{"x": {x}}}', case) == '{"x": 1}'


def test_render_positional_placeholder_is_clear_error():
    with pytest.raises(PromptError, match="'c1'"):
        render("Q: {}", Case(id="c1"))


def test_load_prompt(tmp_path):
    p = tmp_path / "p.txt"
    p.write_text("Answer: {question}\n", encoding="utf-8")
    assert load_prompt(p) == "Answer: {question}\n"
    with pytest.raises(PromptError, match="cannot read"):
        load_prompt(tmp_path / "missing.txt")
