from __future__ import annotations

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator
from PIL import Image

from common import check_approval, load_json, sha256_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate an existing generated dataset.")
    parser.add_argument("case_dir", type=Path)
    args = parser.parse_args()
    case_dir = args.case_dir.resolve()
    check_approval(case_dir)
    schema = load_json(case_dir / "schema.json")
    output = case_dir / "output"
    manifest_path = output / "manifest.jsonl"
    if not manifest_path.exists():
        raise SystemExit("output/manifest.jsonl is missing")

    rows = [json.loads(line) for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors = []
    ids = set()
    for row in rows:
        sid = row["sample_id"]
        if sid in ids:
            errors.append(f"duplicate sample_id: {sid}")
        ids.add(sid)
        gt_path = case_dir / row["gt"]
        if not gt_path.exists():
            errors.append(f"missing GT: {sid}")
            continue
        gt = load_json(gt_path)
        for err in Draft202012Validator(schema).iter_errors(gt):
            errors.append(f"{sid} GT {list(err.path)}: {err.message}")
        if sha256_file(gt_path) != row["hashes"]["gt"]:
            errors.append(f"GT hash mismatch: {sid}")
        if row.get("png"):
            png_path = case_dir / row["png"]
            if not png_path.exists() or png_path.stat().st_size == 0:
                errors.append(f"missing/empty PNG: {sid}")
            else:
                with Image.open(png_path) as im:
                    if im.width < 600 or im.height < 800:
                        errors.append(f"unexpected PNG dimensions {im.size}: {sid}")
        if row.get("pdf"):
            pdf_path = case_dir / row["pdf"]
            if not pdf_path.exists() or pdf_path.stat().st_size == 0:
                errors.append(f"missing/empty PDF: {sid}")

    if errors:
        print("Validation failed:")
        for err in errors[:50]:
            print("-", err)
        raise SystemExit(1)
    print(f"Validation passed: {len(rows)} samples")


if __name__ == "__main__":
    main()
