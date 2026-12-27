"""Check the public replay from the source tree with the installed package."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("examples/replay_fieldcards.py")
REPORTS = Path("docs/reports/fieldcards")


def replay(root):
    return subprocess.run(
        [sys.executable, root / SCRIPT],
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )


class ReplayTests(unittest.TestCase):
    def test_published_results(self):
        result = replay(ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("6 comparisons matched across 60 cards", result.stdout)
        self.assertIn("Gemma 4 12B Q4 115/118", result.stdout)
        self.assertIn("GPT-5.4 mini via Nous 112/118", result.stdout)
        self.assertIn(
            "109 both correct, 0 both wrong, 3 gains, 6 regressions, 2 skipped",
            result.stdout,
        )
        self.assertIn("6 regressions on 5 cards", result.stdout)
        self.assertIn("053.code, 057.code", result.stdout)

    def test_changed_evidence_stops_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "examples/fieldcards", root / "examples/fieldcards")
            shutil.copy(ROOT / SCRIPT, root / SCRIPT)
            shutil.copytree(ROOT / REPORTS, root / REPORTS)
            paired = root / REPORTS / "counts-paired.json"
            original = paired.read_bytes()
            for section in ("rows", "summary", "failures"):
                with self.subTest(section=section):
                    data = json.loads(original)
                    data[section] = []
                    paired.write_text(json.dumps(data))
                    result = replay(root)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"counts: {section}", result.stderr)
                    self.assertNotIn("comparisons matched", result.stdout)
            paired.write_bytes(original)
            run = root / REPORTS / "counts-gemma.json"
            original_run = run.read_bytes()
            run.write_bytes(original_run + b"\n")
            result = replay(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("counts: baseline run", result.stderr)
            data = json.loads(original_run)
            data["rows"][0]["prediction"]["circles"] = "invalid"
            run.write_text(json.dumps(data))
            result = replay(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("counts: rows", result.stderr)
            run.unlink()
            result = replay(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("counts", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
