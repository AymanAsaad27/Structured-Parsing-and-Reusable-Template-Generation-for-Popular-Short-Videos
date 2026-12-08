"""Local generation review sheets and fresh narration alignment; no paid calls."""

import json
from pathlib import Path

from PIL import Image, ImageDraw

from beauty_video_templates.parsing.media import frame, metadata, prepare_frames

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/style_rebuild"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ["presenter", "application", "product_montage"]:
        path = ROOT / f"artifacts/phase34/format-{name}-v1/pilot.mp4"
        if not path.is_file():
            print(name, "not downloaded")
            continue
        info, fps, count = metadata(path)
        times = (
            [0.5, 2, 4, 6, 8, 10, 12]
            if name != "product_montage"
            else [0.4, 1.4, 2.2, 3, 3.8, 4.6, 5.4, 6.2, 7, 7.7]
        )
        times = [x for x in times if x < info["duration_seconds"]]
        prepare_frames(path, times)
        sheet = Image.new("RGB", (220 * len(times), 422), "#161a20")
        draw = ImageDraw.Draw(sheet)
        for i, t in enumerate(times):
            image = Image.fromarray(frame(path, t)[:, :, ::-1]).resize((220, 391))
            sheet.paste(image, (i * 220, 28))
            draw.text((i * 220 + 5, 7), f"{name} {t}s", fill="white")
        sheet.save(OUT / f"{name}_audit.jpg", quality=88)
        print(name, info["duration_seconds"], fps, count)
    presenter = ROOT / "artifacts/phase34/format-presenter-v1/pilot.mp4"
    if presenter.is_file() and not (OUT / "presenter_asr.json").is_file():
        from beauty_video_templates.parsing.backends import asr

        result = asr(
            presenter, model="tiny", beam_size=3, language="en", condition_on_previous_text=False
        )
        (OUT / "presenter_asr.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print("Narration:", " ".join(x["text"] for x in result["items"]))
    montage = ROOT / "artifacts/phase34/format-product_montage-v1/pilot.mp4"
    if montage.is_file():
        from beauty_video_templates.parsing.backends import shots

        result = shots(montage, backend="adaptive")
        (OUT / "montage_shots.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print("Generated montage cuts:", [(s["start"], s["end"]) for s in result["items"]])


if __name__ == "__main__":
    main()
