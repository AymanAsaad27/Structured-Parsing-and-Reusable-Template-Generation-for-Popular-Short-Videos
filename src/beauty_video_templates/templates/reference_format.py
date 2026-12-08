"""Reviewed layout extension: explicit visual requirements, never loose fallback."""

import math

PROFILE = "presenter_pip_routine_v1"
MATERIAL_KEYS = {
    "presenter",
    "application",
    "product_front",
    "product_dispense",
    "product_rotate",
    "product_cap",
    "product_label",
}


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_format(template):
    if template.get("format_profile") != PROFILE:
        raise ValueError("Unknown reviewed video format.")
    if not isinstance(template.get("headline"), dict) or not isinstance(
        template.get("narration"), dict
    ):
        raise ValueError("Reviewed format needs headline and narration tracks.")
    lines = template["headline"].get("lines")
    if (
        not isinstance(lines, list)
        or not 1 <= len(lines) <= 4
        or any(not isinstance(x, str) or len(x) > 150 for x in lines)
    ):
        raise ValueError("Headline needs one to four short lines.")
    for field in ("top", "font_width_ratio", "line_height_ratio"):
        value = template["headline"].get(field)
        if not finite(value) or not 0.01 <= value <= 0.9:
            raise ValueError("Headline dimensions must be normalised coordinates.")
    for slot in template["slots"]:
        if slot.get("material_key") not in MATERIAL_KEYS or slot.get("layout") not in {
            "presenter_pip",
            "full_frame",
        }:
            raise ValueError("Each reviewed shot needs its visual material requirement and layout.")
        for field, low, high in [
            ("subject_scale", 0.5, 1),
            ("subject_x", 0.001, 0.4),
            ("zoom", 1, 2),
            ("translate_y", 0, 0.4),
            ("source_in", 0, 90),
            ("source_out", 0, 90),
        ]:
            if field in slot and (not finite(slot[field]) or not low <= slot[field] <= high):
                raise ValueError("Reviewed shot crop or source range is invalid.")
    layers = template.get("layers")
    if not isinstance(layers, list) or len(layers) != 1:
        raise ValueError("This reviewed format needs one application inset.")
    for layer in layers:
        if (
            layer.get("material_key") != "application"
            or not all(finite(layer.get(x)) for x in ("start", "end"))
            or not 0 <= layer["start"] < layer["end"] <= template["duration_seconds"]
        ):
            raise ValueError("Inset track timing is invalid.")
        keys = layer.get("keyframes")
        if not isinstance(keys, list) or not 1 <= len(keys) <= 20:
            raise ValueError("Inset needs bounded position keyframes.")
        previous = -1
        size = None
        for key in keys:
            time = key.get("time")
            box = key.get("box")
            if not finite(time) or time < previous or not layer["start"] <= time <= layer["end"]:
                raise ValueError("Inset keyframe times must be ordered within the track.")
            if (
                not isinstance(box, list)
                or len(box) != 4
                or any(not finite(v) or not 0 <= v <= 1 for v in box)
                or box[2] - box[0] < 0.05
                or box[3] - box[1] < 0.05
            ):
                raise ValueError("Inset boxes must be valid normalised rectangles.")
            current = (round(box[2] - box[0], 5), round(box[3] - box[1], 5))
            if size and current != size:
                raise ValueError("This format supports moving insets of constant size.")
            previous, size = time, current
    narration = template["narration"]
    if (
        narration.get("material_key") != "presenter"
        or not finite(narration.get("start"))
        or not finite(narration.get("end"))
        or not 0 <= narration["start"] < narration["end"] <= template["duration_seconds"]
    ):
        raise ValueError("Narration track timing is invalid.")
    if not finite(narration.get("subtitle_top")) or not 0 <= narration["subtitle_top"] <= 0.95:
        raise ValueError("Narration subtitle position is invalid.")
    for cue in narration.get("cues", []):
        if (
            not all(finite(cue.get(x)) for x in ("start", "end"))
            or not 0 <= cue["start"] < cue["end"] <= narration["end"]
            or not isinstance(cue.get("text"), str)
            or len(cue["text"]) > 180
        ):
            raise ValueError("Narration subtitle cue is invalid.")


def required_assignments(template, assets):
    """User-reviewed visual tags are hard constraints, including the secondary layer."""
    required = {s["material_key"] for s in template["slots"]} | {
        x["material_key"] for x in template["layers"]
    }
    indexed = {a["id"]: a for a in assets}
    resolved = {}
    for key in sorted(required):
        explicit = {
            s.get("asset_id")
            for s in template["slots"]
            if s["material_key"] == key and s.get("asset_id")
        }
        layer_explicit = {
            s.get("asset_id")
            for s in template["layers"]
            if s["material_key"] == key and s.get("asset_id")
        }
        explicit |= layer_explicit
        if len(explicit) > 1:
            raise ValueError(f"Use one consistent material for {key.replace('_', ' ')}.")
        options = (
            [indexed[x] for x in explicit if x in indexed]
            if explicit
            else [a for a in assets if key in a.get("format_tags", [])]
        )
        options = [
            a for a in options if key in a.get("format_tags", []) and a.get("kind") == "video"
        ]
        if not options:
            raise ValueError(
                f"Missing reviewed {key.replace('_', ' ')} video. Tag a matching clip in Materials; unrelated product footage cannot fill this requirement."
            )
        resolved[key] = options[0]
    return resolved
