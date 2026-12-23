"""Golden-file tests: exact user-facing output of `report` and `diff`.

After an intended output change, regenerate with
`UPDATE_GOLDEN=1 uv run pytest tests/test_golden.py` and review the diff before committing.
"""

import os
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from prompt_diff.cli import app

HERE = Path(__file__).parent


@pytest.mark.parametrize(("command", "golden"), [("report", "report.md"), ("diff", "diff.txt")])
def test_output_matches_golden(command, golden, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("COLUMNS", "80")
    runs = tmp_path / ".prompt-diff" / "runs"
    runs.mkdir(parents=True)
    shutil.copy(HERE / "fixtures" / "run.json", runs / "fixture.json")
    result = CliRunner().invoke(app, [command, "fixture"])
    assert result.exit_code == 0, result.output
    path = HERE / "golden" / golden
    if os.environ.get("UPDATE_GOLDEN"):
        path.parent.mkdir(exist_ok=True)
        path.write_text(result.output, encoding="utf-8")
    assert result.output == path.read_text(encoding="utf-8")
