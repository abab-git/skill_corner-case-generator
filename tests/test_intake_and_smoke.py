from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]


class IntakeAndSmokeTest(unittest.TestCase):
    def test_blank_config_uses_a4_full_page_randomized_layout(self) -> None:
        config = json.loads(
            (ROOT / "templates" / "blank_case" / "generator_config.json").read_text(encoding="utf-8")
        )
        render = config["render"]
        self.assertEqual(render["page_size"], "A4")
        self.assertEqual(render["orientation"], "portrait")
        self.assertAlmostEqual(render["width"] / render["height"], 210 / 297, places=3)
        fill = config["layout"]["target_content_fill_ratio"]
        self.assertGreaterEqual(fill["min"], 0.8)
        self.assertLessEqual(fill["max"], 1.0)
        self.assertLess(fill["min"], fill["max"])
        placement = config["layout"]["difficulty_position"]
        self.assertEqual(placement["strategy"], "seeded_constrained_random")
        self.assertEqual(placement["bands"], ["top", "middle", "bottom"])
        self.assertTrue(placement["require_batch_coverage"])

    def test_blank_intake_is_valid(self) -> None:
        command = [
            sys.executable,
            str(ROOT / "scripts" / "check_intake.py"),
            str(ROOT / "templates" / "blank_case" / "intake.md"),
        ]
        completed = subprocess.run(command, text=True, capture_output=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertEqual(json.loads(completed.stdout)["status"], "valid")

    def test_smoke_harness_runs_and_cleans_temp(self) -> None:
        root = ROOT / "tests" / f".test-smoke-{uuid4().hex}"
        root.mkdir()
        try:
            runner = root / "generate.py"
            runner.write_text(
                """
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--smoke-test", action="store_true")
parser.add_argument("--output-dir", type=Path, required=True)
args = parser.parse_args()
args.output_dir.mkdir(parents=True, exist_ok=True)
(args.output_dir / "smoke.txt").write_text("ok", encoding="utf-8")
""".strip()
                + "\n",
                encoding="utf-8",
            )
            report = root / "smoke-test-report.json"
            command = [
                sys.executable,
                str(ROOT / "scripts" / "smoke_test_runner.py"),
                str(runner),
                "--workdir",
                str(root),
                "--report",
                str(report),
            ]
            completed = subprocess.run(command, text=True, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
            data = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "passed")
            self.assertTrue(data["temporary_output_cleaned"])
            self.assertEqual(data["temporary_artifacts"], [{"path": "smoke.txt", "bytes": 2}])
            self.assertFalse(list(root.glob(".corner-case-smoke-*")))
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
