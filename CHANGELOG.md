# Changelog

## Unreleased

- Verify [all six Field Cards comparisons](docs/fieldcards.md) in one offline
  command. The test suite checks per-card results and counts on every run.
- Clarify which source version to use for each example in
  [issue #1](https://github.com/piskooooo/vlm-eval/issues/1).

## 0.6.0 — 2026-12-12

- Replay six [Field Cards comparisons](docs/fieldcards.md) from sanitized reports offline.

- Add Nous Portal vision requests with a dedicated key, mandatory request
  limit, strict JSON output validation and token accounting for offline estimates.

## 0.5.0 — 2026-12-12

- Report serial client latency percentiles, throughput and token totals. Recompute
  them offline for saved runs with `stats`.
- Estimate token costs offline with optional dated, model-specific USD rates.
- Export paired comparisons as field CSV, item CSV or Markdown alongside the
  existing default JSON format.

## 0.4.0 — 2026-12-12

- Record optional model and projector hashes, quantization, hardware and inference
  settings with `run --metadata`. Check the file offline with `validate --metadata`.
- Compare configurations under one model name and prompt. Prompt comparisons
  require matching declarations. Existing v1 runs remain readable.

## 0.3.0 — 2026-12-12

- Compare saved model or prompt runs offline with paired per-field outcomes,
  accuracy changes, request failures and evidence checks.
- Try both modes with synthetic responses in `examples/paired.py`.

## 0.2.0 — 2026-12-12

- Added offline rescoring of saved v1 predictions against corrected annotations.
  The CLI checks dataset, prompt, fields and ordered images before writing.
- Added an offline example using the published shapes run and an installed-package
  test workflow for Python 3.11 and 3.13.

The original run format, scoring rules, provider requests and MIT license are unchanged.
