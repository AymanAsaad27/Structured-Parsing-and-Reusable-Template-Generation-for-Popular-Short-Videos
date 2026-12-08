"""Register classroom references and checked Seedance material ranges."""

import argparse
import json
from pathlib import Path

from PIL import Image

from beauty_video_templates.demo.service import file_hash
from beauty_video_templates.parsing.backends import shots
from beauty_video_templates.parsing.media import frame, metadata, prepare_frames
from beauty_video_templates.rendering.demo_renderer import run_ffmpeg
from beauty_video_templates.templates.demo_template import validate_template

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "artifacts/classroom"
PRODUCT = "Medicube Collagen Night Wrapping Mask"
SAMPLES = {
    "V005": ("Presenter + inset", "Talking head, handheld cuts, application"),
    "V008": ("Tabletop showcase", "Handheld product views and longer holds"),
    "V012": ("Routine tutorial", "Product reveal, application, finishing shot"),
    "V016": ("Rapid detail montage", "Quick changes between face and texture"),
    "V020": ("Profile application", "Side angles and close cheek framing"),
}
ROLES = {
    "front": ("product_introduction", "Show the product front"),
    "detail": ("detail_cutaway", "Frame a tight product or skin detail"),
    "prep": ("texture_demonstration", "Dispense the mask or show its texture"),
    "apply": ("application_demonstration", "Apply or spread the mask on the face"),
    "angle": ("detail_cutaway", "Show the face from a side or three-quarter angle"),
    "finish": ("detail_cutaway", "Pause on the face after application"),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def source_cuts(reference, key):
    path = WORK / f"{key}_cuts.json"
    if not path.is_file():
        write(path, shots(reference))
    return load(path)["items"]


def prepare_template(key, reference, review, source):
    info, source_fps, _ = metadata(reference)
    fps = 30 if abs(source_fps - 30) < 0.05 else 24
    slots = []
    cuts = source_cuts(reference, key)
    if len(cuts) != len(review["slots"]):
        raise ValueError(f"{key} cut count does not match the reviewed assignment list.")
    for index, (cut, material) in enumerate(zip(cuts, review["slots"])):
        role, action = ROLES[review["materials"][material]["role"]]
        slots.append(
            {
                "id": f"s{index + 1:03}",
                "start": round(cut["start"] * fps) / fps,
                "end": round(cut["end"] * fps) / fps,
                "role": role,
                "role_source": "Reviewed classroom profile",
                "action": action,
                "caption": review["headline"]
                if review.get("persistent_headline") or index < 5
                else "",
                "caption_box": [0.07, review["caption_y"], 0.93, review["caption_y"] + 0.10],
                "prepared_material": material,
                "material_offset_fraction": [0.24, 0.55, 0.76][index % 3],
            }
        )
    template = {
        "schema_version": "1.0-demo",
        "template_id": f"classroom-{key}",
        "width": 720,
        "height": 1280,
        "fps": fps,
        "duration_seconds": slots[-1]["end"],
        "slots": slots,
        "classroom_review": True,
        "style": {
            "pace": SAMPLES[key][1],
            "caption_design": "outlined",
            "caption_placement": "Reviewed reference position",
            "palette": ["#e5ded8"],
        },
        "provenance": {
            "reference": reference.name,
            "review_status": "Assistant-reviewed action and material profile",
            "source_duration": info["duration_seconds"],
        },
    }
    validate_template(template)
    target = WORK / f"{key}_template.json"
    write(target, template)
    assets = []
    for name, spec in review["materials"].items():
        start, end = spec["range"]
        clip = WORK / "materials" / f"{key}-{name}.mp4"
        clip.parent.mkdir(exist_ok=True)
        run_ffmpeg(
            [
                "-ss",
                start,
                "-i",
                source,
                "-t",
                end - start,
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-threads",
                2,
                clip,
            ]
        )
        assets.append(
            {
                "path": str(clip),
                "name": spec["name"],
                "material_key": name,
                "role": ROLES[spec["role"]][0],
            }
        )
    return target, assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--references", type=Path)
    args = parser.parse_args()
    paths = (
        load(WORK / "paths.json")
        if not args.references
        else {key: str(next(args.references.glob(f"{key}_*.mp4")).resolve()) for key in SAMPLES}
    )
    seed = load(ROOT / "artifacts/demo/preset.json")
    review_path = WORK / "reviewed_materials.json"
    if not review_path.is_file():
        review_path = ROOT / "examples/generation/classroom/reviewed_materials.json"
    reviewed = load(review_path) if review_path.is_file() else {}
    entries = []
    for key, (title, description) in SAMPLES.items():
        reference = Path(paths[key]).resolve()
        cuts = source_cuts(reference, key)
        duration = metadata(reference)[0]["duration_seconds"]
        poster = WORK / f"{key}_poster.jpg"
        if not poster.is_file():
            t = cuts[0]["end"] * 0.7
            prepare_frames(reference, [t])
            Image.fromarray(frame(reference, t, 480)[:, :, ::-1]).save(poster, quality=89)
        entry = {
            "id": key,
            "title": title,
            "description": description,
            "duration": duration,
            "poster": str(poster),
            "reference": str(reference),
            "reference_sha256": file_hash(reference),
            "product_name": PRODUCT,
            "assets": [],
        }
        if key == "V005":
            entry.update({k: seed[k] for k in ("template", "assets", "music")})
        elif key in reviewed:
            video = ROOT / "artifacts/phase34" / f"classroom-{key}" / "pilot.mp4"
            if video.is_file():
                template, assets = prepare_template(key, reference, reviewed[key], video)
                entry.update(template=str(template), assets=assets, music=seed.get("music"))
        entries.append(entry)
    write(WORK / "gallery.json", entries)
    print("Gallery ready:", [(entry["id"], len(entry["assets"])) for entry in entries])


if __name__ == "__main__":
    main()
