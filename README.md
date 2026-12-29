# vlm-eval

[![Offline tests](https://github.com/piskooooo/vlm-eval/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/piskooooo/vlm-eval/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/piskooooo/vlm-eval)](https://github.com/piskooooo/vlm-eval/releases/latest)

**Compare structured answers from vision-language models, one field at a time.**
Use this Python CLI to score images with Ollama, llama.cpp, OpenAI or Nous Portal, then
compare saved runs offline. You can change labels and rescore without paying
for another inference pass.

[Replay 60 cards](#field-cards) · [Install](#install) · [Shapes demo](#try-it-offline) · [Compare runs](#compare-two-runs-offline) · [Analyze performance](#analyze-performance-offline) · [Contribute](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Security](SECURITY.md)

Project tasks are tracked in [docs/TODO.md](docs/TODO.md).

## Field Cards

Two vision models read the same ten synthetic invoices. Both got every
total right. One misread three invoice IDs. On [card 004](examples/fieldcards/004.png),
it read the `5` in `R503` as an `S`.

| Source | Invoice ID | Total |
|---|---|---|
| Printed on the invoice | `R503` | `58.00` |
| [Gemma 4 12B Q4 on llama.cpp](docs/reports/fieldcards/documents-gemma.json) | `R503` | `58.00` |
| [GPT-5.4 mini via Nous Portal](docs/reports/fieldcards/documents-nous.json) | **`RS03`** | `58.00` |

### Replay all 60 cards

Start in a fresh directory on macOS or Linux with Git and Python 3.11+.
If you have the latest `main`, run only the last line from the repository
root. If `python3` is older, use `python3.11` or newer.

```sh
git clone --depth 1 https://github.com/piskooooo/vlm-eval.git
cd vlm-eval
PYTHONPATH=src python3 -B examples/replay_fieldcards.py
```

Look for `6 comparisons matched across 60 cards.` The checkout includes
the images, labels and saved answers. You can replay them offline without
installing vlm-eval, downloading a model or using an API key. The replay
script was added after v0.6.0.

[Share your result in issue #1](https://github.com/piskooooo/vlm-eval/issues/1).
Did the counts match? If you got stuck, which step was it?

### Explore the results

Across [six tasks](examples/fieldcards/README.md), Gemma scored 115/118
fields and GPT-5.4 mini scored 112/118. The second run corrected three
errors and introduced six. The systems used different settings, so the
[full comparison](docs/fieldcards.md) describes these runs only.

- [Export the ten invoice results to CSV](https://huggingface.co/datasets/piskooooo/fcf-vlm-eval#inspect-the-ten-invoices) using the saved answers.
- [Browse all 60 images and labels](https://huggingface.co/datasets/piskooooo/fcf-vlm-eval) on Hugging Face.
- [Try your own image](#one-real-evaluation-with-your-own-image) with [the CLI installed](#install) and an Ollama vision model running locally.

Maintained by Arthur Pisko Jr. at [Fat Cat Finance](https://fatcat.finance/).
[MIT licensed](LICENSE). Python 3.11+ with no third-party runtime dependencies.

Three-image live smoke evaluations passed using
[Gemma 4 on llama.cpp](docs/live-evaluation-2026-10-30.md) and
[OpenAI GPT-5.4 mini](docs/openai-live-evaluation-2026-10-30.md).
Ollama remains mock-tested only. These are not general accuracy claims.

## Scope and supported interface

- Python 3.11 or newer. Offline CI runs on Ubuntu with Python 3.11 and 3.13.
- Four interfaces: Ollama `POST /api/chat` (default), llama.cpp
  `POST /v1/chat/completions` via `--provider llama-cpp`, hosted OpenAI
  `POST /v1/responses` via `--provider openai`, and Nous Portal
  `POST /v1/chat/completions` via `--provider nous`. All use non-streaming JSON answers.
- PNG/JPEG inputs, sent unchanged as base64. Signature checks are not full image
  decoding. No resizing, cropping, EXIF stripping, HEIC/MPO conversion or OCR stage.
- Arbitrary named string/null output fields and explicit truth states.
- No leaderboard, training, semantic similarity scoring,
  listing integrations, model installation, or service management.
- The pinned Gemma 4 / llama.cpp combination in the run record has passed the
  example smoke test. See Field Cards above for the Nous run. Use a vision
  model already installed on your own server for the local adapters. The hosted
  OpenAI adapter has the bounded live evidence linked above. Model aliases can change;
  [Record the inference environment](#record-the-inference-environment) to track
  model identity and server settings across runs.

## Install

**Install from this GitHub repository.** The package named `vlm-eval` on
PyPI belongs to another project with the same command name. Use a fresh
virtual environment to avoid mixing them.

On macOS or Linux with Git and Python 3.11+, start in a directory where you
want a new checkout. If you already have the source, start at the virtual
environment step in the repository root.

```sh
git clone https://github.com/piskooooo/vlm-eval.git
cd vlm-eval
```

For an exact release, use a separate checkout or extract its source archive.
The wheel installs only the CLI and library. For the original examples in
[issue #1](https://github.com/piskooooo/vlm-eval/issues/1), use the
[v0.5.0 color tutorial](https://github.com/piskooooo/vlm-eval/blob/v0.5.0/README.md#compare-two-runs-offline)
or the [v0.6.0 Field Cards instructions](docs/fieldcards.md#reproduce-the-original-release).
The one-command replay script is newer than v0.6.0.

From the chosen source directory, install into a fresh environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/vlm-eval --help
```

There are no third-party runtime dependencies. The isolated build downloads
`setuptools==80.9.0`; installation needs package-index access unless it is cached.
Tests use Python's standard library:

```sh
.venv/bin/python -m unittest discover -s tests -v
```

## Try it offline

From the repository root after installation, replay the included three-item
[shapes run](docs/openai-live-evaluation-2026-10-30.md). No keys, server or
model downloads are needed.

```sh
.venv/bin/vlm-eval rescore examples/shapes/dataset.json docs/reports/shapes-openai-2026-10-30.json --out runs/replay.json
```

Expect three passes each for color and shape. Choose a new output name on repeat.
To see a score change, copy the manifest beside the original, change one color
truth to `{"state":"unknown"}`, increment the version string and rerun with that
copy and a fresh output path. Color now has two passes and one skip.

### Correct labels without repeating inference

Use `rescore DATASET RUN --out NEW_FILE` with a trusted v1 run. Keep the original
report. You can change truth states, values, dataset version and item order.
The dataset ID, prompt, item IDs, field sets and each item's ordered image paths
and SHA-256 hashes must still match. The original manifest digest is checked
against the run's recorded labels. Hashes detect mismatches but cannot authenticate
a report. The saved predictions and statuses are trusted. Raw replies are never
parsed again, and existing scores and totals are ignored.

The separate result includes `rescore_schema_version`, tool and scoring versions,
source run ID and file SHA-256, revised dataset identity, per-item statuses,
field scores and summary. It contains no raw replies, but scores may expose
labels and predictions. Keep it private by default. Always rescore from a run.
Exit 0 means all requests originally succeeded, even if answers were wrong.
Exit 1 preserves original request or response failures in a completed result.
Exit 2 signals invalid input or a file error.

For reproducible comparisons, rescore every run on one frozen annotation version.
Keep alternate views of the same subject together when splitting development and
held-out examples. Count both newly correct and newly wrong answers by item ID
alongside changes in skips. Evaluate prompt changes with fresh runs.

Contributions are welcome. A small synthetic failure case with expected field
outcomes and a regression test is a useful starting point. Include provenance
and redistribution terms for new images. Keep keys and private runs out of issues.
See the [changelog](CHANGELOG.md).

## Record the inference environment

Use the optional [metadata file](examples/metadata.json) to describe the system
running the model. The example values are fictional. Check the format offline:

```sh
.venv/bin/vlm-eval validate examples/shapes/dataset.json --metadata examples/metadata.json
```

Copy the example to an ignored file such as `data/my-run.json`, replace the
example values and remove unknown fields. Append `--metadata data/my-run.json`
to your usual `run` command. Use the inference server's hardware even when
running the CLI elsewhere. For a hosted model you might know only the revision.
Omit the flag entirely if there is nothing to declare.

**Recording only.** The evaluator does not inspect hardware, load weights, change
server settings, or send these declarations to the provider. Set actual client
options such as seed, temperature and token limits with the existing CLI flags.
The report keeps those under `provider`. Pin the actual model and projector
artifacts separately and record their SHA-256 digests when available.

### Metadata schema

Supply a UTF-8 JSON object up to 64 KiB with integer `schema_version` 1 and one
or more of the fields below. Omit unavailable values. Duplicate and unrecognized
keys, nulls and incorrect types are rejected before a model request.

| Fields | Format |
|---|---|
| `revision`, `quantization`, `projector_quantization` | Labels, e.g. `Q4_K_M` or `F16` for precision |
| `model_sha256`, `projector_sha256` | 64 lowercase hexadecimal characters each |
| `cpu`, `accelerator`, `architecture`, `os` | Labels for the inference host |
| `runtime`, `runtime_version`, `backend`, `kv_cache_type` | Labels for the server and inference engine |
| `memory_gib`, `accelerator_memory_gib`, `accelerator_count` | Positive whole numbers, using per-device dedicated memory for the accelerator field |
| `context_tokens`, `batch_size`, `threads`, `parallel_slots` | Positive integers |
| `gpu_layers` | Nonnegative integer |
| `thinking`, `flash_attention` | JSON booleans |

Labels start with an ASCII letter or digit and may also contain internal spaces
and `_ . , + ( ) -`. Maximum length is 128 characters. Integers are capped at
2147483647. For unified memory use `memory_gib` alone. Keep credentials, private
identifiers, paths and addresses out of labels. The report stores them verbatim.

The v1 run includes `reproducibility` and its `reproducibility_sha256` when
supplied. The digest covers compact, sorted-key UTF-8 JSON of the declaration
only. Validation prints this digest. Rescoring and comparison verify it and
retain the digest without copying hardware labels. A match cannot verify the
declared facts, authenticate a report or guarantee deterministic output.

## Compare two runs offline

Both scripted runs get two colors right, but they miss different images.
You can reproduce this example without a model or API key.

| Image | Expected | Baseline | Candidate | Change |
|---|---|---|---|---|
| 001 | Red | Blue | Red | Gain |
| 002 | Green | Green | Red | Regression |
| 003 | Blue | Blue | Blue | Both correct |

Use `compare DATASET BASELINE CANDIDATE --by model|prompt|configuration --out NEW_FILE`.
Supply the baseline dataset with its images and two original v1 run reports.
To try all three modes from the repository root, generate synthetic answers for the
three shapes. The script requires a fresh `runs/paired` directory and creates it
for you. No credentials or model service are needed.

```sh
.venv/bin/python examples/paired.py
.venv/bin/vlm-eval compare examples/shapes/dataset.json runs/paired/baseline.json runs/paired/model.json --by model --out runs/model.json
.venv/bin/vlm-eval compare examples/shapes/dataset.json runs/paired/baseline.json runs/paired/prompt.json --by prompt --out runs/prompt.json
.venv/bin/vlm-eval compare examples/shapes/dataset.json runs/paired/baseline.json runs/paired/configuration.json --by configuration --out runs/configuration.json
```

| Synthetic color results | Baseline | Candidate | Gains | Regressions |
|---|---:|---:|---:|---:|
| Model | 2/3 | 2/3 | 1 | 1 |
| Prompt | 2/3 | 3/3 | 1 | 0 |
| Configuration | 2/3 | 3/3 | 1 | 0 |

Inspect `rows[].fields.color` in the model comparison. Item 001 improved and
002 regressed. These answers are scripted to demonstrate the calculation.

- **Model** requires different recorded model names and the same prompt.
  If other provider metadata differs, stderr and `configuration_changed`
  flag a comparison of whole systems. Check the source settings before
  attributing the difference to the model.
- **Prompt** requires different prompt text, identical model name and identical
  recorded provider configuration and declarations. Run the candidate with a copy of the dataset
  containing the new prompt. Keep the original manifest as the comparison input.
- **Configuration** requires the same model name and prompt, the same declared
  field names and at least one different provider setting or declaration. The
  example changes only the simulated quantization. Inspect `metadata_changes`
  for changed declaration names and check both source reports for their values.
  If multiple settings changed, the comparison cannot isolate their effects.
- Two older reports without declarations still work. If only one run has
  metadata, model comparison flags the difference and the other modes refuse it.
- All modes require distinct run IDs, matching dataset ID, item IDs, truth
  states and values, and ordered image paths and hashes. Item order and version
  strings may differ. Each source manifest digest is checked independently.
  Derived rescore files lack the original run evidence and cannot be used here.

The CLI recomputes scores from trusted saved predictions and statuses, ignoring
saved totals. Each field counts `gain`, `regression`, `both_pass`, `both_fail`
and `skip`. Unknowns are skipped. Request errors and invalid responses fail every
scoreable field and are counted separately once per item per side in `failures`.
The rates use the same `scored` denominator. `delta` is candidate minus baseline
as a fraction, so 0.1 means ten percentage points. Rates and delta are null
when all labels are unknown. These are descriptive results, with no significance
test or control over unrecorded server settings.

The JSON includes source, manifest, prompt and configuration hashes, model names,
item IDs and outcomes. Review identifiers before sharing. Exit 0 means both runs
had only successful responses, 1 means the comparison includes response or request
failures, and 2 means invalid input or an output error. Existing files are preserved.

## Analyze performance offline

New runs include a `performance` section. To analyze an existing v1 run, use
`stats DATASET REPORT --out FILE` with the original dataset and images. This
checks the run evidence and recomputes measurements from the saved rows.
No model calls or credentials are needed.

```sh
.venv/bin/vlm-eval stats examples/shapes/dataset.json docs/reports/shapes-openai-2026-10-30.json --out runs/stats.json
```

The included run has three attempts, about 3.434 seconds of summed client time,
483 input tokens and 54 output tokens. Three samples illustrate the format only.

| JSON field | Interpretation |
|---|---|
| `latency_seconds` | Minimum, mean, maximum and nearest-rank p50, p90, p95 and p99 of valid per-item wall times. Rank is the ceiling of percentile × sample count. |
| `attempts_per_second` | Attempts divided by summed per-item seconds, including failures. |
| `ok_per_second` | Usable responses divided by the same elapsed time. Wrong answers can still be usable. |
| `output_tokens_per_second` | All reported output tokens divided by the same elapsed time. Includes input processing, network and scoring time. |

These measure a serial client workload. They do not isolate model decoding or
measure concurrent server capacity. No warmup is discarded. Compare like workloads,
hardware and server state. If any duration is missing or invalid, `timed_rows`
shows coverage and throughput is null. A zero total also produces null throughput.
Missing token data makes the corresponding total and dependent rates null.
The CLI exits 1 after writing results if any original response failed.

### Estimate token costs with your own rates

The [example rates](examples/fictional-rates.json) are **fictional**. The following
calculation illustrates the arithmetic with the saved shapes run.

```sh
.venv/bin/vlm-eval stats examples/shapes/dataset.json docs/reports/shapes-openai-2026-10-30.json --rates examples/fictional-rates.json --out runs/estimate.json
```

The example yields USD 0.001236 from (483 × 2 + 54 × 5) / 1,000,000.
For your own runs, copy the file and supply the applicable date (`YYYY-MM-DD`),
exact requested model and interface from the report, and nonnegative USD rates
per million tokens as quoted decimals (up to nine digits on each side of the
decimal point). Cards are UTF-8 JSON up to 16 KiB. Keep one card per pricing
schedule. The date is recorded without automatic lookup or date matching.

- Input and output counts come from OpenAI Responses, Nous chat, llama.cpp chat or Ollama
  chat metrics. A flat input rate covers all input tokens by default. Supply
  `cached_input_usd_per_million` only when separate cached counts are available.
  Cached tokens are then subtracted from regular input. Reasoning tokens already
  included in output are counted once.
- Cost includes failed responses with usable usage data. A missing or inconsistent
  count can leave an attempt unpriced. Check `priced_rows` and `unpriced_rows`.
  `estimated_usd` is null unless every attempt is priced. `known_subtotal_usd`
  covers priced rows only and is null if none qualify. Amounts are decimal strings.
- Estimates omit separate fees, discounts, taxes, hardware and electricity.
  They cannot establish actual charges or cap spending. No rates are bundled as
  defaults. Omit the rate flags to leave cost out of the report.

## Export comparisons

After generating the [paired examples](#compare-two-runs-offline), choose one
format per output. The default JSON retains both performance summaries, full
paired outcomes and source identities.

```sh
.venv/bin/vlm-eval compare examples/shapes/dataset.json runs/paired/baseline.json runs/paired/model.json --by model --format csv --out runs/fields.csv
.venv/bin/vlm-eval compare examples/shapes/dataset.json runs/paired/baseline.json runs/paired/model.json --by model --format items-csv --out runs/items.csv
.venv/bin/vlm-eval compare examples/shapes/dataset.json runs/paired/baseline.json runs/paired/model.json --by model --format markdown --out runs/overview.md
```

Use `csv` for one row per field with accuracy and run metrics, `items-csv` for
individual transitions and statuses, or `markdown` for a short report. CSV
accuracy rates and deltas are fractions. Markdown shows percentage-point changes.
Pass `--baseline-rates FILE` and/or `--candidate-rates FILE` to price either
side independently. Item CSV contains no aggregate metrics. Blank CSV values
and Markdown dashes indicate unavailable values.

Exported identifiers may be private. Review files before sharing. CSV text
starting with a formula marker receives an apostrophe prefix. Import identifiers
as text to preserve leading zeros. Synthetic example timings reflect local
fixture execution only.

## Configure

Ollama defaults to `http://127.0.0.1:11434`; llama.cpp defaults to
`http://127.0.0.1:8080`. Local-provider environment variables:

- `VLM_EVAL_BASE_URL`: bare provider origin, without a path, query, or credentials.
- `VLM_EVAL_API_KEY`: optional bearer credential. HTTPS is required, except that the
  llama.cpp adapter permits authenticated HTTP on literal `127.0.0.1` or `::1`.

`.env.example` documents placeholders. Export variables in your shell; the CLI
**does not load `.env` files**. Non-loopback endpoints require HTTPS. Redirects
and environment proxies are disabled. No endpoint or key is written to reports.
Remote endpoints receive the full images and prompt; only configure one you intend
to use. Private image metadata is not removed. The tool does not send truth labels. OpenAI uses only `OPENAI_API_KEY` and a
fixed HTTPS destination; the local-provider variables above do not affect it. Nous likewise uses only `NOUS_API_KEY`.

## Included example: basic shapes

The [basic-shapes dataset](examples/shapes/README.md) contains three original PNGs
and independently specified color/shape labels. Images, labels and generator are
MIT licensed with an explicit image redistribution grant, provenance and hashes.
No private or third-party images are included. This is a smoke dataset, not a
representative benchmark. The recorded llama.cpp and OpenAI smoke results were each 3/3 on each
field.

From the repository root, validate it without any model calls:

```sh
.venv/bin/vlm-eval validate examples/shapes/dataset.json
```

When you choose to run inference, with your own Ollama server already running:

```sh
export VLM_EVAL_MODEL='your-installed-vision-model'
.venv/bin/vlm-eval run examples/shapes/dataset.json --model "$VLM_EVAL_MODEL" --temperature 0 --seed 0 --max-tokens 512 --timeout 120 --out runs/shapes-001.json
```

Replace the placeholder with the exact installed vision-model identifier. The
run command makes three requests; it has not been executed against a real model.
Source distributions include this dataset; wheels install the CLI only. Keep the
source checkout or source archive for the examples.

## One real evaluation with your own image

No existing private photos are distributed. Take a photo you own of a red object,
save it as a real PNG named `object.png`, then prepare the dataset:

```sh
mkdir -p data/my-objects
cp examples/dataset.template.json data/my-objects/dataset.json
```

Place your image at `data/my-objects/object.png`. Inspect it yourself and edit the
truth color if necessary; never use a model's answer as ground truth. With your own
Ollama server already running, export the **exact installed vision-model name**:

```sh
export VLM_EVAL_MODEL='your-installed-vision-model'
.venv/bin/vlm-eval validate data/my-objects/dataset.json
.venv/bin/vlm-eval run data/my-objects/dataset.json --model "$VLM_EVAL_MODEL" --temperature 0 --seed 0 --max-tokens 512 --timeout 120 --out runs/my-objects-001.json
```

The placeholder model name must be replaced. This is the command for later live
verification; no real model call was performed during extraction. Use a fresh
output name for every run. There is no automatic retry. Each item makes one request.
Exit codes: 0 means responses were usable (scores may still fail), 1 means at least
one request/response failed, 2 means input/configuration/output setup failed.
An interrupted run can leave an empty/incomplete output file; there is no resume.

Local inference has hardware/electricity costs. An authenticated hosted endpoint
may charge for requests, including failures. Offline estimates do not
limit spending. The evaluator never downloads models or manages billing.

## Dataset format

See `examples/dataset.template.json`. Schema 1 requires exactly:

- `schema_version`: integer 1; `dataset_id` and `version`: nonempty strings.
- `prompt`: full user prompt, including requested JSON fields.
- `items`: nonempty list of unique `id`, explicit relative `images` paths, and
  `truth` mapping field names to a state.

Each image must be a PNG/JPEG of at most 20 MiB; absolute paths, `..`, duplicate
paths within an item, and image symlinks are rejected. Paths are relative to the
manifest. All selected image bytes are held in memory, so keep datasets small.

Truth examples:

```json
{
  "color": {"state": "value", "value": "red"},
  "visible_text": {"state": "absent"},
  "material": {"state": "unknown"},
  "brand": {"state": "not_applicable"}
}
```

`value` requires a nonempty string. `unknown` skips that field. `absent` and
`not_applicable` require an explicit JSON null prediction; a missing key fails.
Ask the model for every field you intend to score. Booleans/numbers/arrays in model
answers are currently unsupported and invalidate the response. Extra string/null
fields are retained but unscored for local providers. OpenAI and Nous use a strict schema
and reject missing or additional keys. Dataset and response JSON with duplicate keys is invalid.

To add data, copy the template into an ignored `data/` directory, add owned images,
label them independently, and increment the dataset version when content changes.
To compare model configurations, rerun the same manifest with another installed
model name or CLI settings. An API other than Ollama, llama.cpp, Nous Portal or OpenAI Responses requires a new adapter
and transport tests. Select OpenAI explicitly with `--provider openai`; changing
a local-provider URL does not select the hosted adapter.

## Scoring and results

`normalized-exact-truth-states-v1` compares strings after case folding and collapsing
whitespace. It gives no substring, synonym, fuzzy or partial credit. `red` and
`RED` match; `red` and `dark red` do not. Request failures, malformed/truncated JSON,
and missing fields fail all applicable scoreable fields. Unknown truth stays
skipped even on an error.

Each field reports `pass`, `fail`, `skip`, and `rate = pass / (pass + fail)`.
An entirely unknown field has a null rate. There is no combined accuracy number;
compare field counts and denominators as well as rates. One example is a smoke
test, not evidence of broad model quality. Null-heavy datasets can reward
abstention; include representative positive labels and retain held-out data.

The CLI prints the summary JSON and saves:

```text
report.json
  schema_version, tool_version, run_id, started_at, finished_at
  dataset: id, version, canonical manifest SHA-256
  provider: requested model, interface, generation settings, timeout, retry policy
  prompt, scoring
  reproducibility, reproducibility_sha256 (optional)
  rows[]: id, image paths/hashes, truth, raw response, parsed prediction,
          status, field scores, measured wall_seconds, provider_metrics
  performance: serial timing and usage summary (since 0.5.0)
  summary: per-field pass/fail/skip/rate
```

Image hashes bind the exact bytes sent. Raw responses include the provider-returned
model identifier when present. llama.cpp prompt/completion/total token counts and Ollama token counts and nanosecond durations are
copied only when supplied as nonnegative integers; they are provider-reported, not
independently measured. Client wall time includes request and scoring overhead.
OpenAI usage includes reported input/output/total tokens and cached/reasoning
tokens when supplied; invalid usage types are omitted. Cost estimates require explicit rates.
OpenAI `raw` is an allowlisted inference record: output/refusal text, response ID,
returned model, status and usage. It excludes error bodies, input echoes,
annotations and unrelated API metadata. Other providers retain their native raw
responses. Failed transport responses have null raw output; server error
bodies and exception details are not retained. Review raw outputs for sensitive
content before sharing reports. Reports are created with owner-only permissions;
`data/`, `runs/`, `.env`, and local environments are ignored by Git.

## Repository

```text
src/vlm_eval/   dataset.py, scoring.py, runner.py, providers.py, openai_provider.py, __main__.py
examples/      shapes/ (3 MIT PNGs, labels, provenance, generator); dataset.template.json
tests/         dataset, scoring, and mocked HTTP/CLI checks
docs/          extraction, validation, licensing, public-release checklist
.env.example   optional provider configuration
pyproject.toml package/build metadata; no runtime dependencies
```

See [extraction](docs/extraction.md), [validation](docs/validation.md),
[licensing](docs/licensing.md), and [release checklist](docs/release-checklist.md).
Provider protocol reference: [Ollama Chat API](https://docs.ollama.com/api/chat).


### Using an existing llama.cpp vision server

Configure its origin and export any required `VLM_EVAL_API_KEY` securely, then use:

```sh
.venv/bin/vlm-eval run examples/shapes/dataset.json --provider llama-cpp --model "$VLM_EVAL_MODEL" --temperature 0 --seed 0 --max-tokens 512 --timeout 120 --out runs/shapes-llama-001.json
```

The server must already have a vision model and its matching projector loaded.
The adapter sends unchanged PNG/JPEG data URLs and requests `json_object` output.
It retains the native response, requires exactly one choice with finish reason
`stop`, and records provider-reported usage. It does not install, restart, unload,
or reconfigure the server. Obtain permission before sharing an application's
model service. [Protocol reference](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).


## Nous Portal vision

Set a dedicated `NOUS_API_KEY` in the process environment through your secret
manager. No Hermes login or OpenAI key is used. This example makes up to three
billable requests. Check [Nous Portal](https://portal.nousresearch.com/docs/models-and-api)
for current model access, routing and pricing before running it.

```sh
.venv/bin/vlm-eval run examples/shapes/dataset.json --provider nous --model openai/gpt-5.4-mini --max-requests 3 --max-tokens 512 --out runs/shapes-nous.json
```

The CLI sends the prompt, field names and original image bytes including metadata
to `https://inference-api.nousresearch.com/v1/chat/completions`. Nous may forward
them to another provider. Use only data approved for that route. The selected
model must support images and strict JSON Schema. Omit seed and temperature.
An explicit positive request limit is required. Oversized datasets fail before
inference. Each item gets one attempt. Errors count toward the limit and the
CLI continues to later items. A token limit does not cap dollar spend.

Keep reports private. They include truth labels, returned answer text and
available model, provider, request ID and token details. For offline estimates
use `nous-chat` and the requested model ID in your rates file. A routed alias
can change. Record any returned model separately when interpreting comparisons.

## Hosted OpenAI vision (three-image live smoke verified)

Use `--provider openai` to opt into sending data to OpenAI. The adapter uses the
Responses API with inline images and strict JSON Schema output, not the llama.cpp
protocol. [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
is a currently documented image-input/Responses model. The example pins
`gpt-5.4-mini-2026-03-17`; this snapshot passed the [three-image smoke test](docs/openai-live-evaluation-2026-10-30.md). `--model` is configurable,
but account access and image/structured-output support must be verified for any
model you choose. No untested model is claimed to work.

Set `OPENAI_API_KEY` in your shell using your secret manager or an interactive
hidden-input prompt; never place a real key in a command saved to history. The
CLI does not load `.env`. It reads no other credential for OpenAI. Requests go
only to `https://api.openai.com/v1/responses`, with normal TLS verification;
endpoint overrides, proxies and redirects are disabled. No Azure/custom gateway
support is included. The fixed destination is unaffected by `VLM_EVAL_BASE_URL`,
`VLM_EVAL_API_KEY` or `OPENAI_BASE_URL`.

After installing the current checkout and exporting your key, this is the exact
optional three-image live smoke command (do not run until you authorize charges):

```sh
.venv/bin/vlm-eval run examples/shapes/dataset.json --provider openai --model gpt-5.4-mini-2026-03-17 --max-requests 3 --max-tokens 512 --timeout 60 --out runs/shapes-openai-001.json
```

- `--max-requests` is required for OpenAI. A dataset larger than this limit is
  rejected before any requests; it is never silently truncated. The example has
  three items, hence at most three HTTP attempts. There are zero automatic retries.
- `--max-tokens` maps to `max_output_tokens` (minimum 16, default 512), including
  reasoning and visible output. `--timeout` sets the network-operation timeout
  (default 120 seconds), not a strict end-to-end run deadline. A timed-out request
  might still execute and be charged by the service.
- `--seed` and `--temperature` are explicitly unsupported in this hosted adapter,
  even if a selected model happens to accept temperature. Omit both. Sampling
  and reasoning use model defaults, recorded as such. Local providers retain
  their previous temperature/seed defaults of 0. Image detail is fixed to `auto`.
- Requests contain the original images (including any embedded metadata), the
  manifest prompt, model/settings, and the requested output field names and
  string-or-null types. Ground-truth values/states, item IDs, filenames and other
  dataset metadata are not sent. Do not embed private truth in your prompt or
  field names. No file uploads, tools or conversation history are used.
- Responses are requested with `store: false`; this does not promise zero provider
  retention. Review [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data)
  before sending sensitive material. Existing PNG/JPEG validation still applies;
  the hosted adapter additionally caps each serialized request at 32 MiB and each
  response at 4 MiB. Up to 100 output fields, each named with at most 128 characters.

**API usage can incur charges. Request and output-token limits are not a guaranteed
dollar spending cap.** Image/input tokens also cost money, model prices vary, and
reasoning may consume the output allowance. Incomplete responses are recorded as
failures, not silently retried. Offline estimates do not manage billing.

Authentication/rate-limit/transport failures use `request_error`; refusals,
incomplete responses and malformed structured output use `invalid_response`.
A fixed `error_code` gives a safe reason without retaining sensitive error bodies.
Scoreable fields fail on either status, while unknown truth remains skipped.
The report preserves raw output/refusal text and measured client duration; no
credentials or authorization headers are recorded. See [provider implementation
and validation notes](docs/openai-provider.md) for the contract and limitations.
