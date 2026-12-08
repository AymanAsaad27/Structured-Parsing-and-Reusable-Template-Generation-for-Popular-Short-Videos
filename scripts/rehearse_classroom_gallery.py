"""Exercise gallery selection, live analysis, rendering and downloadable results."""

import argparse
import json
import shutil
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="*")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument(
        "--preview", action="store_true", help="Rehearse the faster classroom export size"
    )
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    session = requests.Session()
    session.trust_env = False
    session.headers["X-Demo-Client"] = "1"

    def call(method, path, **kwargs):
        response = session.request(method, base + path, timeout=60, **kwargs)
        response.raise_for_status()
        return response.json()

    def wait(job_id):
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            status = call("GET", f"/api/jobs/{job_id}")
            if status["status"] == "succeeded":
                return
            if status["status"] == "failed":
                raise RuntimeError(status["message"])
            time.sleep(1)
        raise TimeoutError(f"Job {job_id} did not finish in four minutes")

    exports = ROOT.parent / "Beauty_Classroom_Demo"
    exports.mkdir(exist_ok=True)
    gallery = call("GET", "/api/gallery")
    for sample in gallery:
        key = sample["id"]
        if args.samples and key not in args.samples:
            continue
        d = call("POST", f"/api/gallery/{key}")
        sid = d["id"]
        assert d["template"] is None
        path = f"/api/sessions/{sid}"
        t = time.monotonic()
        wait(
            call("POST", path + "/analyse", json={"read_text": False, "detect_beats": False})[
                "job_id"
            ]
        )
        d = call("GET", path)
        template = d["template"]
        assert template["provenance"].get("analysis_status"), (key, d["warnings"])
        print(
            key,
            "live analysis",
            len(template["slots"]),
            "shots",
            round(time.monotonic() - t, 1),
            "s",
            flush=True,
        )
        if args.preview:
            template.update(width=360, height=640)
        t = time.monotonic()
        wait(
            call(
                "POST",
                path + "/render",
                json={"template": template, "product_name": d["product_name"]},
            )["job_id"]
        )
        d = call("GET", path)
        render = d["last_render"]
        target = exports / key
        target.mkdir(exist_ok=True)
        for name, field in {
            "Medicube.mp4": "download_video_url",
            "Reference_vs_Medicube.mp4": "comparison_url",
            "Reusable_Template.json": "template_url",
            "Render_Evidence.json": "evidence_url",
        }.items():
            with session.get(base + render[field], timeout=60, stream=True) as response:
                response.raise_for_status()
                with (target / name).open("wb") as file:
                    shutil.copyfileobj(response.raw, file)
        (target / "session.json").write_text(
            json.dumps({"url": base + "/?session=" + sid}, indent=2), encoding="utf-8"
        )
        print(
            key,
            "rendered",
            render["evidence"]["frames"],
            "frames in",
            round(time.monotonic() - t, 1),
            "s",
            base + "/?session=" + sid,
            flush=True,
        )


if __name__ == "__main__":
    main()
