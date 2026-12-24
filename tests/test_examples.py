"""The README quick start and test set format must keep working as documented."""

import re
import shutil
from pathlib import Path

from typer.testing import CliRunner

from prompt_diff.cli import app
from prompt_diff.testset import load_testset

ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def mask_run(text):
    """Replace the run id and date, which change on every run."""
    text = re.sub(r"\d{8}-\d{6}-[0-9a-f]{4}", "RUN_ID", text)
    return re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", "DATE", text)


def test_quick_start_flow_matches_readme_and_sample_report(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROMPT_DIFF_CACHE_DIR", raising=False)
    monkeypatch.delenv("PROMPT_DIFF_JUDGE_MODEL", raising=False)

    prompts = ["--a", "examples/support-a.txt", "--b", "examples/support-b.txt"]
    output = invoke("run", "examples/support.yaml", *prompts, "--model", "fake:echo")
    readme = mask_run((ROOT / "README.md").read_text(encoding="utf-8"))
    for line in mask_run(output).splitlines():
        assert f"# {line}\n" in readme

    assert "== ticket-number  A: fail  B: pass" in invoke("diff", "latest")
    invoke("report", "latest", "-o", "report.md")
    sample = Path("examples/sample-report.md").read_text(encoding="utf-8")
    assert mask_run(Path("report.md").read_text(encoding="utf-8")) == mask_run(sample)


def test_readme_test_set_is_valid(tmp_path):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    [block] = re.findall(r"```yaml\n(.*?)```", readme, re.DOTALL)
    path = tmp_path / "readme.yaml"
    path.write_text(block, encoding="utf-8")
    keys = {key for case in load_testset(path) for key in case.expect}
    assert keys == {"exact", "ignore_case", "regex", "judge"}
