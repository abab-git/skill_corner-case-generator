from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

APPROVED_FILES = ("schema.json", "gt.example.json", "field_map.json")
ENV_KEYS = ("CORNER_CASE_PARENT_DIR", "CORNER_CASE_CONDA_ENV")


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"Invalid .env line {line_number} in {path}: missing '='")
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid .env key on line {line_number} in {path}: {key!r}")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def load_project_settings(env_file: Path | None = None) -> dict[str, Any]:
    skill_root = Path(__file__).resolve().parents[1]
    if env_file is not None:
        selected = env_file.resolve()
        if not selected.is_file():
            raise FileNotFoundError(f"Environment file not found: {selected}")
    else:
        local_env = skill_root / ".env"
        selected = local_env if local_env.is_file() else skill_root / ".env.example"

    values = parse_env_file(selected)
    merged = {key: os.environ.get(key, values.get(key, "")) for key in ENV_KEYS}
    parent_raw = merged["CORNER_CASE_PARENT_DIR"] or "./cases"
    parent = Path(parent_raw).expanduser()
    if not parent.is_absolute():
        parent = selected.parent / parent

    conda_env = merged["CORNER_CASE_CONDA_ENV"] or "corner-case-data-generator-mvp"
    return {
        "env_file": selected,
        "case_parent_dir": parent.resolve(),
        "conda_env_name": conda_env,
    }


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
