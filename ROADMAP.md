# Public roadmap

[Version 0.5.0](https://github.com/piskooooo/vlm-eval/releases/tag/v0.5.0)
supports offline rescoring, paired comparisons, inference metadata, timing
and token summaries, optional cost estimates and exports.

## Next questions

- **Can someone reproduce the offline examples from a fresh install?**
  Tell us which step was unclear, what you expected and what happened.
- **Which image tasks need better test coverage?** [Field Cards](examples/fieldcards/README.md)
  adds six synthetic tasks. Which failure cases are still hard to reproduce?
- **Which provider differences change a score?** We want to compare local
  and hosted runs on the same inputs and document the model versions,
  settings, failures and limitations. Ollama currently has mock coverage only.

These are proposed investigations. There is no scheduled release date.
[Suggest a case](https://github.com/piskooooo/vlm-eval/issues/new/choose)
or see [how to contribute](CONTRIBUTING.md). No paid calls are needed.


## Distribution

The planned PyPI distribution name is `fcf-vlm-eval`. Until a package release
is announced here, use the [GitHub installation instructions](README.md#install).
The command remains `vlm-eval`.
