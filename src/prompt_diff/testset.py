"""Load and validate YAML test sets."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


class TestSetError(ValueError):
    """Raised when a test set file is missing or malformed."""

    __test__ = False  # not a pytest class


@dataclass
class Case:
    id: str
    vars: dict[str, Any] = field(default_factory=dict)
    expect: dict[str, Any] = field(default_factory=dict)


def load_testset(path: Path) -> list[Case]:
    """Parse a YAML test set into cases. Raises TestSetError on any problem."""
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        raise TestSetError(f"cannot read {path}: {e}") from e
    except yaml.YAMLError as e:
        raise TestSetError(f"invalid YAML in {path}: {e}") from e

    if not isinstance(data, dict) or not isinstance(data.get("cases"), list) or not data["cases"]:
        raise TestSetError("test set must have a non-empty 'cases' list")

    cases: list[Case] = []
    seen: set[str] = set()
    for i, raw in enumerate(data["cases"]):
        if not isinstance(raw, dict):
            raise TestSetError(f"case #{i + 1} must be a mapping")
        case_id = raw.get("id")
        if not isinstance(case_id, str) or not case_id:
            raise TestSetError(f"case #{i + 1} needs a non-empty string 'id'")
        if case_id in seen:
            raise TestSetError(f"duplicate case id: {case_id}")
        seen.add(case_id)
        for key in ("vars", "expect"):
            if not isinstance(raw.get(key, {}), dict):
                raise TestSetError(f"case {case_id!r}: '{key}' must be a mapping")
        if "regex" in raw.get("expect", {}):
            try:
                re.compile(str(raw["expect"]["regex"]))
            except re.error as e:
                raise TestSetError(f"case {case_id!r}: invalid regex: {e}") from e
        if "judge" in raw.get("expect", {}):
            criteria = raw["expect"]["judge"]
            if not isinstance(criteria, str) or not criteria.strip():
                raise TestSetError(f"case {case_id!r}: 'judge' must be a non-empty string")
        cases.append(Case(id=case_id, vars=raw.get("vars", {}), expect=raw.get("expect", {})))
    return cases
