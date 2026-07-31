from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from common import load_project_settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize a new corner-case case directory.")
    parser.add_argument("case_id")
    parser.add_argument(
        "target",
        type=Path,
        nargs="?",
        help="Target case directory. Defaults to CORNER_CASE_PARENT_DIR/case_id.",
    )
    parser.add_argument("--env-file", type=Path, help="Use a specific .env file.")
    parser.add_argument("--brief", type=Path, help="Copy an existing Markdown brief to intake.md.")
    parser.add_argument(
        "--reference",
        type=Path,
        action="append",
        default=[],
        help="Copy a reference file into references/. May be repeated.",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.case_id):
        raise SystemExit("case_id may only contain letters, digits, underscore, dot, and hyphen")
    root = Path(__file__).resolve().parents[1]
    source = root / "templates" / "blank_case"
    settings = load_project_settings(args.env_file)
    target = (args.target or settings["case_parent_dir"] / args.case_id).resolve()
    if target.exists():
        if not args.force:
            raise SystemExit(f"Target exists: {target}. Use --force to replace it.")
        shutil.rmtree(target)
    shutil.copytree(source, target)
    for name in ["references", "template", "review"]:
        (target / name).mkdir(parents=True, exist_ok=True)
    if args.brief:
        if not args.brief.is_file():
            raise SystemExit(f"Brief not found: {args.brief}")
        shutil.copy2(args.brief, target / "intake.md")
    for reference in args.reference:
        if not reference.is_file():
            raise SystemExit(f"Reference not found: {reference}")
        shutil.copy2(reference, target / "references" / reference.name)
    spec_path = target / "case_spec.proposed.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    spec["case_id"] = args.case_id
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()
