<div align="center">

# prompt-diff

**A/B compare prompts or models on a YAML test set, from your terminal.**

[![CI](https://github.com/Junaidjameel773/prompt-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/Junaidjameel773/prompt-diff/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-active%20development-orange.svg)](#roadmap)

</div>

---

Changing a prompt or switching models is easy. Knowing whether the change made things better is
harder. `prompt-diff` runs two variants (prompt A vs prompt B, or model X vs model Y) over the same
YAML test set, caches every output so reruns cost nothing, shows the answers side by side, scores
them with simple checks, and writes a markdown report you can paste into a PR.

## Features

| Feature | Description | Status |
| --- | --- | --- |
| Test set validation | `prompt-diff validate` checks a YAML test set for structure and duplicate ids | Available |
| YAML test sets | Cases with template `vars` and `expect` checks | Available |
| Prompt templates | Fill `{placeholders}` in prompt files from case vars (`{{` / `}}` for literal braces) | Available |
| Model providers | `openai:<model>` and `fake:<model>` (offline, echoes the prompt) | Available |
| Anthropic provider | `anthropic:<model>` via the Messages API (`temperature=0`, `max_tokens=1024` by default) | Available |
| Output cache | Disk cache keyed by provider, model, prompt, and params; `prompt-diff cache clear` empties it | Available |
| A/B runner | Run two prompts or two models over every case; results saved to `.prompt-diff/runs/<run_id>.json` | Available |
| Side-by-side diff | Terminal view of both outputs with highlighted differences (color on a TTY, `sdiff`-style `\|` `<` `>` markers always) | Available |
| Exact and regex scoring | `expect.exact` (whitespace-stripped; `ignore_case: true` optional) and `expect.regex` (`re.search`); cases without checks are `unscored` | Available |
| LLM-judge scoring | Optional: a model picks `A`, `B`, or `tie` per case (`expect.judge` criteria, or `run --judge` for every case) | Available |
| CI gate | `run --fail-on-regression` exits 1 when B's pass rate is lower than A's | Available |
| Markdown report | Pass rate and wins / losses / ties per variant, then both outputs per case | Available |

## Architecture

```mermaid
flowchart LR
    Y[tests.yaml] --> L[Test set loader]
    P[prompt A / prompt B] --> R[A/B runner]
    L --> R
    R --> C{Output cache}
    C -- miss --> M[Model provider<br/>OpenAI / Anthropic / fake]
    M --> C
    C -- hit --> S[Scorers<br/>exact / regex / LLM judge]
    S --> D[Side-by-side diff<br/>terminal]
    S --> MD[Markdown report]
```

## Quick start

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Junaidjameel773/prompt-diff.git
cd prompt-diff
uv sync
uv run prompt-diff validate examples/basic.yaml
# ok: 2 cases in examples/basic.yaml
```

A test set looks like this:

```yaml
cases:
  - id: capital-france
    vars:
      question: What is the capital of France? Answer with one word.
    expect:
      exact: Paris        # whitespace-stripped; add `ignore_case: true` if needed
  - id: year-format
    vars:
      question: In what year did Apollo 11 land on the Moon?
    expect:
      regex: "1969"       # passes when re.search finds a match
```

Cases without `exact` or `regex` are reported as `unscored`, not failed.

For answers those checks cannot cover, add `judge: "<criteria>"` under `expect` and set a judge
model with `--judge-model` or `PROMPT_DIFF_JUDGE_MODEL`. Verdicts are listed separately and do not
change the pass rate. The order in which the judge sees A and B is shuffled per case with a fixed
seed. A reply that is not `A`, `B`, or `tie` is recorded as `invalid`. Without a judge model, these
checks are skipped with a warning.

## Configuration

Set these in your environment (see `.env.example`). Only the key for the provider you use is
needed; the `fake` provider needs none.

| Variable | Description | Default |
| --- | --- | --- |
| `OPENAI_API_KEY` | API key for OpenAI models | unset |
| `ANTHROPIC_API_KEY` | API key for Anthropic models (`anthropic:<model>`) | unset |
| `PROMPT_DIFF_CACHE_DIR` | Directory for cached model outputs | `.prompt-diff/cache` |
| `PROMPT_DIFF_JUDGE_MODEL` | `provider:model` used for LLM-judge scoring | unset |

## Usage

| Command | Description | Status |
| --- | --- | --- |
| `prompt-diff version` | Print the installed version | Available |
| `prompt-diff validate PATH` | Validate a YAML test set; exit code 2 on error | Available |
| `prompt-diff run TESTS --a PROMPT_A --b PROMPT_B --model M` | Run both prompts over the test set (`--no-cache` to skip the cache) | Available |
| `prompt-diff run TESTS --prompt P --model-a X --model-b Y` | Compare two models on one prompt; models are `provider:model` | Available |
| `prompt-diff run ... --judge --judge-model M` | LLM-judge every case; without `--judge`, only cases with `expect.judge` | Available |
| `prompt-diff run ... --fail-on-regression --max-drop 0.05` | Exit 1 if B's pass rate is lower than A's; `--max-drop` (0 to 1) tolerates a drop | Available |
| `prompt-diff diff RUN_ID` | Side-by-side view of a saved run with A/B pass/fail per case; `RUN_ID` can be `latest`; `--only-changed` hides identical outputs | Available |
| `prompt-diff report RUN_ID -o report.md` | Write a markdown report (stdout without `-o`); `RUN_ID` can be `latest` | Available |
| `prompt-diff cache clear` | Delete cached outputs and print how many were removed | Available |

### Exit codes

| Code | Meaning |
| --- | --- |
| 0 | OK |
| 1 | Regression: B's pass rate dropped by more than `--max-drop` (only with `--fail-on-regression`) |
| 2 | Usage or config error: bad flags, unreadable files, failed model calls, or no scored cases to gate on |

To gate a prompt change in CI, with A as the current prompt and B as the new one:

```bash
prompt-diff run tests.yaml --a current.txt --b new.txt --model openai:gpt-4o-mini \
  --fail-on-regression --max-drop 0.05
```

## Development

```bash
uv sync                    # install dependencies
uv run pytest              # run tests
uv run ruff check .        # lint
uv run ruff format .       # format
uv run ruff format --check .
```

`tests/golden/` holds the exact expected output of `report` and `diff`. After an intended output
change, regenerate it and review the result with `git diff`:

```bash
UPDATE_GOLDEN=1 uv run pytest tests/test_golden.py
```

### Releasing

The version lives only in `pyproject.toml`. `.github/workflows/release.yml` runs lint and tests,
builds, and publishes with [trusted publishing](https://docs.pypi.org/trusted-publishers/), so no
API token is stored.

1. One-time setup: on PyPI and on TestPyPI, add a trusted publisher for this repository with
   workflow `release.yml` and environment `pypi` (PyPI) or `testpypi` (TestPyPI).
2. Bump the version with `uv version X.Y.Z` and merge it.
3. Optional test release: run the Release workflow by hand (`gh workflow run release.yml`). It
   publishes to TestPyPI.
4. Push the tag `vX.Y.Z`, or create a GitHub release with it. It publishes to PyPI, and fails if the
   tag does not match the version.

## Roadmap

**v0.1 - Core pipeline**
Test set schema, prompt templates, provider interface with fake and OpenAI providers, output
cache, A/B runner.

**v0.2 - Compare and score**
Exact and regex scorers, side-by-side terminal diff, markdown report, Anthropic provider.

**v0.3 - Ship-ready**
Optional LLM-judge scorer, config file, end-to-end tests, docs and examples, PyPI release.

See [milestones](https://github.com/Junaidjameel773/prompt-diff/milestones) for the issue breakdown.

## License

[MIT](LICENSE) (c) 2026 Junaid Jameel
