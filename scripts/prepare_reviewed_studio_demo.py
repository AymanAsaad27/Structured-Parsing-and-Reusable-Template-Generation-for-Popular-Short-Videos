"""Build the reviewed sample from completed generations; never submit API tasks."""

import argparse
import json
from pathlib import Path

from beauty_video_templates.demo.service import Studio
from beauty_video_templates.parsing.media import metadata
from beauty_video_templates.rendering.demo_renderer import run_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "artifacts/style_rebuild"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    template = read(ROOT / "examples/generation/reference_rebuild/template.json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--music", type=Path)
    parser.add_argument("--source-analysis", type=Path)
    args = parser.parse_args()
    if not args.reference.is_file():
        raise FileNotFoundError("Choose the reviewed V005 reference file.")
    clips = WORK / "materials"
    clips.mkdir(exist_ok=True, parents=True)
    assets = []
    for key, role in [
        ("presenter", "presenter_explanation"),
        ("application", "application_demonstration"),
    ]:
        path = ROOT / f"artifacts/phase34/format-{key}-v1/pilot.mp4"
        if not path.is_file():
            raise FileNotFoundError(f"Completed {key} material is required.")
        assets.append(
            {"path": str(path), "name": f"Medicube - {key}", "role": role, "format_tags": [key]}
        )
    montage = ROOT / "artifacts/phase34/format-product_montage-v1/pilot.mp4"
    scenes = read(WORK / "montage_shots.json")["items"]
    if len(scenes) != 5:
        raise ValueError("Review the generated montage: exactly five checked shots are required.")
    for slot, scene in zip(template["slots"][1:6], scenes):
        path = clips / (slot["material_key"] + ".mp4")
        run_ffmpeg(
            [
                "-ss",
                scene["start"],
                "-i",
                montage,
                "-t",
                scene["end"] - scene["start"],
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "18",
                "-threads",
                "2",
                path,
            ]
        )
        assets.append(
            {
                "path": str(path),
                "name": "Medicube - " + slot["material_key"].replace("_", " "),
                "role": slot["role"],
                "format_tags": [slot["material_key"]],
            }
        )
    duration = metadata(Path(assets[0]["path"]))[0]["duration_seconds"]
    factor = 12.4 / duration
    # Fresh generated-voice ASR was checked against the requested dialogue. Correct
    # the recogniser's homophone 'Rapping' to the packaging spelling 'Wrapping'.
    groups = [
        (0.24, 2.66, "This is my night-routine demonstration."),
        (3.38, 5.76, "I'm using the Medicube Collagen"),
        (5.76, 7.48, "Night Wrapping Mask."),
        (8.2, 9.9, "Let's look at the texture,"),
        (10.74, 12.5, "then apply a thin layer."),
    ]
    template["narration"]["cues"] = [
        {"start": a * factor, "end": b * factor, "text": text} for a, b, text in groups
    ]
    template["narration"]["cue_provenance"] = (
        "Fresh generated narration ASR word timestamps, grouped and spelling checked against product packaging. Not source-video subtitles."
    )
    template["slots"][0].update(translate_y=0.23, subject_scale=0.85, subject_x=0.025)
    template["headline"]["font_width_ratio"] = 0.036
    template["slots"][-1].update(source_in=0, source_out=4.6, zoom=1.2)
    template["style"].update(
        pace="Long presenter + five fast handheld cuts + application",
        caption_placement="Reviewed separate headline and narration tracks",
    )
    template_path = WORK / "reviewed_template.json"
    template_path.write_text(json.dumps(template, indent=2), encoding="utf-8")
    config = {
        "reference": str(args.reference.resolve()),
        "music": str(args.music.resolve()) if args.music else None,
        "assets": assets,
        "product_name": template["variables"]["product_name"],
        "template": str(template_path),
        "note": "Reviewed source layout, actions and captions; three fresh Seedance tasks, no original face footage submitted.",
    }
    (ROOT / "artifacts/demo/preset.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    studio = Studio(ROOT / "artifacts/demo/sessions", ROOT)
    identifier = studio.create_sample()
    # Copy existing automatic source keyframes only for visual provenance in UI.
    import shutil

    if args.source_analysis:
        shutil.copytree(
            args.source_analysis, studio.directory(identifier) / "analysis", dirs_exist_ok=True
        )
    (WORK / "session_id.txt").write_text(identifier, encoding="utf-8")
    print("Reviewed sample session:", identifier)
    usage = {}
    for name in ["presenter", "application", "product_montage"]:
        status = read(ROOT / f"artifacts/phase34/format-{name}-v1/status.json")
        usage[name] = {
            "status": status["status"],
            "tokens": status.get("usage", {}).get("total_tokens"),
            "generation_seconds": 13 if name != "product_montage" else 8,
        }
    (WORK / "generation_usage.json").write_text(
        json.dumps(
            {
                "model": "doubao-seedance-2-5-260628",
                "paid_tasks": 3,
                "retries": 0,
                "tasks": usage,
                "estimated_cost_cny_at_70_per_million_tokens": sum(
                    x["tokens"] for x in usage.values()
                )
                * 0.00007,
                "invoice_verified": False,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    studio.executor.shutdown(wait=True)


if __name__ == "__main__":
    main()
