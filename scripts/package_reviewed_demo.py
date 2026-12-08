"""Assemble a local presentation handoff; excludes credentials and signed URLs."""

import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

from beauty_video_templates.parsing.media import frame, prepare_frames

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "Beauty_Reference_Matched_Demo"


def main():
    work = ROOT / "artifacts/style_rebuild"
    sid = (work / "session_id.txt").read_text().strip()
    data = json.loads(
        (ROOT / f"artifacts/demo/sessions/{sid}/session.json").read_text(encoding="utf-8")
    )
    render = ROOT / f"artifacts/demo/sessions/{sid}/renders" / data["last_render"]["id"]
    OUT.mkdir(exist_ok=True)
    for source, target in [
        ("result.mp4", "Medicube_Template_Remake.mp4"),
        ("result.webm", "Medicube_Browser_Preview.webm"),
        ("comparison.mp4", "Reference_vs_Medicube.mp4"),
        ("template.json", "Reusable_Template.json"),
        ("evidence.json", "Render_Evidence.json"),
    ]:
        shutil.copyfile(render / source, OUT / target)
    media = OUT / "sample_media"
    media.mkdir(exist_ok=True)
    shutil.copyfile(data["reference"]["path"], media / "Reference_V005.mp4")
    assets = []
    for asset in data["assets"]:
        key = asset["format_tags"][0]
        shutil.copyfile(asset["path"], media / (key + ".mp4"))
        assets.append(
            {
                "file": "sample_media/" + key + ".mp4",
                "role": asset["role"],
                "format_tags": asset["format_tags"],
            }
        )
    if data["music"]:
        shutil.copyfile(data["music"]["path"], media / "Music.mp3")
    (OUT / "Material_Manifest.json").write_text(
        json.dumps(
            {
                "reference": "sample_media/Reference_V005.mp4",
                "music": "sample_media/Music.mp3" if data["music"] else None,
                "template": "Reusable_Template.json",
                "assets": assets,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    for name in ["generation_usage.json", "presenter_asr.json", "montage_shots.json"]:
        shutil.copyfile(work / name, OUT / name)
    requests = OUT / "generation_plan"
    shutil.copytree(ROOT / "examples/generation/reference_rebuild", requests, dirs_exist_ok=True)
    times = [0.5, 6, 10, 12.8, 13.9, 16, 18.4, 21]
    prepare_frames(render / "comparison.mp4", times)
    sheet = Image.new("RGB", (1920, 916), "#151a20")
    draw = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        image = Image.fromarray(frame(render / "comparison.mp4", t, width=720)[:, :, ::-1])
        image.resize((480, 427)).save(
            OUT / f"comparison_{str(t).replace('.', '_')}.jpg", quality=92
        )
        x, y = (i % 4) * 480, (i // 4) * 458
        sheet.paste(image.resize((480, 427)), (x, y + 29))
        draw.text((x + 7, y + 8), f"{t}s - reference / template output", fill="white")
    sheet.save(OUT / "Comparison_Storyboard.jpg", quality=92)
    (OUT / "README.txt").write_text(
        f"""REFERENCE FORMAT REMAKE - 28 November 2026

Open Reference_vs_Medicube.mp4 for the synchronized lab comparison.
Medicube_Template_Remake.mp4 is the new product video; the WebM is a browser fallback.
The source is shown only in the comparison, never inside the new product video.

Live studio on this computer:
http://127.0.0.1:8765/?session={sid}
If stopped, launch Start_Studio.bat from the repository, then open that link.
Use Presentation view and Play both together. The source panel is muted.

What changed: exact 30 fps timing, talking presenter, moving application inset,
five handheld product shots, face application, outlined headline and new-voice subtitles.
Three Seedance tasks, no paid retries, 737,100 API-reported tokens; estimated 51.60 CNY
at 70 CNY/million tokens. Final billed amount has not been checked.

This is ONE assistant-reviewed format example. Source cuts were automatic; spatial
layout/actions/caption design were inspected and encoded by the assistant. Independent
lab review is pending. Arbitrary uploaded videos still need semantic/layout review.
Different actors, detailed motion and lighting remain; the multi-product source is
adapted to one Medicube tube. Do not describe the remake as an exact visual copy.

Reuse: import Reusable_Template.json in a new studio session; upload sample_media
clips and tag them as listed in Material_Manifest.json. Rendering needs no paid API call.
The same application material fills both inset and ending. Matching required visuals
is mandatory. For a different product, update headline variables, narration, prompts,
product reference image and materials together. Generation is an explicit separate step.

Report is a working draft for Ayman/lab review before sharing. This demo advances
Phases 3/4; it does not close Phase 2 evaluation or the full template/video targets.
""",
        encoding="utf-8",
    )
    print("Presentation handoff:", OUT)


if __name__ == "__main__":
    main()
