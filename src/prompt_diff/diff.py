"""Side-by-side terminal view of a saved run."""

import difflib
import textwrap

import typer

from prompt_diff.runner import describe


def _wrap(line: str, width: int) -> list[str]:
    return textwrap.wrap(line.expandtabs(), width) or [""]


def side_by_side(a: str, b: str, width: int, color: bool = False) -> list[str]:
    """Lay out `a` and `b` in two columns, marking lines like `sdiff`.

    Middle marker: blank = same, `|` = changed, `<` = only in A, `>` = only in B.
    With `color`, changed text in A is red and in B green.
    """
    col = max((width - 3) // 2, 10)
    a_lines, b_lines = a.splitlines() or [""], b.splitlines() or [""]
    rows = []
    matcher = difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        lefts, rights = a_lines[i1:i2], b_lines[j1:j2]
        for k in range(max(len(lefts), len(rights))):
            left = _wrap(lefts[k], col) if k < len(lefts) else []
            right = _wrap(rights[k], col) if k < len(rights) else []
            mark = "<" if not right else ">" if not left else " " if tag == "equal" else "|"
            for n in range(max(len(left), len(right))):
                lt = (left[n] if n < len(left) else "").ljust(col)
                rt = right[n] if n < len(right) else ""
                if color and tag != "equal":
                    lt, rt = typer.style(lt, fg="red"), typer.style(rt, fg="green")
                rows.append(f"{lt} {mark} {rt}".rstrip())
    return rows


def render_diff(run: dict, width: int, color: bool = False, only_changed: bool = False) -> str:
    """Whole-run view: header with both variants, then each case side by side."""
    variants = run["variants"]
    out = [
        f"run {run['run_id']} ({run['testset']})",
        f"A: {describe(variants['a'])}",
        f"B: {describe(variants['b'])}",
    ]
    cases = [c for c in run["cases"] if not only_changed or c["a"] != c["b"]]
    if not cases:
        out += ["", "no cases with differing outputs"]
    for case in cases:
        header = f"== {case['id']}  A: {case['score']['a']}  B: {case['score']['b']}"
        if "judge" in case:
            header += f"  judge: {case['judge']}"
        out += ["", typer.style(header, bold=True) if color else header]
        out += side_by_side(case["a"], case["b"], width, color)
    return "\n".join(out)
