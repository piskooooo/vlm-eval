# Field Cards v1 · Gemma 4 and GPT-5.4 mini

On December 12, 2026, the two systems agreed on 109 correct fields. They
missed different ones. Gemma read all invoice IDs and counted all shapes
correctly. GPT-5.4 mini got every scored sign and uncertainty field right.
The three-field difference hides nine changes in correctness.

| System | Correct fields | Fully correct cards | Median | p95 |
|---|---:|---:|---:|---:|
| Gemma 4 12B Q4 | 115/118 | 57/60 | 2.26 s | 2.68 s |
| GPT-5.4 mini via Nous | 112/118 | 55/60 | 2.02 s | 2.96 s |

## Replay offline

Run this from the root of the current checkout with Python 3.11 or newer.
It requires no installation and writes no files.

```sh
PYTHONPATH=src python3 -B examples/replay_fieldcards.py
```

The script recomputes all six comparisons in memory. Use the original
report files, since reformatting JSON changes its hash. It checks the input
report hashes and identities, item outcomes, field summaries and failure
counts against the saved comparisons. It exits with a nonzero status on
a mismatch. A successful replay prints

```text
6 comparisons matched across 60 cards.
Gemma 4 12B Q4 115/118  |  GPT-5.4 mini via Nous 112/118
109 both correct, 0 both wrong, 3 gains, 6 regressions, 2 skipped
6 regressions on 5 cards
Skipped fields: 053.code, 057.code
```

Card [039](../examples/fieldcards/039.png) has two counting errors.
The covered codes on 053 and 057 are unscored. The marks on both cards
still count. This verifies the published scoring with no new model calls.
It does not measure fresh inference speed or establish model rankings.

### Reproduce the original release

The script above was added after [v0.6.0](https://github.com/piskooooo/vlm-eval/releases/tag/v0.6.0).
To reproduce that release exactly, start in a new directory and run

```sh
git clone --branch v0.6.0 --depth 1 https://github.com/piskooooo/vlm-eval.git
cd vlm-eval
python3 -m venv .venv
.venv/bin/python -m pip install .
```

With the [CLI installed](../README.md#install) on v0.6.0 or the current
checkout, run this POSIX shell loop. Each run writes individual JSON
results to a fresh directory and prints its path on success.

```sh
(
  reports=docs/reports/fieldcards
  mkdir -p runs || exit $?
  out=$(mktemp -d runs/fieldcards-replay.XXXXXX) || exit $?
  for task in documents objects signs counts positions uncertainty
  do
    .venv/bin/vlm-eval compare "examples/fieldcards/$task.json" \
      "$reports/$task-gemma.json" "$reports/$task-nous.json" \
      --by model --out "$out/$task.json" || exit $?
  done
  printf 'Results in %s\n' "$out"
)
```

The [saved reports](reports/fieldcards) remove raw payloads and timestamps,
replace run IDs and regenerate paired JSON against the sanitized files.
Compare rows and summaries with the corresponding `-paired.json` files.
Tool version and file hashes can vary. Replay checks the scoring of saved
predictions. Fresh inference can give different answers.

## Method

Both systems used the same [images, prompts and labels](../examples/fieldcards/README.md)
per task. Scores use normalized exact matches and pool all scored fields.
Latency includes client and network overhead. These were separate serial
runs with different hardware, sampling and output constraints. The hosted
model alias can change. The test does not isolate model quality.

Gemma ran with vlm-eval 0.5.0 at `0a9d41b`. Nous used the 0.6.0.dev0
adapter before release. Six sets of ten synthetic images, one image per request, 512 output tokens maximum, one attempt per image and no automatic retries. The two fully covered codes are skipped. Explicit null is required for four empty or inapplicable codes.

## Gemma 4 12B Q4 · llama.cpp

Pinned model and projector, temperature 0, seed 0, JSON object mode.

| Task | Field scores | All scored fields correct | Client seconds |
|---|---|---:|---:|
| documents | invoice 10/10, total 10/10 | 10/10 | 27.26 |
| objects | object 10/10, color 10/10 | 10/10 | 18.93 |
| signs | word 10/10, code 9/10 | 9/10 | 23.31 |
| counts | circles 10/10, squares 10/10 | 10/10 | 22.61 |
| positions | direction 10/10, color 10/10 | 10/10 | 22.63 |
| uncertainty | code 6/8, mark 10/10 | 8/10 | 19.23 |

115/118 scored fields correct, 57/60 items with all scored fields correct, 60/60 usable responses. These totals are descriptive counts across mixed tasks.

Summed serial client time 133.97 s. Median 2.26 s and p95 2.68 s. Provider tokens 21580 input and 1446 output.

- signs 029 · code · expected 'V-146', received 'U-146' (wrong_value)
- uncertainty 051 · code · expected 'V71', received 'U71' (wrong_value)
- uncertainty 058 · code · expected None, received 'CODE' (spurious)

## GPT-5.4 mini · Nous Portal

Requested alias openai/gpt-5.4-mini, default sampling, strict structured output.

| Task | Field scores | All scored fields correct | Client seconds |
|---|---|---:|---:|
| documents | invoice 7/10, total 10/10 | 7/10 | 25.30 |
| objects | object 10/10, color 10/10 | 10/10 | 22.60 |
| signs | word 10/10, code 10/10 | 10/10 | 17.66 |
| counts | circles 9/10, squares 8/10 | 8/10 | 15.99 |
| positions | direction 10/10, color 10/10 | 10/10 | 18.83 |
| uncertainty | code 8/8, mark 10/10 | 10/10 | 19.40 |

112/118 scored fields correct, 55/60 items with all scored fields correct, 60/60 usable responses. These totals are descriptive counts across mixed tasks.

Summed serial client time 119.79 s. Median 2.02 s and p95 2.96 s. Provider tokens 26830 input and 1168 output.

- documents 004 · invoice · expected 'R503', received 'RS03' (wrong_value)
- documents 006 · invoice · expected 'X138', received '138' (wrong_value)
- documents 007 · invoice · expected 'D475', received '0475' (wrong_value)
- counts 032 · squares · expected '5', received '4' (wrong_value)
- counts 039 · circles · expected '7', received '6' (wrong_value)
- counts 039 · squares · expected '2', received '3' (wrong_value)

## Paired changes from Gemma to GPT-5.4 mini

The provider, generation settings and response format differ. This compares the complete systems.

| Task | Field | Gains | Regressions | Both pass | Both fail | Skipped |
|---|---|---:|---:|---:|---:|---:|
| documents | invoice | 0 | 3 | 7 | 0 | 0 |
| documents | total | 0 | 0 | 10 | 0 | 0 |
| objects | object | 0 | 0 | 10 | 0 | 0 |
| objects | color | 0 | 0 | 10 | 0 | 0 |
| signs | word | 0 | 0 | 10 | 0 | 0 |
| signs | code | 1 | 0 | 9 | 0 | 0 |
| counts | circles | 0 | 1 | 9 | 0 | 0 |
| counts | squares | 0 | 2 | 8 | 0 | 0 |
| positions | direction | 0 | 0 | 10 | 0 | 0 |
| positions | color | 0 | 0 | 10 | 0 | 0 |
| uncertainty | code | 2 | 0 | 6 | 0 | 2 |
| uncertainty | mark | 0 | 0 | 10 | 0 | 0 |

These public synthetic templates test structured extraction under controlled conditions. They cannot establish real-world model rankings. No pricing assumptions were applied.
