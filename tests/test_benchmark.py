"""No API, model, network or upstream checkout needed."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import benchmark
import quiet_replay


class QuietReplayTests(unittest.TestCase):
    def test_no_key_demo(self):
        rows = list(quiet_replay.replay())
        self.assertEqual([i for i, row in enumerate(rows, 1) if row[2] == "alert"], [3, 6, 7])
        self.assertEqual(benchmark.mandatory(), {"missed_mandatory": 0, "duplicate_alerts": 0, "alerts": 3})

    def test_proposing_is_not_acknowledging(self):
        ack = set()
        for _ in range(2):
            self.assertEqual(quiet_replay.disposition("A", "failed", ack), "alert")
        self.assertEqual(ack, set())
        ack.add(("A", "failed", 1))
        self.assertEqual(quiet_replay.disposition("A", "failed", ack), "quiet")
        self.assertEqual(quiet_replay.disposition("B", "failed", ack), "alert")
        self.assertEqual(quiet_replay.disposition("A", "approval_required", ack), "alert")
        self.assertEqual(quiet_replay.disposition("A", "failed", ack, 2), "alert")
        for build, event in [("A", "source_failed"), ("", "running"), ("A", "unknown")]:
            self.assertEqual(quiet_replay.disposition(build, event, ack), "review")


class BenchmarkTests(unittest.TestCase):
    def test_offline_defaults(self):
        command = [sys.executable, str(TOOLS / "benchmark.py")]
        report = json.loads(subprocess.check_output(command, text=True, timeout=15))
        self.assertEqual(report["read_all"]["hits"], 8)
        self.assertEqual(report["first_two"]["hits"], 3)
        self.assertEqual(report["review_all_updates"]["false_alarms"], 8)
        self.assertEqual(report["quiet_all_updates"]["missed_useful"], 8)
        self.assertNotIn("typesafe", report)
        self.assertNotIn("local", report)

    def test_scores_reject_missing_and_invalid_answers(self):
        for ids in ([-1], [5], [1, 1], [True], ["0"]):
            with self.assertRaises(ValueError):
                benchmark.search_score([ids] * len(benchmark.SEARCH))
        with self.assertRaises(ValueError):
            benchmark.search_score([])
        with self.assertRaises(ValueError):
            benchmark.wake_score([1] * len(benchmark.WAKE))

    def test_no_proxy_or_cloud_model(self):
        with patch.dict("os.environ", {"TYPESAFE_BASE_URL": "https://example.invalid"}):
            with self.assertRaises(SystemExit):
                benchmark.TypeSafe(TOOLS, None)
        with patch.object(benchmark.Local, "post", return_value={"remote_host": "host", "model_info": {"x": 1}}):
            with self.assertRaises(SystemExit):
                benchmark.Local("test")

    def test_model_inputs_and_counts(self):
        class Fixture:
            def wake(self, previous, change):
                return False, 100

            def search(self, question, texts):
                return [0, 1], None

        result = benchmark.evaluate(Fixture())
        self.assertEqual(result["wake"]["input_tokens"], 1600)
        self.assertIsNone(result["search"]["input_tokens"])
        self.assertEqual(result["search"]["avoided_vs_all"], 18)
        self.assertEqual(result["wake"]["missed_useful"], 8)
        self.assertEqual(benchmark.timings([10, 1, 5]), {"first_ms": 10, "median_ms": 5, "p95_ms": 10})


if __name__ == "__main__":
    unittest.main()
