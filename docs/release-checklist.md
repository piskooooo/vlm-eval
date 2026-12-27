# GitHub releases and verification

## Tagged releases

[Version 0.6.0](https://github.com/piskooooo/vlm-eval/releases/tag/v0.6.0)
points to [`d91f6c9`](https://github.com/piskooooo/vlm-eval/commit/d91f6c916e04e70cb79367d8a1a2b39f2801f6a4).
Its [offline checks](https://github.com/piskooooo/vlm-eval/actions/runs/49052809867)
passed on Ubuntu with Python 3.11 and 3.13. See the [changelog](../CHANGELOG.md)
for versions 0.2.0 through 0.6.0 and the [Field Cards guide](fieldcards.md)
for a replay from saved reports.

## Before each release

- Build from a clean source snapshot. Match the package version, runtime
  version, changelog and tag. Inspect the wheel and source archive contents.
- Install the wheel in a clean environment. Run the offline tests from the
  extracted source archive and verify the six Field Cards comparisons.
- Keep private images, credentials, local reports and raw provider responses
  out of both archives. Review the exact changes and check CI on the release commit.
- Publish the wheel, source distribution and checksums together. Verify the
  downloaded files against the original hashes and the tag against the commit.

## October 2026 source releases

The public repository is [piskooooo/vlm-eval](https://github.com/piskooooo/vlm-eval).
Both initial updates were verified on `main` at publication.

- [Initial release — 7b8e529](https://github.com/piskooooo/vlm-eval/commit/7b8e52907c1b432a0587b42aa0d138b480677852): MIT license, example images,
  local providers and the documented three-image Gemma 4 / llama.cpp result.
- [OpenAI provider — 3a8ad31](https://github.com/piskooooo/vlm-eval/commit/3a8ad3186472791969d85ec21df499064b27159e): Responses API adapter, 28 passing
  tests, explicitly mock-tested only at publication. A later authorized live run
  is recorded [separately](openai-live-evaluation-2026-10-30.md).

### Checks at the October release

- [x] Owner approved MIT licensing and code redistribution.
- [x] LICENSE and MIT package metadata included.
- [x] Three original procedural PNGs include MIT terms, provenance and hashes.
- [x] One authorized local-model evaluation completed; both fields scored 3/3.
- [x] Live claims limited to pinned model configurations on the three-image smoke dataset.
- [x] Installation and tests verified on Python 3.11.16, macOS arm64, including
      a clean environment; source archives and wheels built successfully.
- [x] Secret/private-information checks covered publication files, expanded
      packages and new Git history; public/noreply author metadata checked.
- [x] Fresh independent reviews passed for the exact implementation trees.
- [x] Clean initial commit created without source-application history.
- [x] Owner approved public repository creation and both pushes.
- [x] Public remote configured, commits pushed, remote identities verified.

## Follow-up

- [x] Test other Python versions on Ubuntu in the offline workflow.
- [ ] Review package-name availability before any package-index publication.
- [x] Publish versioned GitHub releases.
- [x] One separately authorized OpenAI live run completed and was documented.
      The owner authorized publication of this evidence; additional paid runs are not authorized.
