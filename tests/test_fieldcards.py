"""Offline contract for Field Cards. No image library or model required."""

import hashlib
import json
import struct
import unittest
import zlib
from pathlib import Path

from vlm_eval.dataset import load_dataset
from vlm_eval.runner import run

ROOT = Path(__file__).resolve().parents[1] / "examples/fieldcards"
TASKS = {
    "documents": ("invoice", "total"),
    "objects": ("object", "color"),
    "signs": ("word", "code"),
    "counts": ("circles", "squares"),
    "positions": ("direction", "color"),
    "uncertainty": ("code", "mark"),
}


class FieldCardsTests(unittest.TestCase):
    def test_portable_datasets_and_custody(self):
        hashes = json.loads((ROOT / "provenance.json").read_text())["sha256"]
        self.assertEqual(
            set(hashes),
            {
                p.name
                for p in ROOT.iterdir()
                if p.suffix in (".json", ".png", ".py") and p.name != "provenance.json"
            },
        )
        for name, expected in hashes.items():
            self.assertEqual(
                hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected
            )
        seen = set()
        for task, fields in TASKS.items():
            dataset = load_dataset(ROOT / f"{task}.json")
            manifest = dataset["manifest"]
            self.assertEqual(manifest["dataset_id"], f"fieldcards-{task}")
            self.assertEqual(len(manifest["items"]), 10)
            for item in manifest["items"]:
                self.assertEqual(set(item["truth"]), set(fields))
                self.assertNotIn(item["id"], seen)
                seen.add(item["id"])
                self.assertEqual(item["images"], [item["id"] + ".png"])
                for field in fields:
                    self.assertIn(field, manifest["prompt"])
        self.assertEqual(len(seen), 60)
        self.assertEqual(len({hashes[k] for k in hashes if k.endswith(".png")}), 60)

    def test_png_integrity_and_unique_pixels(self):
        pixels = set()
        for path in ROOT.glob("*.png"):
            data = path.read_bytes()
            offset, packed, kinds = 8, bytearray(), []
            while offset < len(data):
                size, kind = struct.unpack_from(">I4s", data, offset)
                body = data[offset + 8 : offset + 8 + size]
                crc = struct.unpack_from(">I", data, offset + 8 + size)[0]
                self.assertEqual(crc, zlib.crc32(kind + body))
                kinds.append(kind)
                if kind == b"IHDR":
                    self.assertEqual(
                        struct.unpack(">IIBBBBB", body), (640, 480, 8, 2, 0, 0, 0)
                    )
                if kind == b"IDAT":
                    packed.extend(body)
                offset += size + 12
            self.assertEqual(kinds[0], b"IHDR")
            self.assertEqual(kinds[-1], b"IEND")
            self.assertEqual(set(kinds[1:-1]), {b"IDAT"})
            raw = zlib.decompress(packed)
            self.assertEqual(len(raw), 480 * (640 * 3 + 1))
            pixels.add(hashlib.sha256(raw).digest())
        self.assertEqual(len(pixels), 60)

    def test_null_and_missing_are_distinct(self):
        class Fixture:
            def __init__(self):
                self.metadata = {
                    "interface": "fixture",
                    "model": "synthetic",
                    "settings": {},
                }

            def generate(self, prompt, images):
                return {"message": {"content": '{"code":null}'}}

        report = run(load_dataset(ROOT / "uncertainty.json"), Fixture())
        self.assertEqual(
            report["summary"]["code"], {"pass": 4, "fail": 4, "skip": 2, "rate": 0.5}
        )
        self.assertEqual(report["summary"]["mark"]["fail"], 10)
        self.assertEqual(
            {row["truth"]["code"]["state"] for row in report["rows"]},
            {"value", "absent", "unknown", "not_applicable"},
        )
