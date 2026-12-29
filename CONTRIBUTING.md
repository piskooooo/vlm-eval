# Contributing to vlm-eval

A useful first contribution is a reproducible case where an answer gets an
unexpected score. You can also [report a bug or propose a change](https://github.com/piskooooo/vlm-eval/issues/new/choose)
without writing code. See [docs/TODO.md](docs/TODO.md) for open questions.

## Run the offline checks

Fork the repository and clone your fork. From its root on macOS or Linux
with Python 3.11 or newer, run the following in a fresh checkout.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/vlm-eval rescore examples/shapes/dataset.json docs/reports/shapes-openai-2026-10-30.json --out runs/replay.json
```

You can also check the saved Field Cards results from the root of the
current checkout without installing the CLI, calling a model or writing files.

```sh
PYTHONPATH=src python3 -B examples/replay_fieldcards.py
```

Expect three gains, six regressions and two skipped fields.
[Issue #1](https://github.com/piskooooo/vlm-eval/issues/1)
welcomes reproduction reports. Include your Git tag or commit, OS, Python
version and any differences in the counts. Share only the summary.

Reinstall with `.venv/bin/python -m pip install .` after source changes.
Choose a fresh output filename on repeat. Expect three passes for color
and three for shape. The build may download setuptools. The tests use
fixtures and loopback HTTP and require no model, account or paid API access.

## Propose a change

1. Start a branch from current main. For scoring or report format changes,
   describe the compatibility impact in an issue before substantial work.
2. Add a small test that reproduces the problem. Check the failure first,
   make the change and rerun the tests. Use synthetic provider responses.
3. Explain the expected and observed results in the pull request. Include
   your Python version, test command and any limitations. Update the usage
   example if behavior changes.

Keep changes focused. Preserve the standard-library runtime and distinguish
missing values, explicit nulls and unknown labels in scoring examples.

## Sharing evidence

Use synthetic cases whenever possible. For new images include their source,
redistribution terms and how labels were determined. Label simulated results
clearly. Never attach keys, private images, service addresses or unreviewed
reports. Reports can contain prompts, model output, identifiers and labels.
For sensitive findings follow the [security policy](SECURITY.md).
