# Changelog

## v0.3.0 - 2026-12-28

- Optional LLM judge: `expect.judge` criteria per case, or `run --judge` for every case
- `run --fail-on-regression` and `--max-drop` for CI; usage and config errors now exit with code 2
- Release workflow that publishes to PyPI with trusted publishing, as `prompt-diff-kit` (the
  `prompt-diff` name is too similar to an existing PyPI project); the command stays `prompt-diff`
- Docs: offline quick start, test set format reference, and a support-reply example with a sample
  report

## v0.2.0 - 2026-12-23

- `exact` and `regex` scoring with pass / fail / unscored totals
- `diff` command: side-by-side terminal view, with `--only-changed`
- `report` command: markdown report with pass rates and wins / losses / ties
- Anthropic provider

## v0.1.0 - 2026-12-21

- `validate` command and YAML test sets
- Prompt templates filled from case `vars`
- `run` command: compare two prompts or two models, with results saved as JSON
- OpenAI provider and an offline `fake` provider
- Output cache and `cache clear`
