"""Recompute the six published Field Cards comparisons without inference."""

import sys
from collections import Counter
from pathlib import Path

from vlm_eval.compare import compare
from vlm_eval.dataset import load_dataset, parse_json

ROOT = Path(__file__).resolve().parents[1]
TASKS = ("documents", "objects", "signs", "counts", "positions", "uncertainty")


def replay(task):
    reports = ROOT / "docs/reports/fieldcards"
    dataset = load_dataset(ROOT / "examples/fieldcards" / f"{task}.json")
    result = compare(
        dataset,
        (reports / f"{task}-gemma.json").read_bytes(),
        (reports / f"{task}-nous.json").read_bytes(),
        by="model",
    )
    saved = parse_json((reports / f"{task}-paired.json").read_bytes())
    # Replaying scores does not require identical clocks or tool versions.
    for name in ("dataset_id", "by", "scoring", "rows", "summary", "failures"):
        if result[name] != saved[name]:
            raise SystemExit(f"{task}: {name} differs from the published comparison")
    for side in ("baseline", "candidate"):
        for key in ("model", "interface", "run_id", "source_sha256"):
            if result[side][key] != saved[side][key]:
                raise SystemExit(f"{task}: {side} run differs from the published input")
    return result["rows"]


def main():
    totals = Counter()
    skipped = []
    cards = regressions = 0
    for task in TASKS:
        try:
            rows = replay(task)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            sys.exit(f"{task}: cannot replay the saved inputs ({type(exc).__name__})")
        cards += len(rows)
        for row in rows:
            changes = {k: v["transition"] for k, v in row["fields"].items()}
            totals.update(changes.values())
            regressions += "regression" in changes.values()
            skipped.extend(
                f"{row['id']}.{k}" for k, v in changes.items() if v == "skip"
            )

    both = totals["both_pass"]
    scored = totals.total() - totals["skip"]
    print(f"{len(TASKS)} comparisons matched across {cards} cards.")
    print(
        f"Gemma 4 12B Q4 {both + totals['regression']}/{scored}  |  "
        f"GPT-5.4 mini via Nous {both + totals['gain']}/{scored}"
    )
    print(
        f"{both} both correct, {totals['both_fail']} both wrong, "
        f"{totals['gain']} gains, {totals['regression']} regressions, "
        f"{totals['skip']} skipped"
    )
    print(f"{totals['regression']} regressions on {regressions} cards")
    print("Skipped fields:", ", ".join(skipped))


if __name__ == "__main__":
    main()
