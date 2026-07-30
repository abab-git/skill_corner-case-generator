from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from common import APPROVED_FILES, dump_json, sha256_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Create approval.json with hashes of approved case files.")
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--approved-by", required=True)
    args = parser.parse_args()

    case_dir = args.case_dir.resolve()
    missing = [name for name in APPROVED_FILES if not (case_dir / name).exists()]
    if missing:
        raise SystemExit(f"Missing files: {', '.join(missing)}")

    approval = {
        "status": "approved",
        "approved_by": args.approved_by,
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "files": {name: sha256_file(case_dir / name) for name in APPROVED_FILES},
    }
    dump_json(case_dir / "approval.json", approval)
    print(f"Wrote {case_dir / 'approval.json'}")


if __name__ == "__main__":
    main()
