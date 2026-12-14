import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("memory-lifecycle.py")
spec = importlib.util.spec_from_file_location("lifecycle", TOOL)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class LifecycleTest(unittest.TestCase):
    def test_wrapped_utf16_samples(self):
        log = ("2026-12-11T01:00:00Z INFO session watch (on): minute 1: in the world 21.5 fps; "
               "the card's own in\n use 5500, its budget 7000, alias memory out\nside current layouts 50, "
               "retirement queue objects 12\n").encode("utf-16")
        point = mod.sample_sessions(log)[0][0]
        self.assertEqual(point["fps"], 21.5)
        self.assertEqual(point["local_mib"], 5500)
        self.assertEqual(point["alias_retired_mib"], 50)
        self.assertEqual(point["retire_objects"], 12)

    def test_launcher_records_do_not_share_metrics(self):
        log = (b"[stderr] 2026-12-13T01:00:00Z INFO session watch (on): minute 1: "
               b"no second of it in the world; the card's own in use 100\n"
               b"[stdout] 2026-12-13T01:00:01Z INFO unrelated retirement queue objects 999\n"
               b"[stderr] 2026-12-13T01:01:00Z INFO session watch (on): minute 2: "
               b"in the world 16.3 fps; the card's own in use 500, retirement queue objects 42\n")
        self.assertEqual(mod.sample_sessions(log), [[
            {"minute": 1, "local_mib": 100},
            {"minute": 2, "fps": 16.3, "local_mib": 500, "retire_objects": 42},
        ]])

    def test_fence_backlogs_are_separate_from_retired_objects(self):
        log = (b"[stderr] 2026-12-14T01:00:00Z INFO session watch (on): minute 1: "
               b"retirement queue objects 1189, unretired submission tags 4, "
               b"graphics queue fence backlog 3, compute queue fence backlog 0\n")
        self.assertEqual(mod.sample_sessions(log), [[{
            "minute": 1, "retire_objects": 1189, "unretired_submission_tags": 4,
            "graphics_fence_backlog": 3, "compute_fence_backlog": 0,
        }]])

    def test_cli_preserves_short_runs_with_repeated_minutes(self):
        log = (b"[stderr] 2026-12-13T01:00:00Z INFO session watch (on): minute 1: "
               b"in the world 14.3 fps; retirement queue objects 66\n"
               b"[stderr] 2026-12-13T01:03:00Z INFO session watch (on): minute 1: "
               b"in the world 10.2 fps; retirement queue objects 42\n")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "launcher.log"
            path.write_bytes(log)
            report = json.loads(subprocess.check_output([sys.executable, str(TOOL), str(path)]))
            self.assertEqual(report["status"], "multiple_sessions")
            self.assertEqual([item["status"] for item in report["sessions"]],
                             ["insufficient_post_warmup_samples"] * 2)
            raw = json.loads(subprocess.check_output([sys.executable, str(TOOL), str(path), "--samples"]))
        self.assertEqual(raw["sessions"], [
            [{"minute": 1, "fps": 14.3, "retire_objects": 66}],
            [{"minute": 1, "fps": 10.2, "retire_objects": 42}],
        ])

    def test_long_session_plateau_and_retained_memory(self):
        points = [{"minute": i, "fps": 20, "local_mib": 6000,
                   "alias_retired_mib": i * 10, "retire_objects": 4}
                  for i in range(1, 121)]
        result = mod.report(points, warmup=10, window=10)
        self.assertEqual(result["status"], "compared")
        self.assertEqual(result["metrics"]["local_mib"]["delta"], 0)
        self.assertEqual(result["metrics"]["alias_retired_mib"]["delta"], 1000)
        self.assertEqual(result["metrics"]["retire_objects"]["delta"], 0)

    def test_short_or_menu_only_not_comparable(self):
        self.assertEqual(mod.report([{"minute": 1}])["status"], "no_gameplay_samples")
        self.assertEqual(mod.report([{"minute": 1, "fps": 10}])["status"], "insufficient_post_warmup_samples")


if __name__ == "__main__":
    unittest.main()
