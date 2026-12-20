"""Load prompt files and fill their {placeholders} from case vars."""

from pathlib import Path

from prompt_diff.testset import Case


class PromptError(ValueError):
    """Raised when a prompt file cannot be read or rendered."""


def load_prompt(path: Path) -> str:
    """Read a prompt template file."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as e:
        raise PromptError(f"cannot read prompt {path}: {e}") from e


def render(template: str, case: Case) -> str:
    """Fill `{name}` placeholders from `case.vars`. Use `{{` / `}}` for literal braces."""
    try:
        return template.format_map(case.vars)
    except KeyError as e:
        raise PromptError(f"case {case.id!r}: missing variable {e.args[0]!r}") from e
    except (IndexError, ValueError) as e:
        raise PromptError(f"case {case.id!r}: bad template: {e}") from e
