---
name: corner-case-data-generator
description: Build reproducible synthetic-document generators for difficult layouts and extraction corner cases from reference images and/or a Markdown brief. Use when the user wants to define difficult structures, GT, or generator behavior up front and receive a tested Python, PowerShell, or Bash generator script instead of a pre-generated dataset; also supports explicit requests for rendered datasets.
---

# Corner Case Data Generator

## Rules

1. Treat reference images as the visual authority and the user's Markdown brief as the semantic authority.
2. Do not expand user-defined difficult structures, GT, exclusions, or generator constraints without confirmation.
3. Distinguish facts explicitly supplied by the user from proposals inferred from images.
4. Generate GT and rendered documents from the same canonical record. Never OCR generated images to create GT.
5. Keep generation reproducible with a master seed and deterministic per-sample seeds.
6. Default to delivering an executable generator, not generated images or GT files.
7. Run a real smoke test before delivery. Keep smoke-test artifacts temporary and deliver only the script, supporting files, and smoke-test report.
8. Use the Conda environment `corner-case-data-generator-mvp` for all Python commands.

## Intake

Accept any of these inputs:

- reference images only;
- a Markdown brief only;
- reference images plus a Markdown brief.

When the user asks how to collaborate with the agent or how to get started, read [references/quick-start-zh.md](references/quick-start-zh.md).

When a Markdown brief is present, read [references/intake-format.md](references/intake-format.md). Validate it with:

```powershell
conda run --name corner-case-data-generator-mvp python scripts/check_intake.py CASE/intake.md
```

The brief may define the corner-case difficulties, exclusions, GT example, GT schema, generator behavior, and deliverable type. Treat non-empty supplied sections as authoritative. Ask only about ambiguities that block implementation.

When no brief is supplied, create `intake.proposed.md` using `templates/blank_case/intake.md`. Describe image-derived difficulties as proposals and request confirmation only for unresolved semantic choices.

## Workflow

### 1. Normalize the request

Create a compact case directory containing the supplied references and `intake.md`. Normalize the request into:

- `case_spec.json`: references, page geometry, rendering backend, and deliverable type;
- `difficulty_spec.json`: user-defined difficult structures, inclusions, exclusions, and required variations;
- `schema.json` and `gt.example.json` only when GT is defined or needed;
- `generator_config.json`: seed, distributions, constraints, rendering settings, and coverage goals.

If information is inferred rather than supplied, mark it as proposed and do not silently promote it to user-approved GT.

### 2. Choose the deliverable

Use script delivery unless the user explicitly asks for generated samples or a full dataset.

Prefer Python for cross-platform generation. Use PowerShell or Bash when the user's environment or pipeline makes it a better fit. Name the entry point one of:

- `generate.py`
- `generate.ps1`
- `generate.sh`

The script must support equivalent options:

- output directory;
- sample count;
- master seed;
- requested formats;
- `--smoke-test`.

For Python, prefer this interface:

```text
generate.py --output-dir PATH [--count N] [--seed N] [--formats png,pdf] [--smoke-test]
```

`--smoke-test` must generate the smallest meaningful sample in the supplied output directory, run internal validations, and exit nonzero on failure.

### 3. Implement the generator

Implement deterministic, constraint-aware generators for every GT-affecting value. Keep decorative randomization separate. Ensure:

- one canonical record drives source, render, and GT;
- included GT paths match `schema.json`;
- excluded fields never leak into GT;
- required structural variants are selectable and covered;
- private identifiers from references are not reused;
- dependencies and renderer checks fail with actionable messages.

Do not generate a full dataset as part of normal delivery.

### 4. Smoke-test the final artifact

Run the actual delivered entry point through:

```powershell
conda run --name corner-case-data-generator-mvp python scripts/smoke_test_runner.py CASE/generate.py --workdir CASE --report CASE/smoke-test-report.json
```

The harness creates a temporary output directory, invokes the script with `--smoke-test`, records the command, exit status, logs, runtime, and temporary artifact names, then removes the temporary output.

The smoke test must exercise:

- dependency/import checks;
- deterministic canonical-record generation;
- GT schema validation when GT exists;
- one actual render when rendering is part of the generator;
- file existence and nonzero-size checks;
- canonical-to-GT alignment;
- repeatability with the same seed.

If a required renderer cannot run, fix it or report the deliverable as blocked. Do not claim a smoke-test pass from syntax checking alone.

### 5. Deliver

Deliver only:

```text
case/
  intake.md
  references/
  case_spec.json
  difficulty_spec.json
  schema.json                 # when applicable
  gt.example.json             # when applicable
  generator_config.json
  template/                   # when applicable
  generate.py|generate.ps1|generate.sh
  smoke-test-report.json
```

Do not include generated `images/`, `gt/`, `pdf/`, or bulk output unless the user explicitly requests them.

Report the exact smoke-test command and whether temporary artifacts were cleaned.

## Explicit dataset mode

When the user explicitly requests generated samples or a formal dataset, use the existing preview, approval, generation, and validation scripts. Require approved schema/GT mappings before formal generation, render representative previews, and visually inspect them. This mode is opt-in and does not replace the default script-delivery workflow.
