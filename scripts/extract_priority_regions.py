from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from PIL import Image, ImageFilter


@dataclass(frozen=True)
class DetectionConfig:
    min_red: int = 150
    min_red_delta: int = 55
    max_green: int = 170
    max_blue: int = 170
    close_radius: int = 3
    min_width: int = 40
    min_height: int = 20
    min_area_ratio: float = 0.001
    min_edge_coverage: float = 0.60
    edge_band: int = 8
    padding: int = 8


def build_red_mask(image: Image.Image, config: DetectionConfig) -> Image.Image:
    rgb = image.convert("RGB")
    data = bytearray(rgb.width * rgb.height)
    raw = rgb.tobytes()
    for index, offset in enumerate(range(0, len(raw), 3)):
        red, green, blue = raw[offset : offset + 3]
        if (
            red >= config.min_red
            and green <= config.max_green
            and blue <= config.max_blue
            and red - green >= config.min_red_delta
            and red - blue >= config.min_red_delta
        ):
            data[index] = 255
    return Image.frombytes("L", rgb.size, bytes(data))


def connected_component_boxes(mask: Image.Image, close_radius: int) -> list[tuple[int, int, int, int]]:
    if close_radius:
        size = close_radius * 2 + 1
        mask = mask.filter(ImageFilter.MaxFilter(size=size))
    width, height = mask.size
    active = bytearray(1 if value else 0 for value in mask.tobytes())
    boxes: list[tuple[int, int, int, int]] = []

    for start in range(width * height):
        if not active[start]:
            continue
        active[start] = 0
        stack = [start]
        x0 = x1 = start % width
        y0 = y1 = start // width
        while stack:
            index = stack.pop()
            x = index % width
            y = index // width
            if x < x0:
                x0 = x
            elif x > x1:
                x1 = x
            if y < y0:
                y0 = y
            elif y > y1:
                y1 = y
            if x and active[index - 1]:
                active[index - 1] = 0
                stack.append(index - 1)
            if x + 1 < width and active[index + 1]:
                active[index + 1] = 0
                stack.append(index + 1)
            if y and active[index - width]:
                active[index - width] = 0
                stack.append(index - width)
            if y + 1 < height and active[index + width]:
                active[index + width] = 0
                stack.append(index + width)
        boxes.append((x0, y0, x1 + 1, y1 + 1))
    return boxes


def _tighten_to_original(mask: Image.Image, box: tuple[int, int, int, int]) -> tuple[int, int, int, int] | None:
    pixels = mask.load()
    x0, y0, x1, y1 = box
    xs: list[int] = []
    ys: list[int] = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if pixels[x, y]:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def _best_horizontal_coverage(
    mask: Image.Image, x0: int, x1: int, y0: int, y1: int
) -> float:
    pixels = mask.load()
    span = max(1, x1 - x0)
    return max(
        (sum(bool(pixels[x, y]) for x in range(x0, x1)) / span for y in range(y0, y1)),
        default=0.0,
    )


def _best_vertical_coverage(
    mask: Image.Image, x0: int, x1: int, y0: int, y1: int
) -> float:
    pixels = mask.load()
    span = max(1, y1 - y0)
    return max(
        (sum(bool(pixels[x, y]) for y in range(y0, y1)) / span for x in range(x0, x1)),
        default=0.0,
    )


def edge_coverages(
    mask: Image.Image, box: tuple[int, int, int, int], edge_band: int
) -> dict[str, float]:
    x0, y0, x1, y1 = box
    band_x = min(edge_band, max(1, (x1 - x0) // 3))
    band_y = min(edge_band, max(1, (y1 - y0) // 3))
    return {
        "top": _best_horizontal_coverage(mask, x0, x1, y0, min(y1, y0 + band_y)),
        "bottom": _best_horizontal_coverage(mask, x0, x1, max(y0, y1 - band_y), y1),
        "left": _best_vertical_coverage(mask, x0, min(x1, x0 + band_x), y0, y1),
        "right": _best_vertical_coverage(mask, max(x0, x1 - band_x), x1, y0, y1),
    }


def detect_red_boxes(image: Image.Image, config: DetectionConfig) -> list[dict[str, Any]]:
    mask = build_red_mask(image, config)
    image_area = image.width * image.height
    detections: list[dict[str, Any]] = []
    for grown_box in connected_component_boxes(mask, config.close_radius):
        box = _tighten_to_original(mask, grown_box)
        if box is None:
            continue
        x0, y0, x1, y1 = box
        width = x1 - x0
        height = y1 - y0
        if width < config.min_width or height < config.min_height:
            continue
        if width * height / image_area < config.min_area_ratio:
            continue
        coverage = edge_coverages(mask, box, config.edge_band)
        if min(coverage.values()) < config.min_edge_coverage:
            continue
        detections.append({"bbox": [x0, y0, x1, y1], "edge_coverage": coverage})

    detections.sort(key=lambda item: (item["bbox"][1], item["bbox"][0]))
    return detections


def _normalized_bbox(box: list[int], width: int, height: int) -> list[float]:
    x0, y0, x1, y1 = box
    return [round(x0 / width, 6), round(y0 / height, 6), round(x1 / width, 6), round(y1 / height, 6)]


def _expanded_bbox(box: list[int], width: int, height: int, padding: int) -> list[int]:
    x0, y0, x1, y1 = box
    return [max(0, x0 - padding), max(0, y0 - padding), min(width, x1 + padding), min(height, y1 + padding)]


def _portable_path(path: Path, base: Path) -> str:
    return Path(os.path.relpath(path.resolve(), base.resolve())).as_posix()


def extract_priority_regions(
    image_path: Path,
    output_path: Path,
    crops_dir: Path,
    config: DetectionConfig,
) -> dict[str, Any]:
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    detections = detect_red_boxes(image, config)
    crops_dir.mkdir(parents=True, exist_ok=True)
    output_base = output_path.parent
    regions: list[dict[str, Any]] = []
    for index, detection in enumerate(detections, start=1):
        box = detection["bbox"]
        crop_box = _expanded_bbox(box, image.width, image.height, config.padding)
        crop_path = crops_dir / f"priority-region-{index:03d}.png"
        image.crop(tuple(crop_box)).save(crop_path)
        regions.append(
            {
                "id": f"priority-region-{index:03d}",
                "source_annotation": "red_rectangle",
                "priority": "high",
                "status": "proposed",
                "annotation_bbox_px": box,
                "annotation_bbox_normalized": _normalized_bbox(box, image.width, image.height),
                "crop_bbox_px": crop_box,
                "crop_path": _portable_path(crop_path, output_base),
                "edge_coverage": {key: round(value, 4) for key, value in detection["edge_coverage"].items()},
                "content": {
                    "status": "unresolved",
                    "field_label": None,
                    "field_type": None,
                    "options": [],
                    "selected_options": [],
                    "transcription": None,
                    "difficulties": [],
                },
            }
        )

    result = {
        "version": 1,
        "status": "proposed",
        "source_image": _portable_path(image_path, output_base),
        "image_size_px": {"width": image.width, "height": image.height},
        "detector": {"type": "red_rectangle", "config": asdict(config)},
        "priority_regions": regions,
    }
    schema_path = Path(__file__).resolve().parents[1] / "contracts" / "priority-regions.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(result)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Detect explicit red rectangle annotations and create proposed priority-region crops."
    )
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--crops-dir", type=Path)
    parser.add_argument("--padding", type=int, default=8)
    parser.add_argument("--min-edge-coverage", type=float, default=0.60)
    parser.add_argument("--fail-if-none", action="store_true")
    args = parser.parse_args()

    if not args.image.is_file():
        raise SystemExit(f"Image not found: {args.image}")
    if args.padding < 0:
        raise SystemExit("--padding must be non-negative")
    if not 0.0 < args.min_edge_coverage <= 1.0:
        raise SystemExit("--min-edge-coverage must be in (0, 1]")

    crops_dir = args.crops_dir or args.output.parent / "priority-region-crops"
    config = DetectionConfig(padding=args.padding, min_edge_coverage=args.min_edge_coverage)
    result = extract_priority_regions(args.image, args.output, crops_dir, config)
    print(json.dumps({"output": str(args.output), "regions": len(result["priority_regions"])}, ensure_ascii=False))
    if args.fail_if_none and not result["priority_regions"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
