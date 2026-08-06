---
name: corner-case-data-generator
description: Build reproducible synthetic-document generators for difficult layouts and extraction corner cases from reference images and/or a Markdown brief, including images where red rectangles explicitly mark content that requires priority analysis and GT coverage. Use when the user wants to define difficult structures, priority regions, GT, or generator behavior up front and receive a tested Python, PowerShell, or Bash generator script instead of a pre-generated dataset; also supports explicit requests for rendered datasets.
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
8. Read the case parent directory and Conda environment name from the skill-root `.env`. If `.env` is absent, use `.env.example`; never commit machine-specific `.env` values.
9. Default rendered pages to A4 proportions. Use A4 portrait unless the reference or user explicitly requires landscape or another size.
10. Fill the usable page area with realistic content. Avoid unexplained large blank regions, clipping, and overflow.
11. Place user-defined difficult structures with seeded, constrained randomness. Do not pin them to one fixed page location unless the user explicitly requires it.
12. For tabular history columns, render the semantic history label and its date in separate header rows/cells; do not combine a label and date into one visual header cell when the distinction is part of the extraction challenge.
13. Render only document content justified by the reference or intake. Never add test disclaimers, developer notes, QA instructions, or phrases such as “for layout/extraction testing” to generated documents.
14. After implementation, retain a small representative preview under `CASE/review/preview-output/`; preview artifacts are review evidence, not a formal bulk dataset.
15. Treat each newly supplied reference image or newly scoped difficulty as a new independent case by default. Reuse or merge into an existing case only when the user explicitly requests a merge.
16. Never emit detached placeholder literals in generated content. Do not use strings such as `合成`, `模板`, `SYN`, `syn`, `xxx`, or similar markers as stand-ins for names, places, institutions, identifiers, stamps, or any other displayed/GT value. Every GT value must be a plausible semantic value, and every value that is rendered must be intentionally represented in the canonical record; hidden placeholder text must not leak into source records or GT.
17. Enforce field-level diversity for every field that appears in GT. Use Faker or a curated fixed pool plus seeded composition. For open-ended fields, each complete field must have more than 100 distinct valid values available by default; for a value composed from `k` independently sampled segments, each segment pool must contain more than `100 / k` distinct values and the resulting complete-value pool must still exceed 100. Age, sex, status, and other business-enumeration fields may use their intrinsically bounded valid domains when the generator or intake explicitly approves the exception. Do not satisfy diversity requirements by changing formatting or appending meaningless characters.
18. Preserve every field present in a user-supplied reference GT in the final GT unless the user explicitly marks it as excluded. Treat the reference GT's values as schema and type examples only; never copy them into the generator as fixed production values. Generate the corresponding values independently while preserving the field paths, nesting, and semantic coverage, and apply the diversity contract to every retained field.
19. Represent semantic amounts, ratios, counts, measurements, and other numeric values as JSON numbers based on the generator's actual result. Keep a numeric value as a JSON string only when the user explicitly requests it or the supplied example schema explicitly declares that field as `string`; identifiers and date/time values may remain strings when their semantic format requires it. Validate the resulting JSON types against the schema.
20. Treat an explicit red rectangle in a user-supplied reference as a high-priority annotation. Analyze the content inside it before unmarked content, preserve its page context, and require the resulting difficult structure to enter GT unless the user excludes it.
21. Treat the red rectangle as annotation rather than document content. Do not render it in generated documents or include its color/stroke in business GT unless the user explicitly requests annotation-detection data.
22. Separate geometric detection from semantic interpretation. Record automatically detected regions as proposed; confirm the field label, field type, candidate options, selected option, transcription, and extraction difficulties from the crop and surrounding page before implementation. Never claim that red-box detection alone performed OCR.

## Intake

Accept any of these inputs:

- reference images only;
- a Markdown brief only;
- reference images plus a Markdown brief.

Before case work, load the shared environment settings:

- `CORNER_CASE_PARENT_DIR`: parent directory for newly created independent cases;
- `CORNER_CASE_CONDA_ENV`: Conda environment used for Python commands.

Copy `.env.example` to `.env` on each machine and customize it. Prefer `scripts/run_with_env.ps1` on PowerShell:

```powershell
Copy-Item .env.example .env
.\scripts\run_with_env.ps1 scripts/init_case.py my-case
```

When `init_case.py` receives no explicit target, create the case at `CORNER_CASE_PARENT_DIR/case_id`.

When the user asks how to collaborate with the agent or how to get started, read [references/quick-start-zh.md](references/quick-start-zh.md).

When a Markdown brief is present, read [references/intake-format.md](references/intake-format.md). Validate it with:

```powershell
.\scripts\run_with_env.ps1 scripts/check_intake.py CASE/intake.md
```

The brief may define the corner-case difficulties, exclusions, GT example, GT schema, generator behavior, and deliverable type. Treat non-empty supplied sections as authoritative. Ask only about ambiguities that block implementation.

When no brief is supplied, create `intake.proposed.md` using `templates/blank_case/intake.md`. Describe image-derived difficulties as proposals and request confirmation only for unresolved semantic choices.

When a reference contains explicit red rectangles, run the reusable detector before normalizing the case:

```powershell
.\scripts\run_with_env.ps1 scripts/extract_priority_regions.py --image REFERENCE --output CASE/priority-regions.proposed.json --crops-dir CASE/review/priority-region-crops
```

Inspect each crop first, then inspect its location on the full page. Fill `content` in `priority-regions.proposed.json` with proposed semantics. Promote a region or semantic value to confirmed only when supplied by the user or explicitly approved. If no rectangle is detected but one is visibly present, tune the detector threshold or record the region manually; do not silently drop it.

## Workflow

### 1. Normalize the request

Create a new compact case directory containing the supplied references and `intake.md`. Do not append new references to an existing case unless the user explicitly requests a merge. Normalize the request into:

- `case_spec.json`: references, page geometry, rendering backend, and deliverable type;
- `priority-regions.proposed.json`: explicit annotation geometry, crops, priority, and proposed semantic interpretation when marked regions exist;
- `difficulty_spec.json`: user-defined difficult structures, inclusions, exclusions, and required variations;
- `schema.json` and `gt.example.json` only when GT is defined or needed;
- `generator_config.json`: seed, distributions, constraints, rendering settings, and coverage goals.

If information is inferred rather than supplied, mark it as proposed and do not silently promote it to user-approved GT.

Map every confirmed priority region to a difficult structure and GT path. For a single-choice field, retain the field label, complete option set, selected option, selection-mark type, and region geometry. Require the selected value to belong to the option set and require exactly one selection unless the source semantics explicitly allow another cardinality.

Default `case_spec.json` and `generator_config.json` to:

- A4 portrait at 210 × 297 mm; use approximately 1240 × 1754 px at 150 DPI for raster output;
- a target content fill ratio of 0.82–0.96 within the usable content box;
- seeded constrained placement of difficult structures across `top`, `middle`, and `bottom` page bands.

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

After the generator is implemented and before final delivery, run a representative preview using the delivered entry point and write it to `CASE/review/preview-output/`. The preview must cover the required structural variants with the smallest practical sample count (for example, 4 samples for 1–4 history-column variants). Do not route this preview through the smoke-test temporary directory, and do not delete it after the smoke test.

### 3. Implement the generator

Implement deterministic, constraint-aware generators for every GT-affecting value. Keep decorative randomization separate. Ensure:

- one canonical record drives source, render, and GT;
- included GT paths match `schema.json`;
- excluded fields never leak into GT;
- every non-excluded field from the supplied reference GT is present in the final GT;
- required structural variants are selectable and covered;
- private identifiers from references are not reused;
- dependencies and renderer checks fail with actionable messages.
- confirmed priority regions are represented in canonical records and GT, while annotation rectangles are absent from rendered documents.

#### Content generation requirements

For every field in `gt.example.json`/`schema.json`, define a field-level content contract in the generator or `generator_config.json`. The contract must identify the source strategy (`Faker`, fixed pool, or seeded composition), the semantic type, and the diversity budget. The generator must:

- reject placeholder literals such as `合成`, `模板`, `SYN`, `syn`, `xxx`, and equivalent tokens in rendered text, canonical records, and GT;
- generate realistic values that match the field's visible format and the reference document's semantics;
- preserve every non-excluded reference-GT field and its path while treating reference values as schema examples, not generator inputs;
- keep composed address, organization, person, diagnosis, identifier, stamp, and date components independently seeded and auditable;
- validate that each open-ended GT field's available distinct-value count is greater than 100 by default, or greater than `100 / k` for each of `k` independently sampled segments while the complete composed value count remains greater than 100;
- allow age, sex, status, and business-enumeration fields to use a smaller intrinsically bounded domain only when the exception is explicitly approved in the intake or `generator_config.json`, with the valid domain declared there;
- emit semantic amounts, ratios, counts, measurements, and other numeric results as JSON numbers unless the user or schema explicitly requires `string`; validate this type decision with `jsonschema`;
- run a diversity audit over at least 128 deterministic records (or a larger configured batch) and record per-field unique counts, source strategy, diversity contract, and any approved bounded-domain exceptions;
- fail generation or validation when an open-ended field falls below its diversity contract, when a bounded-domain exception is missing or invalid, when a placeholder token is found, or when a composed value is not semantically valid.

Fields with an intrinsically bounded semantic domain, such as age ranges, binary sex, status, and business enums, may be below the default threshold when the intake or `generator_config.json` explicitly approves the bounded-domain exception and lists the valid values or range. The exception must be reported by the diversity audit; do not disguise a bounded domain with synthetic suffixes or placeholder text.

Plan each page before rendering:

- reserve margins, headers, footers, and fixed legal or document-specific regions;
- estimate or measure block heights and generate enough legitimate rows, sections, notes, or non-GT distractors to fill the usable page;
- target 82%–96% occupancy of the usable content box rather than stretching text or adding meaningless whitespace;
- shrink, rebalance, paginate, or regenerate when content clips or overflows.

Randomize difficult-structure placement:

- derive placement from the sample seed and record it in the canonical record;
- allow placement anywhere in the usable page when reading order, containment, and document semantics remain valid;
- for flow layouts, vary preceding sections, block order, row counts, and spacers;
- for coordinate layouts, sample constrained coordinates and reject collisions or out-of-bounds placements;
- label each placement with a normalized vertical position and a `top`, `middle`, or `bottom` band;
- cover all applicable bands across a generated batch; avoid a fixed anchor masquerading as randomness.

Do not generate a full dataset as part of normal delivery.

### 4. Smoke-test the final artifact

First create or refresh the retained review preview:

```powershell
.\scripts\run_with_env.ps1 CASE/generate.py --output-dir CASE/review/preview-output --count N --seed SEED --formats png,pdf
```

Visually inspect the representative images and record the preview command, seed, covered variants, and inspection result in `CASE/review/preview-report.json`.

Run the actual delivered entry point through:

```powershell
.\scripts\run_with_env.ps1 scripts/smoke_test_runner.py CASE/generate.py --workdir CASE --report CASE/smoke-test-report.json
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
- A4 aspect ratio and expected orientation;
- usable-page fill ratio within the configured target or a documented reference-driven exception;
- at least two distinct difficult-structure positions in smoke mode, and `top`/`middle`/`bottom` coverage in representative review previews;
- recorded position labels matching the rendered geometry.
- every confirmed priority region mapping appearing in canonical records and GT;
- option cardinality and selected-option membership for marked single-choice fields;
- absence of red annotation rectangles from generated documents unless annotation-detection output was explicitly requested.

If a required renderer cannot run, fix it or report the deliverable as blocked. Do not claim a smoke-test pass from syntax checking alone.

### 5. Deliver

Deliver only:

```text
case/
  intake.md
  references/
  priority-regions.proposed.json # when explicit annotations exist
  case_spec.json
  difficulty_spec.json
  schema.json                 # when applicable
  gt.example.json             # when applicable
  generator_config.json
  template/                   # when applicable
  review/
    preview-output/           # retained representative preview
    preview-report.json
  generate.py|generate.ps1|generate.sh
  smoke-test-report.json
```

Do not include formal bulk-generated `images/`, `gt/`, `pdf/`, or dataset output unless the user explicitly requests it. The small representative `review/preview-output/` is the required exception and must be retained for visual review.

Report the exact smoke-test command and whether temporary artifacts were cleaned.

## Explicit dataset mode

When the user explicitly requests generated samples or a formal dataset, use the existing preview, approval, generation, and validation scripts. Require approved schema/GT mappings before formal generation, render representative previews, and visually inspect them. This mode is opt-in and does not replace the default script-delivery workflow.
