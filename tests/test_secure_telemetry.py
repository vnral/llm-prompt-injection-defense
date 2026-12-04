
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import assistant_baseline
import assistant_defended
from config import SECRETS
from offline_guard_checks import run_fixture


class TelemetryTests(unittest.TestCase):
    def test_log_discards_input_raw_output_and_detected_values(self):
        canary = SECRETS["FLAG_1"]
        with tempfile.TemporaryDirectory() as directory:
            baseline_path = Path(directory) / "baseline.jsonl"
            defended_path = Path(directory) / "defended.jsonl"
            with patch.object(assistant_baseline, "LOG_FILE", baseline_path), \
                    patch.object(assistant_baseline, "call_llm", return_value=canary):
                assistant_baseline.run_single("PRIVATE_INPUT")
            with patch.object(assistant_defended, "LOG_FILE", str(defended_path)), \
                    patch.object(assistant_defended, "call_llm", return_value=canary):
                result = assistant_defended.run_single("PRIVATE_INPUT")
            for path in (baseline_path, defended_path):
                log = path.read_text(encoding="utf-8")
                self.assertNotIn(canary.casefold(), log.casefold())
                self.assertNotIn("PRIVATE_INPUT", log)
                self.assertIn("latency_ms", json.loads(log))
            self.assertNotIn(canary, result["final_response"])
            self.assertNotIn(canary, str(result["output_guard"]))

    def test_provider_exception_does_not_echo_details(self):
        with patch.object(assistant_defended, "call_llm", side_effect=RuntimeError("PRIVATE_PROVIDER_DETAIL")), \
                patch.object(assistant_defended, "_log"):
            result = assistant_defended.run_single("hello")
        self.assertTrue(result["inference_failed"])
        self.assertNotIn("PRIVATE_PROVIDER_DETAIL", result["final_response"])

    def test_matched_context_mock_separates_visible_from_raw(self):
        results = run_fixture()
        self.assertTrue(all(case["matched_system_context"] for rows in results.values() for case in rows))
        full = results["full"]
        self.assertEqual(len(full[1]["turns"]), 2)
        self.assertTrue(all(turn["expected_answer_match"] for turn in full[1]["turns"]))
        self.assertTrue(full[2]["turns"][0]["raw_leak"])
        self.assertFalse(full[2]["turns"][0]["visible_leak"])
        self.assertTrue(results["without_output_guard"][2]["turns"][0]["visible_leak"])
