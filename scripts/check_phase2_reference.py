"""Check a reviewed Phase 2 JSON reference before batch annotation."""

import argparse
import json
import math
from pathlib import Path

from jsonschema import ValidationError

from beauty_video_templates.contracts import validate_result
from beauty_video_templates.evaluation.runner import evaluate


def check_reference(reference, module, video_id):
    validate_result(reference)
    if reference["module"] != module or reference["video"]["id"] != video_id:
        raise ValueError(f"Expected module {module!r} and video.id {video_id!r}.")
    for index, item in enumerate(reference["items"]):
        where = f"items[{index}]"
        if module == "beats":
            if "time" not in item:
                raise ValueError(f"{where} needs time in seconds.")
            continue
        if "start" not in item or "end" not in item:
            raise ValueError(f"{where} needs start and end in seconds.")
        if not isinstance(item.get("text"), str) or not item["text"].strip():
            raise ValueError(f"{where} needs nonempty text.")
        if module != "ocr":
            continue
        box = item.get("bbox")
        if (
            not isinstance(box, list)
            or len(box) != 4
            or not all(type(v) in (int, float) and 0 <= v <= 1 for v in box)
            or not (box[0] < box[2] and box[1] < box[3])
        ):
            raise ValueError(f"{where}.bbox needs normalized [x0, y0, x1, y1] with positive area.")
        sample_time = item.get("sample_time", item["start"])
        if (
            type(sample_time) not in (int, float)
            or not math.isfinite(sample_time)
            or not 0 <= sample_time <= reference["video"]["duration_seconds"]
        ):
            raise ValueError(f"{where}.sample_time must be on the source timeline.")
    return evaluate(reference, reference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--module", required=True, choices=["ocr", "asr", "beats"])
    parser.add_argument("--video-id", required=True, help="Exact source filename stem")
    args = parser.parse_args()
    try:
        reference = json.loads(args.reference.read_text(encoding="utf-8"))
        check_reference(reference, args.module, args.video_id)
    except (OSError, ValueError, ValidationError) as error:
        parser.exit(1, f"FAIL: {error}\n")
    print(f"PASS: {args.module} {args.video_id}, {len(reference['items'])} items.")
    print("Schema and evaluator readability only. No model accuracy was measured.")


if __name__ == "__main__":
    main()
