# vlm-eval TODO

## Proposed investigations

These are proposed investigations. There is no scheduled release date. No paid
calls are needed.

- [ ] **Can someone reproduce the offline examples from a fresh install?**
  An [AI agent reported a matching replay on Debian](https://github.com/piskooooo/vlm-eval/issues/1#issuecomment-7737832882)
  and flagged a version mismatch in the instructions. Try the one-command
  check on your platform and share your version and counts in that issue.
- [ ] **Which image tasks need better test coverage?** [Field Cards](../examples/fieldcards/README.md)
  covers six synthetic tasks. One suggestion from issue #1 is a payment
  reference with leading zeros next to a distracting order number. Can a
  model preserve the reference exactly while also reading the amount?
- [ ] **Which settings change a score?** The published systems differ in provider,
  sampling and output constraints. A useful next comparison would hold all
  but one setting fixed. Ollama currently has mock coverage only.

## Release follow-up

- [ ] Review package-name availability before any package-index publication.
  The planned PyPI distribution name is `fcf-vlm-eval`. Until a package release
  is announced, use the [GitHub installation instructions](../README.md#install).

## Completed or canceled

Record outcomes here as work closes. See the [release checklist](release-checklist.md)
for procedures and historical release evidence.
