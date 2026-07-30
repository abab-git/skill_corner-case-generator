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
