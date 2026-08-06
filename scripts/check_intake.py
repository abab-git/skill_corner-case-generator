from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError


KNOWN_SECTIONS = {
    "references",
    "priority regions",
    "difficulties",
    "gt example",
    "gt schema",
    "generator",
    "deliverable",
    "exclusions",
}


def parse_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        match = re.match(r"^##\s+(.+?)\s*$", line)
        if match:
            current = match.group(1).strip().lower()
            sections.setdefault(current, [])
        elif current is not None:
            sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}


def json_blocks(section: str) -> list[Any]:
    blocks = re.findall(r"```json\s*(.*?)```", section, flags=re.IGNORECASE | re.DOTALL)
    return [json.loads(block) for block in blocks]


def validate_intake(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    sections = parse_sections(text)
    errors: list[str] = []
    warnings: list[str] = []

    if not sections.get("difficulties"):
        errors.append("Missing or empty required section: ## Difficulties")
    elif not re.search(r"(?m)^\s*-\s+\S", sections["difficulties"]):
        errors.append("## Difficulties must contain at least one list item")

    unknown = sorted(set(sections) - KNOWN_SECTIONS)
    if unknown:
        warnings.append("Unknown level-two sections: " + ", ".join(unknown))

    parsed_json: dict[str, Any] = {}
    for name in ("gt example", "gt schema"):
        if name not in sections:
            continue
        try:
            blocks = json_blocks(sections[name])
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in ## {name.title()}: {exc}")
            continue
        if len(blocks) != 1:
            errors.append(f"## {name.title()} must contain exactly one ```json code block")
        else:
            parsed_json[name] = blocks[0]

    if "gt schema" in parsed_json:
        try:
            Draft202012Validator.check_schema(parsed_json["gt schema"])
        except SchemaError as exc:
            errors.append(f"Invalid JSON Schema in ## GT Schema: {exc.message}")
    if "gt example" in parsed_json and "gt schema" in parsed_json:
        validation_errors = sorted(
            Draft202012Validator(parsed_json["gt schema"]).iter_errors(parsed_json["gt example"]),
            key=lambda error: list(error.path),
        )
        for error in validation_errors[:10]:
            errors.append(f"GT Example does not match GT Schema at {list(error.path)}: {error.message}")

    deliverable = sections.get("deliverable", "")
    if deliverable:
        match = re.search(r"(?im)^\s*-\s*type\s*:\s*([a-z0-9_-]+)\s*$", deliverable)
        if not match:
            errors.append("## Deliverable must contain '- Type: python|pwsh|bash'")
        elif match.group(1).lower() not in {"python", "pwsh", "bash"}:
            errors.append("Deliverable Type must be python, pwsh, or bash")

    result = {
        "status": "valid" if not errors else "invalid",
        "path": str(path.resolve()),
        "sections": sorted(sections),
        "has_gt_example": "gt example" in parsed_json,
        "has_gt_schema": "gt schema" in parsed_json,
        "errors": errors,
        "warnings": warnings,
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a Corner Case Brief Markdown file.")
    parser.add_argument("intake", type=Path)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()

    result = validate_intake(args.intake)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    raise SystemExit(0 if result["status"] == "valid" else 1)


if __name__ == "__main__":
    main()
