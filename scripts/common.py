from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

APPROVED_FILES = ("schema.json", "gt.example.json", "field_map.json")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def dump_json(path: Path, data: Any, *, indent: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write("\n")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def find_executable(candidates: list[str]) -> str:
    for name in candidates:
        found = shutil.which(name)
        if found:
            return found
    raise FileNotFoundError(f"No executable found. Tried: {', '.join(candidates)}")


def check_approval(case_dir: Path) -> dict[str, Any]:
    approval_path = case_dir / "approval.json"
    if not approval_path.exists():
        raise RuntimeError("approval.json is missing. Formal generation is blocked until explicit approval.")
    approval = load_json(approval_path)
    if approval.get("status") != "approved":
        raise RuntimeError("approval.json does not have status=approved.")
    approved_hashes = approval.get("files", {})
    for filename in APPROVED_FILES:
        file_path = case_dir / filename
        if not file_path.exists():
            raise RuntimeError(f"Approved file is missing: {filename}")
        actual = sha256_file(file_path)
        expected = approved_hashes.get(filename)
        if actual != expected:
            raise RuntimeError(
                f"Approval invalidated: {filename} hash changed. expected={expected}, actual={actual}"
            )
    return approval
