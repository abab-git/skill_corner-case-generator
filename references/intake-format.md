# Intake Markdown format

Use a short Markdown brief when the user already knows the corner case, GT, or desired generator behavior. Content may be written in any language, but keep the level-two headings below unchanged so `scripts/check_intake.py` can validate the file.

Only `## Difficulties` is required. All other sections are optional. Use `## Priority Regions` when a reference contains explicit red rectangles or the user otherwise marks content for priority handling. Omit unknown sections instead of guessing.

````markdown
# Corner Case Brief

## References

- `invoice-1.png`: dense table with handwritten corrections
- `invoice-2.png`: same form with a second page

## Priority Regions

- Annotation: red rectangle
  - Region ID: `priority-region-001`
  - Field label: `营养状况`
  - Field type: single choice
  - Options: `良`, `中`, `差`
  - Selected option: `良`
  - Must enter GT: yes
  - Render annotation in generated documents: no

## Difficulties

- `dynamic-lines`: line items have variable row counts.
  - Include: item name, quantity, unit price, amount
  - Exclude: logo, footer, operator ID
  - Variations: 1 row, many rows, wrapped item name
- `cross-page-total`: the final total may appear only on page 2.
  - GT paths: `invoice.lines[]`, `invoice.total`

## GT Example

```json
{
  "invoice": {
    "lines": [
      {"name": "example", "quantity": 2, "unit_price": 3.5, "amount": 7.0}
    ],
    "total": 7.0
  }
}
```

## GT Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object"
}
```

## Generator

- Count: 150
- Seed: 20260730
- Required variants: short table, long table, wrapped text, page break
- Distributions: long tables 20%; wrapped text 30%
- Rendering: HTML/CSS to PNG and PDF
- Page: A4 portrait, 150 DPI
- Fill target: 82%-96% of usable content area
- Difficulty placement: seeded constrained random; cover top, middle, bottom

## Deliverable

- Type: python
- Entry point: `generate.py`
- Formats: png,pdf

## Exclusions

- Do not copy names, IDs, addresses, or signatures from the references.
````

Interpretation rules:

- Treat a user-drawn red rectangle as an explicit high-priority annotation, not as business document content.
- Record automatically detected geometry and image-derived semantics as proposed until the user confirms them.
- Inspect the marked crop and its full-page context. Capture the field label, field type, complete option set, selected option or transcription, GT path, and overlap/handwriting/table-line difficulties.
- Require confirmed priority-region content to enter the canonical record and GT unless explicitly excluded. Do not reproduce the red rectangle in generated documents unless annotation detection is the requested task.
- Treat each item under `Difficulties` as a user-defined target, not an image-derived proposal.
- Treat `GT Example` as the intended output shape.
- Treat `GT Schema` as authoritative when supplied; report any conflict with the example.
- Treat `Generator` as constraints and coverage goals, not suggestions.
- Default omitted page settings to A4 portrait, a well-filled usable page, and seeded randomized difficult-structure placement.
- `Deliverable` type must be `python`, `pwsh`, or `bash`.
- Ask about a missing value only when it blocks a runnable implementation.
