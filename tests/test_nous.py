import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from vlm_eval.__main__ import main


class NousTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "NOUS_API_KEY": "fake-nous-key",
                    "OPENAI_API_KEY": "other",
                    "VLM_EVAL_BASE_URL": "https://example.invalid",
                },
                clear=True,
            )
        )
        self.enterContext(patch("socket.socket", side_effect=AssertionError))
        self.send = self.enterContext(
            patch("urllib.request.build_opener")
        ).return_value.open
        self.out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "out.json"
        self.choice = {
            "finish_reason": "stop",
            "message": {
                "role": "assistant",
                "content": '{"color":"red","shape":"circle"}',
            },
        }

    def cli(self, *extra):
        raw = {
            "choices": [self.choice],
            "debug": "fake-nous-key",
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 10,
                "prompt_tokens_details": {"cached_tokens": 5},
            },
        }
        self.send.return_value.__enter__.return_value.read.return_value = json.dumps(
            raw
        ).encode()
        return main(
            [
                "run",
                "examples/shapes/dataset.json",
                "--provider",
                "nous",
                "--model",
                "openai/gpt-5.4-mini",
                "--out",
                str(self.out),
                *extra,
            ]
        )

    def test_transport(self):
        self.assertEqual(self.cli("--max-requests", "3"), 0)
        self.assertEqual(self.send.call_count, 3)
        req = self.send.call_args_list[0].args[0]
        self.assertEqual(
            req.full_url, "https://inference-api.nousresearch.com/v1/chat/completions"
        )
        self.assertEqual(req.get_header("Authorization"), "Bearer fake-nous-key")
        body = json.loads(req.data)
        self.assertTrue(body["response_format"]["json_schema"]["strict"])
        self.assertTrue(
            body["messages"][0]["content"][1]["image_url"]["url"].startswith(
                "data:image/png;base64,"
            )
        )
        self.assertNotIn('"red"', req.data.decode())
        self.assertNotIn("001.png", req.data.decode())
        self.assertEqual(body["max_tokens"], 512)
        self.assertNotIn("fake-nous-key", self.out.read_text())
        report = json.loads(self.out.read_text())
        self.assertEqual(report["provider"]["interface"], "nous-chat")
        self.assertEqual(report["performance"]["input_tokens"], 60)
        self.assertEqual(report["rows"][0]["provider_metrics"]["cached_tokens"], 5)
        self.assertEqual(report["summary"]["color"]["pass"], 1)

    def test_limits(self):
        for args in [
            [],
            ["--max-requests", "2"],
            ["--max-requests", "3", "--seed", "0"],
        ]:
            self.assertEqual(self.cli(*args), 2)
        del os.environ["NOUS_API_KEY"]
        self.assertEqual(self.cli("--max-requests", "3"), 2)
        self.send.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_invalid(self):
        for change in [
            {"message": {"role": "assistant", "content": "{}"}},
            {"finish_reason": "length"},
        ]:
            old = self.choice
            self.choice = dict(old, **change)
            self.assertEqual(self.cli("--max-requests", "3"), 1)
            self.assertEqual(
                json.loads(self.out.read_text())["rows"][0]["status"],
                "invalid_response",
            )
            self.out.unlink()
            self.choice = old

    def test_error(self):
        self.send.side_effect = HTTPError(
            "https://example.invalid", 429, "private", {}, io.BytesIO(b"private")
        )
        self.assertEqual(self.cli("--max-requests", "3"), 1)
        self.assertEqual(self.send.call_count, 3)
        self.assertNotIn("private", self.out.read_text())
        self.assertEqual(
            json.loads(self.out.read_text())["rows"][0]["error_code"], "rate_limited"
        )
