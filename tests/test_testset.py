import tomllib
from pathlib import Path

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.testset import TestSetError, load_testset

EXAMPLE = Path(__file__).parent.parent / "examples" / "basic.yaml"
runner = CliRunner()


def test_load_example():
    cases = load_testset(EXAMPLE)
    assert [c.id for c in cases] == ["capital-france", "year-format"]
    assert cases[0].expect == {"exact": "Paris"}


@pytest.mark.parametrize(
    "body",
    [
        "cases: []",
        "cases:\n  - vars: {}",
        "cases:\n  - id: a\n  - id: a",
        "cases:\n  - id: a\n    vars: nope",
        "cases: [",
    ],
)
def test_invalid_testsets(tmp_path, body):
    p = tmp_path / "t.yaml"
    p.write_text(body)
    with pytest.raises(TestSetError):
        load_testset(p)


def test_cli_validate_ok():
    result = runner.invoke(app, ["validate", str(EXAMPLE)])
    assert result.exit_code == 0
    assert "ok: 2 cases" in result.output


def test_cli_validate_missing_file(tmp_path):
    result = runner.invoke(app, ["validate", str(tmp_path / "nope.yaml")])
    assert result.exit_code == 2


def test_cli_version():
    pyproject = tomllib.loads((EXAMPLE.parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
    result = runner.invoke(app, ["version"])
    assert result.output.strip() == pyproject["project"]["version"]
