"""A/B runner: render both variants for every case, complete them, and save the run."""

import json
import secrets
from datetime import datetime
from functools import partial
from pathlib import Path

from prompt_diff.cache import cached_complete
from prompt_diff.judge import DEFAULT_CRITERIA, judge
from prompt_diff.prompts import load_prompt, render
from prompt_diff.providers import Provider, get_provider, parse_model
from prompt_diff.scoring import score, totals
from prompt_diff.testset import load_testset

RUNS_DIR = Path(".prompt-diff/runs")


class RunError(ValueError):
    """Raised when a saved run cannot be found or read."""


def run_ab(
    testset: Path,
    variants: dict[str, dict[str, str]],
    use_cache: bool = True,
    judge_model: str | None = None,
    judge_all: bool = False,
) -> dict:
    """Run variants `a` and `b` over a test set; each is `{"prompt": path, "model": spec}`.

    Everything is loaded, resolved, and rendered before the first model call, so a bad prompt
    path, provider name, or missing variable fails fast without spending any API calls.

    With `judge_model`, cases that have `expect.judge` criteria (every case if `judge_all`)
    also get a `judge` verdict comparing A and B.
    """

    def complete(provider: Provider, provider_name: str, model: str, prompt: str) -> str:
        if use_cache:
            return cached_complete(provider, provider_name, model, prompt, {})
        return provider.complete(prompt, model, {})

    cases = load_testset(testset)
    if judge_model:
        judge_provider_name, judge_name = parse_model(judge_model)
        judge_provider = get_provider(judge_provider_name)
        ask_judge = partial(complete, judge_provider, judge_provider_name, judge_name)
    resolved = {}
    for name, v in variants.items():
        provider_name, model = parse_model(v["model"])
        template = load_prompt(Path(v["prompt"]))
        resolved[name] = (template, get_provider(provider_name), provider_name, model)

    rendered = [
        (case, {name: render(r[0], case) for name, r in resolved.items()}) for case in cases
    ]

    results = []
    for case, prompts in rendered:
        row = {"id": case.id, "vars": case.vars, "expect": case.expect}
        for name, (_, provider, provider_name, model) in resolved.items():
            row[name] = complete(provider, provider_name, model, prompts[name])
        row["score"] = {name: score(row[name], case.expect) for name in resolved}
        if judge_model and (judge_all or "judge" in case.expect):
            criteria = case.expect.get("judge", DEFAULT_CRITERIA)
            row["judge"] = judge(ask_judge, case.id, criteria, case.vars, row["a"], row["b"])
        results.append(row)

    now = datetime.now()
    return {
        "run_id": f"{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}",
        "created": now.isoformat(timespec="seconds"),
        "testset": str(testset),
        "variants": variants,
        "judge_model": judge_model,
        "cases": results,
        "totals": {name: totals(results, name) for name in resolved},
    }


def save_run(run: dict, runs_dir: Path = RUNS_DIR) -> Path:
    """Write the run to `<runs_dir>/<run_id>.json` and return the path."""
    runs_dir.mkdir(parents=True, exist_ok=True)
    path = runs_dir / f"{run['run_id']}.json"
    path.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def load_run(run_id: str, runs_dir: Path = RUNS_DIR) -> dict:
    """Load a saved run by id; `latest` picks the newest. Unscored (v0.1) runs are scored here."""
    if run_id == "latest":
        paths = sorted(runs_dir.glob("*.json"))  # run ids start with a timestamp
        if not paths:
            raise RunError(f"no runs in {runs_dir}")
        path = paths[-1]
    else:
        path = runs_dir / f"{run_id}.json"
    try:
        run = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise RunError(f"no run {run_id!r} in {runs_dir}") from e
    except ValueError as e:
        raise RunError(f"cannot parse {path}: {e}") from e
    for case in run["cases"]:
        case.setdefault("score", {v: score(case[v], case.get("expect", {})) for v in ("a", "b")})
    return run


def describe(variant: dict[str, str]) -> str:
    """One-line label for a variant, e.g. `a.txt on openai:gpt-4o-mini`."""
    return f"{variant['prompt']} on {variant['model']}"
