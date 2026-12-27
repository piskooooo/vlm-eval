# Field Cards v1

Sixty original illustrations test six structured extraction tasks. Each manifest
contains ten 640 × 480 RGB PNGs, one prompt and two fields per image.
Use one task at a time, or [replay all six](../../docs/fieldcards.md)
from the checked-in predictions. The manifests work with vlm-eval 0.5.0
and 0.6.0. The [Hugging Face edition](https://huggingface.co/datasets/piskooooo/fcf-vlm-eval)
provides the same 60 cards in Parquet format.

| Example | Manifest | Requested fields | Scored fields |
|---|---|---|---:|
| ![Invoice with order and total](001.png) | [Documents](documents.json) | Invoice ID and final amount with two decimals. Ignore the order ID. | 20 |
| ![Blue mug](011.png) | [Objects](objects.json) | Object class and main body color. Ignore trim and contents. | 20 |
| ![Road sign](021.png) | [Signs](signs.json) | Word and hyphenated code. Preserve leading zeros. | 20 |
| ![Mixed shapes](031.png) | [Counts](counts.json) | Circle and square counts as strings. Ignore triangles. | 20 |
| ![Circle left of square](041.png) | [Positions](positions.json) | Circle direction relative to the square and circle color. | 20 |
| ![Covered code](053.png) | [Uncertainty](uncertainty.json) | Code and blue mark shape. See the state rules below. | 18 |

## Start offline

Follow the [installation guide](../../README.md#install). Run from the repository
root. Validation checks the manifests and reads the images without calling a model.

```sh
(
  for task in documents objects signs counts positions uncertainty
  do
    .venv/bin/vlm-eval validate "examples/fieldcards/$task.json" || exit $?
  done
)
```

For a live run, choose an existing vision server and model you have permission
to use. This example uses the configured llama.cpp origin. It makes up to ten
requests and requires a new output path. A full pass across all six tasks
would make 60 requests per configuration. Provider charges may apply.

```sh
.venv/bin/vlm-eval run examples/fieldcards/counts.json --provider llama-cpp --model "$VLM_EVAL_MODEL" --max-requests 10 --out runs/counts-a.json
```

Repeat with a second model name and `runs/counts-b.json`, keeping inputs fixed.
Compare the two saved runs offline.

```sh
.venv/bin/vlm-eval compare examples/fieldcards/counts.json runs/counts-a.json runs/counts-b.json --by model --format markdown --out runs/counts.md
```

## Reading results

Use [normalized exact scoring](../../README.md#scoring-and-results). Numbers
must be strings. Case and whitespace normalize, punctuation and decimal places
matter. For the uncertainty task, a visible code has a string answer on four
cards. Two empty boxes are `absent` and two cards without a box are
`not_applicable`. Both require an explicit JSON null. Missing keys fail.
The two fully covered codes are `unknown` and skipped regardless of the answer.
Their blue marks still count. This tests abstention on empty or inapplicable
fields. It cannot measure hallucinations on the skipped codes.

Report results by task and field, including failures, skips and paired changes.
There are 118 scoreable fields across 60 images. These small, public, repeated
layouts are useful for debugging and regression checks. They cannot establish
general photographic accuracy, natural document performance or a model ranking.
There is no hidden test split. Keep variants of a template together if you
build a separate holdout.

## Origin and regeneration

The [generator](generate.py) draws the objects, shapes and original block
lettering from geometric primitives. All identifiers and amounts are invented.
Labels come from the scene definitions. A separate AI reviewer transcribed the
rendered images without the manifests, including the null and skip states.
The transcriptions matched the labels. This was a dataset check, not a model
benchmark or a human annotation study.

The [hash inventory](provenance.json) covers the generator, six manifests and
60 PNGs. Regeneration alone needs Pillow. In a separate environment with
Python 3.11 and Pillow 11.3.0, run the following from the repository root.
The destination must be new. The generated directory contains the PNGs,
manifests and hash inventory. Keep the original generator and license with them.

```sh
python3 examples/fieldcards/generate.py runs/fieldcards-rebuilt
```

PNG compression can vary across library builds. Use the distributed bytes
for comparisons. The [MIT license](LICENSE) covers the original images,
lettering, prompts, labels, generator and documentation. Retain the copyright
and license notices when redistributing.
