"""Render reviewed spatial format, actions and audio from portable template tracks."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from beauty_video_templates.parsing.media import metadata
from beauty_video_templates.rendering.demo_renderer import find_font, run_ffmpeg
from beauty_video_templates.templates.reference_format import required_assignments


def text_overlay(path, template, cue=None):
    w, h = template["width"], template["height"]
    image = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(image)
    if cue is None:
        spec = template["headline"]
        bold = Path("C:/Windows/Fonts/arialbd.ttf")
        font = ImageFont.truetype(
            str(bold if bold.is_file() else find_font()),
            max(12, round(w * spec["font_width_ratio"])),
        )
        variables = {**template.get("variables", {}), **spec}
        for i, line in enumerate(spec["lines"]):
            try:
                line = line.format_map(variables)
            except KeyError as error:
                raise ValueError(f"Missing headline variable: {error.args[0]}") from error
            if draw.textlength(line, font=font) > w * 0.94:
                raise ValueError("Headline is too wide; split the product name over two lines.")
            draw.text(
                (
                    (w - draw.textlength(line, font=font)) / 2,
                    h * (spec["top"] + i * spec["line_height_ratio"]),
                ),
                line,
                font=font,
                fill="white",
                stroke_width=max(1, round(w / 500)),
                stroke_fill="black",
            )
    else:
        serif = Path("C:/Windows/Fonts/times.ttf")
        font = ImageFont.truetype(
            str(serif if serif.is_file() else find_font()), max(12, round(w * 0.033))
        )
        text = cue["text"]
        while draw.textlength(text, font=font) > w * 0.92 and font.size > 10:
            font = ImageFont.truetype(font.path, font.size - 1)
        length = draw.textlength(text, font=font)
        top = h * template["narration"]["subtitle_top"]
        draw.rectangle(
            ((w - length) / 2 - 5, top - 2, (w + length) / 2 + 5, top + font.size * 1.25),
            fill="white",
        )
        draw.text(((w - length) / 2, top), text, font=font, fill="black")
    image.save(path)


def position_expression(keys, axis, scale):
    expression = str(round(keys[-1]["box"][axis] * scale, 4))
    for left, right in reversed(list(zip(keys, keys[1:]))):
        a, b = left["time"], right["time"]
        x, y = left["box"][axis] * scale, right["box"][axis] * scale
        value = f"{x}+({y - x})*clip((t-{a})/{max(b - a, 1e-6)},0,1)"
        expression = f"if(lt(t,{b}),{value},{expression})"
    return expression


def comparison_video(reference, result, directory, fps, count):
    label = Image.new("RGBA", (720, 50), (14, 18, 29, 230))
    draw = ImageDraw.Draw(label)
    font = ImageFont.truetype(str(find_font()), 19)
    draw.text((18, 12), "REFERENCE", font=font, fill="white")
    draw.text((378, 12), "NEW PRODUCT VIDEO", font=font, fill="white")
    banner = directory / "comparison_label.png"
    label.save(banner)
    run_ffmpeg(
        [
            "-i",
            reference,
            "-i",
            result,
            "-loop",
            "1",
            "-i",
            banner,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            f"[0:v]scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},setpts=PTS-STARTPTS[a];[1:v]scale=360:640,setsar=1,fps={fps},setpts=PTS-STARTPTS[b];[a][b]hstack=shortest=1[j];[j][2:v]overlay=0:0:shortest=1,format=yuv420p[out]",
            "-map",
            "[out]",
            "-map",
            "1:a?",
            "-frames:v",
            count,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-threads",
            "2",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-t",
            count / fps,
            "-movflags",
            "+faststart",
            directory / "comparison.mp4",
        ]
    )


def render_reference_format(
    template,
    assignments,
    assets,
    output_dir,
    *,
    music=None,
    captions=True,
    reference=None,
    progress=None,
):
    from beauty_video_templates.templates.demo_template import validate_template

    validate_template(template)
    if len(assignments) != len(template["slots"]) or any(
        s["id"] != a["slot_id"] for s, a in zip(template["slots"], assignments)
    ):
        raise ValueError("Each reviewed shot needs exactly one corresponding assignment.")
    resolved = required_assignments(template, assets)
    by_id = {a["id"]: a for a in assets}
    if any(
        choice["asset_id"] != resolved[slot["material_key"]]["id"]
        for slot, choice in zip(template["slots"], assignments)
    ):
        raise ValueError("Assignments must satisfy the reviewed visual requirements.")
    progress = progress or (lambda *_: None)
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    w, h, fps = template["width"], template["height"], template["fps"]
    headline = directory / "headline.png"
    text_overlay(headline, template)
    edits = []
    for index, (slot, choice) in enumerate(zip(template["slots"], assignments)):
        asset = by_id[choice["asset_id"]]
        count = round(slot["end"] * fps) - round(slot["start"] * fps)
        duration = count / fps
        source_in = slot.get("source_in", 0)
        source_out = slot.get("source_out", asset["duration_seconds"])
        if not 0 <= source_in < source_out <= asset["duration_seconds"] + 0.05:
            raise ValueError("Selected clip is too short for the reviewed source range.")
        factor = duration / (source_out - source_in)
        args = ["-i", asset["path"]]
        filters = [
            f"[0:v]trim=start={source_in}:end={source_out},setpts=(PTS-STARTPTS)*{factor},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps}[base]"
        ]
        inputs = 1
        base = "base"
        if slot.get("subject_scale", 1) < 1:
            sw, sh = (
                2 * round(w * slot["subject_scale"] / 2),
                2 * round(h * slot["subject_scale"] / 2),
            )
            left = round(w * slot.get("subject_x", 0.025))
            right = w - sw - left
            if left < 1 or right < 1:
                raise ValueError("Reviewed presenter placement needs visible side margins.")
            filters += [
                f"[base]scale={sw}:{sh},split=3[subject][edgeleft][edgeright];[edgeleft]crop=2:{sh}:0:0,scale={left}:{sh}[left];[edgeright]crop=2:{sh}:{sw - 2}:0,scale={right}:{sh}[right];[left][subject][right]hstack=inputs=3[reframed]"
            ]
            base = "reframed"
        if slot.get("zoom", 1) != 1:
            zoom = slot["zoom"]
            filters += [
                f"[base]scale={2 * round(w * zoom / 2)}:{2 * round(h * zoom / 2)},crop={w}:{h}[zoomed]"
            ]
            base = "zoomed"
        if slot.get("translate_y", 0):
            shift = round(slot["translate_y"] * h)
            # Extend the plain upper wall from the clip itself, rather than
            # introducing a conspicuous flat-colour band above the presenter.
            filters += [
                f"[{base}]split[subject][wall];[wall]crop={w}:2:0:0,scale={w}:{h}[background];[background][subject]overlay=0:{shift}[placed]"
            ]
            base = "placed"
        if slot["layout"] == "presenter_pip":
            layer = template["layers"][0]
            if abs(layer["start"] - slot["start"]) > 1e-5 or abs(layer["end"] - slot["end"]) > 1e-5:
                raise ValueError("Inset track must span the presenter shot.")
            inset = resolved[layer["material_key"]]
            args += ["-i", inset["path"]]
            inputs += 1
            box = layer["keyframes"][0]["box"]
            iw = 2 * round((box[2] - box[0]) * w / 2)
            ih = 2 * round((box[3] - box[1]) * h / 2)
            filters += [
                f"[1:v]setpts=(PTS-STARTPTS)*{duration / inset['duration_seconds']},scale={iw}:{ih}:force_original_aspect_ratio=increase,crop={iw}:{ih},setsar=1,fps={fps}[inset]"
            ]
            x = position_expression(layer["keyframes"], 0, w)
            y = position_expression(layer["keyframes"], 1, h)
            filters += [f"[{base}][inset]overlay=x='{x}':y='{y}':shortest=1[pip]"]
            base = "pip"
        if captions:
            args += ["-loop", "1", "-i", headline]
            filters += [f"[{base}][{inputs}:v]overlay=0:0:shortest=1[headline]"]
            base = "headline"
            inputs += 1
            for n, cue in enumerate(template["narration"].get("cues", [])):
                if cue["start"] >= slot["end"] or cue["end"] <= slot["start"]:
                    continue
                overlay = directory / f"subtitle_{index}_{n}.png"
                text_overlay(overlay, template, cue)
                args += ["-loop", "1", "-i", overlay]
                filters += [
                    f"[{base}][{inputs}:v]overlay=0:0:enable='gte(t,{max(0, cue['start'] - slot['start'])})*lt(t,{cue['end'] - slot['start']})'[sub{n}]"
                ]
                base = f"sub{n}"
                inputs += 1
        filters += [f"[{base}]format=yuv420p[out]"]
        segment = directory / f"segment_{index:03}.mp4"
        run_ffmpeg(
            [
                *args,
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[out]",
                "-an",
                "-frames:v",
                count,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "19",
                "-threads",
                "2",
                segment,
            ]
        )
        edits.append(
            {
                **choice,
                "start": slot["start"],
                "end": slot["end"],
                "frames": count,
                "material_key": slot["material_key"],
                "layout": slot["layout"],
                "action_requirement": slot["action"],
                "source_in": source_in,
                "source_out": source_out,
                "playback_rate": 1 / factor,
                "looped": False,
                "frozen_extension_seconds": 0,
            }
        )
        progress(
            10 + int((index + 1) * 65 / len(assignments)), f"Compositing reviewed shot {index + 1}"
        )
    (directory / "concat.txt").write_text(
        "\n".join(f"file 'segment_{i:03}.mp4'" for i in range(len(edits))), encoding="utf-8"
    )
    picture = directory / "picture.mp4"
    run_ffmpeg(
        ["-f", "concat", "-safe", "1", "-i", directory / "concat.txt", "-c", "copy", picture]
    )
    narrator = resolved[template["narration"]["material_key"]]
    voice_length = template["narration"]["end"] - template["narration"]["start"]
    import av

    with av.open(narrator["path"]) as container:
        if not container.streams.audio:
            raise ValueError("Presenter material needs its generated narration audio.")
    rate = narrator["duration_seconds"] / voice_length
    args = ["-i", picture, "-i", narrator["path"]]
    af = f"[1:a]atempo={rate},atrim=duration={voice_length},asetpts=PTS-STARTPTS,loudnorm=I=-16:TP=-2:LRA=7,apad[voice]"
    if music:
        args += ["-stream_loop", "-1", "-i", music]
        af += ";[2:a]loudnorm=I=-32:TP=-4:LRA=7[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0[a]"
    else:
        af += ";[voice]anull[a]"
    total = sum(x["frames"] for x in edits)
    result = directory / "result.mp4"
    run_ffmpeg(
        [
            *args,
            "-filter_complex",
            af,
            "-map",
            "0:v",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-profile:v",
            "main",
            "-level:v",
            "3.1",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-threads",
            "2",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-b:a",
            "160k",
            "-t",
            total / fps,
            "-movflags",
            "+faststart",
            result,
        ]
    )
    actual, _, count = metadata(result)
    if count != total:
        raise RuntimeError("Reviewed output frame count differs from its template.")
    # Some embedded browsers decode HEVC source clips but lack H.264 playback.
    # Keep the interoperable MP4 download and offer an open-codec browser preview.
    progress(85, "Preparing the browser preview")
    run_ffmpeg(
        [
            "-i",
            result,
            "-c:v",
            "libvpx-vp9",
            "-crf",
            "32",
            "-b:v",
            "0",
            "-cpu-used",
            "4",
            "-row-mt",
            "1",
            "-threads",
            "2",
            "-c:a",
            "libopus",
            "-b:a",
            "128k",
            "-ar",
            "48000",
            directory / "result.webm",
        ]
    )
    if reference:
        progress(90, "Building the format comparison")
        comparison_video(reference, result, directory, fps, total)
    report = {
        "duration_seconds": actual["duration_seconds"],
        "expected_duration_seconds": total / fps,
        "frames": count,
        "width": w,
        "height": h,
        "fps": fps,
        "timing_error_seconds": abs(actual["duration_seconds"] - total / fps),
        "unique_materials": len({a["id"] for a in resolved.values()}),
        "boundary_agreement": None,
        "audio": "new generated presenter voice and supplied music"
        if music
        else "new generated presenter voice",
        "reference_audio_reused": False,
        "transition_policy": "hard cuts",
        "semantic_status": "reviewed format and explicit visual material tags; not fully automatic semantic extraction",
        "format_profile": template["format_profile"],
        "layers": template["layers"],
        "edits": edits,
        "warnings": template.get("adaptations", []),
        "visual_fidelity_score": None,
        "visual_fidelity_note": "No validated numerical style-similarity score; review the synchronized comparison.",
    }
    for name, data in [("evidence.json", report), ("template.json", template)]:
        (directory / name).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return report
