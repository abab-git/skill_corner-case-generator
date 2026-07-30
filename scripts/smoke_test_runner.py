from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


def command_for(runner: Path, output_dir: Path) -> list[str]:
    suffix = runner.suffix.lower()
    common = ["--smoke-test", "--output-dir", str(output_dir)]
    if suffix == ".py":
        return [sys.executable, str(runner), *common]
    if suffix == ".ps1":
        pwsh = shutil.which("pwsh") or shutil.which("powershell")
        if not pwsh:
            raise FileNotFoundError("Neither pwsh nor powershell is available")
        return [pwsh, "-NoProfile", "-File", str(runner), *common]
    if suffix == ".sh":
        bash = shutil.which("bash")
        if not bash:
            raise FileNotFoundError("bash is not available")
        return [bash, str(runner), *common]
    raise ValueError("Runner must end in .py, .ps1, or .sh")


def artifact_inventory(root: Path) -> list[dict[str, Any]]:
    return [
        {
            "path": path.relative_to(root).as_posix(),
            "bytes": path.stat().st_size,
        }
        for path in sorted(root.rglob("*"))
        if path.is_file()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Smoke-test a generated corner-case runner.")
    parser.add_argument("runner", type=Path)
    parser.add_argument("--workdir", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument(
        "--temp-root",
        type=Path,
        help="Parent for temporary smoke-test output. Defaults to the work directory.",
    )
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args()

    runner = args.runner.resolve()
    if not runner.is_file():
        raise SystemExit(f"Runner not found: {runner}")
    workdir = (args.workdir or runner.parent).resolve()
    temp_parent = (args.temp_root or workdir).resolve()
    temp_parent.mkdir(parents=True, exist_ok=True)
    temp_root = temp_parent / f".corner-case-smoke-{uuid4().hex}"
    temp_root.mkdir()
    output_dir = temp_root / "output"
    output_dir.mkdir()
    started = time.monotonic()
    command: list[str] = []
    status = "failed"
    returncode: int | None = None
    stdout = ""
    stderr = ""
    error: str | None = None
    artifacts: list[dict[str, Any]] = []
    temporary_output_cleaned = False

    try:
        command = command_for(runner, output_dir)
        env = os.environ.copy()
        env["CORNER_CASE_SMOKE_TEST"] = "1"
        completed = subprocess.run(
            command,
            cwd=workdir,
            env=env,
            text=True,
            capture_output=True,
            timeout=args.timeout,
            check=False,
        )
        returncode = completed.returncode
        stdout = completed.stdout
        stderr = completed.stderr
        artifacts = artifact_inventory(output_dir)
        if returncode != 0:
            error = f"Runner exited with code {returncode}"
        elif not artifacts:
            error = "Runner produced no smoke-test artifacts"
        else:
            status = "passed"
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"

    if args.keep_temp:
        print(f"Temporary output kept at {temp_root}")
    else:
        try:
            shutil.rmtree(temp_root)
            temporary_output_cleaned = not temp_root.exists()
        except Exception as exc:
            status = "failed"
            cleanup_error = f"{type(exc).__name__}: {exc}"
            error = f"{error}; cleanup failed: {cleanup_error}" if error else f"Cleanup failed: {cleanup_error}"

    report = {
        "status": status,
        "tested_at": datetime.now(timezone.utc).isoformat(),
        "runner": str(runner),
        "workdir": str(workdir),
        "command": command,
        "returncode": returncode,
        "duration_seconds": round(time.monotonic() - started, 3),
        "temporary_artifacts": artifacts,
        "temporary_output_cleaned": temporary_output_cleaned,
        "stdout_tail": stdout[-4000:],
        "stderr_tail": stderr[-4000:],
        "error": error,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if status == "passed" else 1)


if __name__ == "__main__":
    main()
