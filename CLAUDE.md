# CLAUDE.md

Guidance for AI coding assistants working in this repository.

## Project

`prompt-diff`: Python 3.11+ CLI (Typer) to A/B compare prompts or models on a YAML test set.
Source in `src/prompt_diff/`, tests in `tests/`, managed with uv.

## Commands

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Rules

1. Only work on public repositories owned by `Junaidjameel773`. Never read, clone, modify, or
   create issues/PRs in any private repository.
2. One issue per PR. The PR description must include `Closes #N`.
3. Tests and lint must pass (`ruff check`, `ruff format --check`, `pytest`) before opening or
   merging a PR.
4. When a feature ships, update the Features table and the Usage table in `README.md`
   (status `Planned` -> `Available`).
5. No AI attribution anywhere: no `Co-Authored-By` trailers, no "generated with" lines in
   commits, PRs, issues, or code.
6. Keep code simple: stdlib first, no new dependency without a clear need, no speculative
   abstractions.
7. Never commit `.env` or the `.claude/` folder.
