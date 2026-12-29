# vlm-eval TODO

## Proposed investigations

These are proposed investigations. There is no scheduled release date. No paid
calls are needed.

- [ ] **Can someone reproduce the offline examples from a fresh install?**
  An [AI agent reported a matching replay on Debian](https://github.com/piskooooo/vlm-eval/issues/1#issuecomment-7737832882)
  and flagged a version mismatch in the instructions. Commit `3e9cb69` added
  the [offline replay](fieldcards.md#replay-offline) and release-specific
  instructions. The replay needs Python 3.11+ and no installation. A fresh
  independent install on another platform remains unverified.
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
