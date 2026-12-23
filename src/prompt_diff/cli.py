"""Command-line interface."""

import shutil
import sys
from pathlib import Path
from typing import Annotated

import typer

from prompt_diff import __version__
from prompt_diff.cache import cache_dir, clear_cache
from prompt_diff.diff import render_diff
from prompt_diff.judge import judge_summary
from prompt_diff.prompts import PromptError
from prompt_diff.providers import ProviderError
from prompt_diff.report import render_report
from prompt_diff.runner import RunError, load_run, run_ab, save_run
from prompt_diff.scoring import pass_rate
from prompt_diff.testset import TestSetError, load_testset

app = typer.Typer(help="A/B compare prompts or models on a YAML test set.", no_args_is_help=True)
cache_app = typer.Typer(help="Manage cached model outputs.", no_args_is_help=True)
app.add_typer(cache_app, name="cache")

EXIT_REGRESSION, EXIT_ERROR = 1, 2


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(__version__)


@app.command()
def validate(path: Annotated[Path, typer.Argument(help="Path to a YAML test set.")]) -> None:
    """Check that a test set file is well-formed."""
    try:
        cases = load_testset(path)
    except TestSetError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(EXIT_ERROR) from e
    typer.echo(f"ok: {len(cases)} cases in {path}")


USAGE = (
    "use either --a A --b B --model M (compare prompts) "
    "or --prompt P --model-a X --model-b Y (compare models)"
)


@app.command()
def run(
    tests: Annotated[Path, typer.Argument(help="Path to a YAML test set.")],
    a: Annotated[str | None, typer.Option("--a", help="Prompt file for variant A.")] = None,
    b: Annotated[str | None, typer.Option("--b", help="Prompt file for variant B.")] = None,
    model: Annotated[str | None, typer.Option(help="provider:model for both prompts.")] = None,
    prompt: Annotated[str | None, typer.Option(help="Prompt file for both models.")] = None,
    model_a: Annotated[str | None, typer.Option(help="provider:model for variant A.")] = None,
    model_b: Annotated[str | None, typer.Option(help="provider:model for variant B.")] = None,
    no_cache: Annotated[bool, typer.Option("--no-cache", help="Skip the output cache.")] = False,
    judge: Annotated[
        bool, typer.Option("--judge", help="LLM-judge every case, not only `expect.judge` ones.")
    ] = False,
    judge_model: Annotated[
        str | None,
        typer.Option(envvar="PROMPT_DIFF_JUDGE_MODEL", help="provider:model for the LLM judge."),
    ] = None,
    fail_on_regression: Annotated[
        bool,
        typer.Option("--fail-on-regression", help="Exit 1 if B's pass rate is lower than A's."),
    ] = False,
    max_drop: Annotated[
        float | None,
        typer.Option(min=0, max=1, help="Tolerated pass-rate drop, e.g. 0.05 for 5 points."),
    ] = None,
) -> None:
    """Run two variants (two prompts or two models) over every case and save the results."""
    if max_drop is not None and not fail_on_regression:
        typer.echo("error: --max-drop needs --fail-on-regression", err=True)
        raise typer.Exit(EXIT_ERROR)
    if a and b and model and not (prompt or model_a or model_b):
        variants = {"a": {"prompt": a, "model": model}, "b": {"prompt": b, "model": model}}
    elif prompt and model_a and model_b and not (a or b or model):
        variants = {
            "a": {"prompt": prompt, "model": model_a},
            "b": {"prompt": prompt, "model": model_b},
        }
    else:
        typer.echo(f"error: {USAGE}", err=True)
        raise typer.Exit(EXIT_ERROR)
    try:
        result = run_ab(
            tests, variants, use_cache=not no_cache, judge_model=judge_model, judge_all=judge
        )
        path = save_run(result)
    except (TestSetError, PromptError, ProviderError, OSError) as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(EXIT_ERROR) from e
    differ = sum(c["a"] != c["b"] for c in result["cases"])
    typer.echo(f"run {result['run_id']}: {len(result['cases'])} cases, {differ} differ")
    for name, t in result["totals"].items():
        typer.echo(f"{name.upper()}: {t['pass']} pass, {t['fail']} fail, {t['unscored']} unscored")
    if verdicts := judge_summary(result["cases"]):
        typer.echo(f"judge: {verdicts}")
    if not judge_model and (judge or any("judge" in c["expect"] for c in result["cases"])):
        typer.echo(
            "warning: judge checks skipped, set PROMPT_DIFF_JUDGE_MODEL or --judge-model", err=True
        )
    typer.echo(f"saved {path}")
    if fail_on_regression:
        _check_regression(result["totals"], max_drop or 0)


def _check_regression(totals: dict[str, dict[str, int]], max_drop: float) -> None:
    """Exit 1 if B's pass rate is more than `max_drop` below A's."""
    rate_a, rate_b = pass_rate(totals["a"]), pass_rate(totals["b"])
    if rate_a is None or rate_b is None:
        typer.echo("error: --fail-on-regression needs cases with exact or regex checks", err=True)
        raise typer.Exit(EXIT_ERROR)
    if rate_a - rate_b > max_drop + 1e-9:  # tolerance for float error, e.g. 1 - 0.95 > 0.05
        typer.echo(
            f"regression: pass rate fell from {rate_a:.1%} to {rate_b:.1%} "
            f"(allowed drop {max_drop:.1%})",
            err=True,
        )
        raise typer.Exit(EXIT_REGRESSION)


@app.command()
def diff(
    run_id: Annotated[str, typer.Argument(help="Run id, or `latest` for the newest run.")],
    only_changed: Annotated[
        bool, typer.Option("--only-changed", help="Hide cases where A and B are identical.")
    ] = False,
) -> None:
    """Show outputs A and B side by side for every case of a saved run."""
    try:
        run = load_run(run_id)
    except RunError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(EXIT_ERROR) from e
    width = shutil.get_terminal_size().columns
    typer.echo(render_diff(run, width, color=sys.stdout.isatty(), only_changed=only_changed))


@app.command()
def report(
    run_id: Annotated[str, typer.Argument(help="Run id, or `latest` for the newest run.")],
    output: Annotated[
        Path | None, typer.Option("-o", "--output", help="Write to this file instead of stdout.")
    ] = None,
) -> None:
    """Write a markdown report of a saved run."""
    try:
        markdown = render_report(load_run(run_id))
        if output:
            output.write_text(markdown, encoding="utf-8")
    except (RunError, OSError) as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(EXIT_ERROR) from e
    typer.echo(f"wrote {output}" if output else markdown.rstrip("\n"))


@cache_app.command("clear")
def cache_clear() -> None:
    """Delete all cached outputs."""
    directory = cache_dir()
    typer.echo(f"removed {clear_cache(directory)} cached entries from {directory}")


if __name__ == "__main__":
    app()
