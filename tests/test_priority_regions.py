from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4

from jsonschema import Draft202012Validator
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "extract_priority_regions.py"
SCHEMA = ROOT / "contracts" / "priority-regions.schema.json"


class PriorityRegionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = ROOT / "tests" / f".test-priority-{uuid4().hex}"
        self.root.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def _run(self, image: Path, *extra: str) -> tuple[subprocess.CompletedProcess[str], dict]:
        output = self.root / "priority-regions.proposed.json"
        command = [
            sys.executable,
            str(SCRIPT),
            "--image",
            str(image),
            "--output",
            str(output),
            *extra,
        ]
        completed = subprocess.run(command, text=True, capture_output=True, check=False)
        data = json.loads(output.read_text(encoding="utf-8"))
        return completed, data

    def test_detects_multiple_rectangles_and_ignores_small_red_marks(self) -> None:
        image = Image.new("RGB", (640, 420), "#eeeeea")
        draw = ImageDraw.Draw(image)
        draw.rectangle((80, 60, 500, 135), outline=(245, 20, 25), width=4)
        draw.rectangle((120, 230, 560, 340), outline=(220, 15, 30), width=5)
        draw.ellipse((20, 20, 35, 35), fill=(230, 0, 0))
        path = self.root / "two-boxes.png"
        image.save(path)

        completed, data = self._run(path)

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertEqual(len(data["priority_regions"]), 2)
        self.assertEqual(data["priority_regions"][0]["annotation_bbox_px"], [80, 60, 501, 136])
        self.assertTrue((self.root / "priority-region-crops" / "priority-region-001.png").is_file())
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(data)

    def test_broken_border_is_recovered(self) -> None:
        image = Image.new("RGB", (500, 260), "white")
        draw = ImageDraw.Draw(image)
        red = (255, 0, 0)
        draw.line((70, 50, 220, 50), fill=red, width=3)
        draw.line((226, 50, 430, 50), fill=red, width=3)
        draw.line((70, 150, 300, 150), fill=red, width=3)
        draw.line((306, 150, 430, 150), fill=red, width=3)
        draw.line((70, 50, 70, 150), fill=red, width=3)
        draw.line((430, 50, 430, 150), fill=red, width=3)
        path = self.root / "broken-box.png"
        image.save(path)

        completed, data = self._run(path)

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertEqual(len(data["priority_regions"]), 1)

    def test_no_rectangle_produces_empty_proposal(self) -> None:
        image = Image.new("RGB", (320, 200), "white")
        draw = ImageDraw.Draw(image)
        draw.ellipse((100, 50, 160, 110), outline=(255, 0, 0), width=4)
        path = self.root / "no-box.png"
        image.save(path)

        completed, data = self._run(path)

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertEqual(data["priority_regions"], [])

    def test_fail_if_none_returns_two_after_writing_result(self) -> None:
        path = self.root / "plain.png"
        Image.new("RGB", (320, 200), "white").save(path)

        completed, data = self._run(path, "--fail-if-none")

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(data["priority_regions"], [])


if __name__ == "__main__":
    unittest.main()
