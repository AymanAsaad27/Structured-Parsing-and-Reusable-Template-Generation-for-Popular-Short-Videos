"""Spatial coverage and a real layered/audio export, without paid generation."""

import copy
import json
from pathlib import Path

import pytest

pytest.importorskip("PIL")
pytest.importorskip("av")
pytest.importorskip("cv2")
pytest.importorskip("imageio_ffmpeg")
from beauty_video_templates.matching.demo_matcher import assign_materials
from beauty_video_templates.parsing.media import frame
from beauty_video_templates.rendering.demo_renderer import render_demo, run_ffmpeg
from beauty_video_templates.templates.demo_template import validate_template
from beauty_video_templates.templates.reference_format import required_assignments


def template():
    return json.loads(
        (
            Path(__file__).parents[1] / "examples/generation/reference_rebuild/template.json"
        ).read_text(encoding="utf-8")
    )


def test_visual_requirements_reject_unrelated_and_wrong_manual_material():
    t = template()
    with pytest.raises(ValueError, match="Missing reviewed"):
        required_assignments(t, [{"id": "hero", "kind": "video", "format_tags": []}])
    assets = [
        {"id": key, "name": key, "kind": "video", "format_tags": [key]}
        for key in {s["material_key"] for s in t["slots"]}
    ]
    assert len(assign_materials(t, assets)) == 7
    altered = copy.deepcopy(t)
    altered["slots"][0]["asset_id"] = "product_front"
    with pytest.raises(ValueError, match="presenter"):
        required_assignments(altered, assets)
    # Secondary layers are checked even when not used as a full-frame slot.
    t["slots"] = [t["slots"][0]]
    with pytest.raises(ValueError, match="application"):
        required_assignments(t, [assets[[a["id"] for a in assets].index("presenter")]])


def test_layout_validation_rejects_unbounded_tracks():
    t = template()
    validate_template(t)
    for field, value in [("time", float("nan")), ("box", [0.8, 0.3, 0.2, 0.6])]:
        bad = copy.deepcopy(t)
        bad["layers"][0]["keyframes"][0][field] = value
        with pytest.raises(ValueError):
            validate_template(bad)
    bad = copy.deepcopy(t)
    bad["slots"][0]["zoom"] = 500
    with pytest.raises(ValueError):
        validate_template(bad)


def test_real_layered_export_has_inset_geometry_audio_and_exact_cuts(tmp_path):
    import av

    t = template()
    t.update(width=360, height=640, duration_seconds=2)
    t["slots"] = [t["slots"][0], t["slots"][-1]]
    t["slots"][0].update(start=0, end=1)
    t["slots"][0].update(subject_scale=0.85, subject_x=0.025, translate_y=0.23)
    t["slots"][1].update(start=1, end=2)
    t["layers"][0].update(
        start=0,
        end=1,
        keyframes=[
            {"time": 0, "box": [0.65, 0.33, 0.9, 0.66]},
            {"time": 1, "box": [0.65, 0.33, 0.9, 0.66]},
        ],
    )
    t["narration"].update(
        start=0, end=1, cues=[{"start": 0.1, "end": 0.8, "text": "New generated voice"}]
    )
    assets = []
    for key, colour in [("presenter", "red"), ("application", "lime")]:
        path = tmp_path / (key + ".mp4")
        run_ffmpeg(
            [
                "-f",
                "lavfi",
                "-i",
                f"color=c={colour}:s=180x320:r=30:d=1",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=1",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-shortest",
                path,
            ]
        )
        assets.append(
            {
                "id": key,
                "name": key,
                "kind": "video",
                "path": str(path),
                "duration_seconds": 1,
                "format_tags": [key],
            }
        )
    report = render_demo(t, assign_materials(t, assets), assets, tmp_path / "render")
    assert report["frames"] == 60
    assert report["fps"] == 30
    assert report["timing_error_seconds"] == 0
    assert report["reference_audio_reused"] is False
    assert report["edits"][1]["start"] == 1
    assert report["visual_fidelity_score"] is None
    path = tmp_path / "render/result.mp4"
    first = frame(path, 0.5, width=360)
    # BGR: green inset inside red main picture, then full green second shot.
    assert first[300, 270, 1] > 200 and first[300, 270, 2] < 40
    assert first[450, 60, 2] > 200 and first[450, 60, 1] < 40
    second = frame(path, 1.5, width=360)
    assert second[450, 60, 1] > 200 and second[450, 60, 2] < 40
    with av.open(str(path)) as opened:
        assert len(opened.streams.audio) == 1
