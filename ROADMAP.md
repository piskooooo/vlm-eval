# Public roadmap

[Version 0.5.0](https://github.com/piskooooo/vlm-eval/releases/tag/v0.5.0)
supports offline rescoring, paired comparisons, inference metadata, timing
and token summaries, optional cost estimates and exports.

## Next questions

- **Can someone reproduce the offline examples from a fresh install?**
  Tell us which step was unclear, what you expected and what happened.
- **Which image tasks need better test coverage?** We plan to expand beyond
  the three shapes using redistributable examples with independently checked
  labels, including cases where an answer should be unknown or absent.
- **Which provider differences change a score?** We want to compare local
  and hosted runs on the same inputs and document the model versions,
  settings, failures and limitations. Ollama currently has mock coverage only.

These are proposed investigations. There is no scheduled release date.
[Suggest a case](https://github.com/piskooooo/vlm-eval/issues/new/choose)
or see [how to contribute](CONTRIBUTING.md). No paid calls are needed.
