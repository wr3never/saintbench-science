"""Offline tests for the captured-web response importer."""
import copy
import json
import unittest
from pathlib import Path
import saintbench as sb
import web_eval


class WebEvalTest(unittest.TestCase):
    def setUp(self):
        self.data, self.digest = sb.read_dataset()
        self.capture = json.loads((sb.ROOT / "examples/grok-web-fast/capture.json").read_text())

    def test_saved_pilot(self):
        result = web_eval.evaluate(self.capture, self.data, self.digest)
        self.assertFalse(result["fixture"])
        self.assertEqual(result["summary"]["attempted"], 8)
        self.assertEqual(result["summary"]["valid"], 8)
        self.assertEqual(result["summary"]["accuracy_all"], 1.0)
        self.assertEqual(result["summary"]["grounded_accuracy_all"], 0.75)
        self.assertEqual(result["summary"]["insufficient_accuracy_all"], 1.0)
        self.assertIsNone(result["summary"]["latency_ms_median_valid"])
        self.assertIsNone(result["items"][0]["provider_model"])

    def test_incomplete_or_duplicate_capture_rejected(self):
        for invalid in (self.capture["responses"][:-1],
                        self.capture["responses"][:-1]+[self.capture["responses"][0]]):
            capture = copy.deepcopy(self.capture)
            capture["responses"] = invalid
            with self.assertRaises(ValueError):
                web_eval.evaluate(capture, self.data, self.digest)

    def test_parse_failure_retained(self):
        capture = copy.deepcopy(self.capture)
        capture["responses"][0]["raw"] = "Not JSON"
        result = web_eval.evaluate(capture, self.data, self.digest)
        self.assertEqual(result["summary"]["attempted"], 8)
        self.assertEqual(result["summary"]["valid"], 7)
        self.assertEqual(result["summary"]["accuracy_all"], 7/8)


if __name__ == "__main__":
    unittest.main()
