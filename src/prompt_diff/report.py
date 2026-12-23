"""Markdown report for a saved run, ready to paste into a PR."""

import re

from prompt_diff.judge import judge_summary
from prompt_diff.runner import describe
from prompt_diff.scoring import FAIL, PASS, UNSCORED, pass_rate, totals


def _fence(text: str) -> str:
    """Fence `text` with more backticks than any run inside it, so model code blocks survive."""
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    body = text.rstrip("\n")
    return f"{fence}\n{body}\n{fence}"


def _rate(t: dict[str, int]) -> str:
    rate = pass_rate(t)
    return "n/a" if rate is None else f"{t[PASS]}/{t[PASS] + t[FAIL]} ({rate:.0%})"


def render_report(run: dict) -> str:
    """Header, summary table (pass rate, wins / losses / ties), then both outputs per case."""
    cases, variants = run["cases"], run["variants"]
    results = [(c["score"]["a"], c["score"]["b"]) for c in cases]
    wins_a = results.count((PASS, FAIL))
    wins_b = results.count((FAIL, PASS))
    unscored = sum(UNSCORED in r for r in results)
    ties = len(cases) - unscored - wins_a - wins_b
    lines = [
        f"# prompt-diff report: {run['run_id']}",
        "",
        f"- **Test set:** `{run['testset']}`",
        f"- **A:** `{describe(variants['a'])}`",
        f"- **B:** `{describe(variants['b'])}`",
        f"- **Date:** {run['created'].replace('T', ' ')}",
        "",
        "## Summary",
        "",
        "| Variant | Pass rate | Wins | Losses | Ties |",
        "| --- | --- | --- | --- | --- |",
        f"| A | {_rate(totals(cases, 'a'))} | {wins_a} | {wins_b} | {ties} |",
        f"| B | {_rate(totals(cases, 'b'))} | {wins_b} | {wins_a} | {ties} |",
        "",
        f"Unscored cases: {unscored} of {len(cases)}.",
    ]
    if verdicts := judge_summary(cases):
        lines += ["", f"Judge verdicts (`{run['judge_model']}`): {verdicts}."]
    lines += ["", "## Cases"]
    for case in cases:
        lines += ["", f"### {case['id']}"]
        if "judge" in case:
            lines += ["", f"**Judge:** {case['judge']}"]
        for name in ("a", "b"):
            lines += ["", f"**{name.upper()}** ({case['score'][name]})", "", _fence(case[name])]
    return "\n".join(lines) + "\n"
