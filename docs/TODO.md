# vlm-eval TODO

## Proposed investigations

These are proposed investigations. There is no scheduled release date. No paid
calls are needed.

- [ ] **Which image tasks need better test coverage?** [Field Cards](../examples/fieldcards/README.md)
  covers six synthetic tasks, including leading-zero sign codes. The issue #1
  suggestion remains a distinct payment reference with leading zeros next to a
  distracting order number. Can a model preserve that reference exactly while
  also reading the amount?
- [ ] **Which settings change a score?** The published systems differ in provider,
  sampling and output constraints. The [Field Cards comparison](fieldcards.md#method)
  compares complete systems. A useful next comparison would hold all but one
  setting fixed. Ollama currently has mock coverage only.

## Release follow-up

- [ ] Review package-name availability before any package-index publication.
  The planned PyPI distribution name is `fcf-vlm-eval`. Availability remains
  unverified in this local review. The current [package metadata](../pyproject.toml)
  still names `vlm-eval`; the [GitHub installation instructions](../README.md#install)
  avoid the unrelated PyPI package with that name.

## Completed or canceled

Record outcomes here as work closes. See the [release checklist](release-checklist.md)
for procedures and historical release evidence.

- [x] **Can someone reproduce the offline examples from a fresh install?**
  An [AI agent reported a matching replay on Debian](https://github.com/piskooooo/vlm-eval/issues/1#issuecomment-7737832882)
  and flagged a version mismatch in the instructions. On macOS arm64 with
  Python 3.11.16, a clean virtual environment installed the local 0.6.0 wheel
  without an editable link. `python -I -B tests/check_installed_fieldcards.py`
  verified the imported package belongs to the installation and its Python
  files match this checkout, then replayed all six comparisons across 60 cards
  from a separate working directory. The offline suite passed 65 tests.
  No model calls were made.
