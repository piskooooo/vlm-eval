# Changelog

## Unreleased (0.3.0.dev0)

- Compare saved model or prompt runs offline with paired per-field outcomes,
  accuracy changes, request failures and evidence checks.
- Try both modes with synthetic responses in `examples/paired.py`.

## 0.2.0 — 2026-12-12

- Added offline rescoring of saved v1 predictions against corrected annotations.
  The CLI checks dataset, prompt, fields and ordered images before writing.
- Added an offline example using the published shapes run and an installed-package
  test workflow for Python 3.11 and 3.13.

The original run format, scoring rules, provider requests and MIT license are unchanged.
