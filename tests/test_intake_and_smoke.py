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
    def test_env_config_drives_default_case_parent(self) -> None:
        root = ROOT / "tests" / f".test-env-{uuid4().hex}"
        root.mkdir()
        try:
            case_parent = root / "cases"
            env_file = root / ".env"
            env_file.write_text(
                "\n".join(
                    [
                        f"CORNER_CASE_PARENT_DIR={case_parent.as_posix()}",
                        "CORNER_CASE_CONDA_ENV=corner-case-data-generator-mvp",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            command = [
                sys.executable,
                str(ROOT / "scripts" / "init_case.py"),
                "env-case",
                "--env-file",
                str(env_file),
            ]
            completed = subprocess.run(command, text=True, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
            created = case_parent / "env-case"
            self.assertTrue((created / "case_spec.proposed.json").is_file())
            self.assertTrue((created / "intake.md").is_file())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_env_example_is_shareable(self) -> None:
        text = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("CORNER_CASE_PARENT_DIR=./cases", text)
        self.assertIn("CORNER_CASE_CONDA_ENV=corner-case-data-generator-mvp", text)
        self.assertNotIn("D:/data/corner_case", text)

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
        priority = config["priority_regions"]
        self.assertEqual(priority["source_annotations"], ["red_rectangle"])
        self.assertTrue(priority["treat_as_required_difficult_structures"])
        self.assertFalse(priority["include_annotation_in_render"])
        self.assertTrue(priority["require_gt_coverage"])

    def test_blank_intake_is_valid(self) -> None:
        command = [
            sys.executable,
            str(ROOT / "scripts" / "check_intake.py"),
            str(ROOT / "templates" / "blank_case" / "intake.md"),
        ]
        completed = subprocess.run(command, text=True, capture_output=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        result = json.loads(completed.stdout)
        self.assertEqual(result["status"], "valid")
        self.assertIn("priority regions", result["sections"])
        self.assertEqual(result["warnings"], [])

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
