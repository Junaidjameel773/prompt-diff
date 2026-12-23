"""Deterministic scorers driven by a case's `expect` block."""

import re
from typing import Any

PASS, FAIL, UNSCORED = "pass", "fail", "unscored"


def score(output: str, expect: dict[str, Any]) -> str:
    """Return `pass`, `fail`, or `unscored` (no `exact` / `regex` check in `expect`).

    `exact` compares after stripping whitespace (`ignore_case: true` makes it
    case-insensitive); `regex` passes when `re.search` finds a match. With both, both must pass.
    """
    checks = []
    if "exact" in expect:
        want, got = str(expect["exact"]).strip(), output.strip()
        if expect.get("ignore_case"):
            want, got = want.casefold(), got.casefold()
        checks.append(got == want)
    if "regex" in expect:
        checks.append(re.search(str(expect["regex"]), output) is not None)
    if not checks:
        return UNSCORED
    return PASS if all(checks) else FAIL


def pass_rate(counts: dict[str, int]) -> float | None:
    """Share of scored cases that passed, or None when nothing was scored."""
    scored = counts[PASS] + counts[FAIL]
    return counts[PASS] / scored if scored else None


def totals(cases: list[dict], variant: str) -> dict[str, int]:
    """Count pass / fail / unscored for one variant over scored run cases."""
    counts = {PASS: 0, FAIL: 0, UNSCORED: 0}
    for case in cases:
        counts[case["score"][variant]] += 1
    return counts
