# Public roadmap

[Version 0.6.0](https://github.com/piskooooo/vlm-eval/releases/tag/v0.6.0)
added Nous Portal and six [Field Cards comparisons](docs/fieldcards.md).
The saved predictions cover 60 synthetic images. You can also rescore
revised labels, compare prompts or models, and export timing, token and
cost estimates offline.

## Next questions

- **Can someone reproduce the offline examples from a fresh install?**
  An [AI agent reported a matching replay on Debian](https://github.com/piskooooo/vlm-eval/issues/1#issuecomment-7737832882)
  and flagged a version mismatch in the instructions. Try the one-command
  check on your platform and share your version and counts in that issue.
- **Which image tasks need better test coverage?** [Field Cards](examples/fieldcards/README.md)
  covers six synthetic tasks. One suggestion from issue #1 is a payment
  reference with leading zeros next to a distracting order number. Can a
  model preserve the reference exactly while also reading the amount?
- **Which settings change a score?** The published systems differ in provider,
  sampling and output constraints. A useful next comparison would hold all
  but one setting fixed. Ollama currently has mock coverage only.

These are proposed investigations. There is no scheduled release date.
[Suggest a case](https://github.com/piskooooo/vlm-eval/issues/new/choose)
or see [how to contribute](CONTRIBUTING.md). No paid calls are needed.


## Distribution

The planned PyPI distribution name is `fcf-vlm-eval`. Until a package release
is announced here, use the [GitHub installation instructions](README.md#install).
The command remains `vlm-eval`.
