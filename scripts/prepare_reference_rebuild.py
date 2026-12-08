"""Compile a reviewed reference format into portable template and paid-task inputs.

This script is offline: submission is an explicit separate operation.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "examples/generation/reference_rebuild"
PRODUCT = "Medicube Collagen Night Wrapping Mask"
PRODUCT_IMAGE = "https://cdn.shopify.com/s/files/1/0156/3905/2336/files/00_6d878aff-381d-4cd6-b9e1-d8b924225025.jpg?v=1766713832"


def build():
    frames = [0, 372, 403, 434, 464, 498, 534, 672]
    descriptions = [
        (
            "presenter_explanation",
            "presenter",
            "Medium-close adult male, chest and face visible; speaks to camera, looks down, lifts product tube to chest. Warm beige wall, grey-blue V-neck, dark red headband.",
            "presenter_pip",
        ),
        (
            "product_introduction",
            "product_front",
            "Handheld product tube, front label facing camera, manicured hand and blue sleeve, off-white vanity.",
            "full_frame",
        ),
        (
            "texture_demonstration",
            "product_dispense",
            "Tight view of a hand gently squeezing a small amount from the tube onto fingertips; off-white vanity.",
            "full_frame",
        ),
        (
            "detail_cutaway",
            "product_rotate",
            "Hand slowly turns tube to show side and front, close handheld view.",
            "full_frame",
        ),
        (
            "detail_cutaway",
            "product_cap",
            "Macro handheld view of tube cap and opening, product-appropriate packaging.",
            "full_frame",
        ),
        (
            "detail_cutaway",
            "product_label",
            "Handheld front-label detail, brief gentle tilt, off-white vanity.",
            "full_frame",
        ),
        (
            "application_demonstration",
            "application",
            "Tight face close-up, adult woman in light blue puffy headband and blue sweatshirt uses fingertips to spread a thin visible cream layer on cheeks and nose.",
            "full_frame",
        ),
    ]
    slots = []
    for i, (role, material, action, layout) in enumerate(descriptions):
        slots.append(
            {
                "id": f"shot_{i + 1:02}",
                "start": frames[i] / 30,
                "end": frames[i + 1] / 30,
                "role": role,
                "caption": "",
                "material_key": material,
                "action": action,
                "layout": layout,
                "caption_box": [0.1, 0.85, 0.9, 0.91],
            }
        )
    template = {
        "schema_version": "1.0-demo",
        "template_id": "reviewed-presenter-pip-routine-v2",
        "fps": 30,
        "width": 720,
        "height": 1280,
        "duration_seconds": 22.4,
        "format_profile": "presenter_pip_routine_v1",
        "slots": slots,
        "style": {"palette": ["#ddd2c6", "#f4f1eb", "#7294bc"]},
        "review": {
            "status": "assistant-reviewed-format",
            "method": "Automatically detected source cuts; assistant inspected layout, actions, framing and caption design. Independent lab review pending.",
            "reference": "V005_7606094024130202911",
            "source_fps": 30,
            "source_frames": 672,
        },
        "variables": {"product_name": PRODUCT, "product_reference_image": PRODUCT_IMAGE},
        "layers": [
            {
                "id": "application_inset",
                "material_key": "application",
                "start": 0,
                "end": 12.4,
                "keyframes": [
                    {"time": 0, "box": [0.65, 0.33, 0.90, 0.66]},
                    {"time": 5.5, "box": [0.65, 0.33, 0.90, 0.66]},
                    {"time": 6.5, "box": [0.75, 0.27, 1, 0.60]},
                    {"time": 12.4, "box": [0.75, 0.27, 1, 0.60]},
                ],
                "fit": "cover",
            }
        ],
        "headline": {
            "lines": [
                "Trying a simple night routine",
                "with {product_name_line1}",
                "{product_name_line2}",
            ],
            "product_name_line1": "Medicube Collagen",
            "product_name_line2": "Night Wrapping Mask",
            "top": 0.192,
            "font_width_ratio": 0.029,
            "line_height_ratio": 0.03,
            "fill": "white",
            "outline": "black",
        },
        "narration": {
            "material_key": "presenter",
            "start": 0,
            "end": 12.4,
            "text": "This is my night-routine demonstration. I'm using the Medicube Collagen Night Wrapping Mask. Let's look at the texture, then apply a thin layer.",
            "subtitle_style": "black_serif_on_white",
            "subtitle_top": 0.866,
        },
        "adaptations": [
            "Single-product tube replaces the source multi-product routine: dispensing uses squeezing, not a dropper or pump.",
            "New generic actors; source identities, watermark, speech and claims are not copied.",
        ],
    }
    requests = {}
    shared = "Vertical 9:16 natural social-media skincare video, ordinary phone-camera realism, warm soft indoor light. No subtitles, no text overlays, no graphics, no split-screen, no watermark. The supplied @image1 is the exact product packaging reference: preserve the pink metallic Medicube tube, proportions and branding. "
    requests["presenter"] = {
        "duration": 13,
        "generate_audio": True,
        "prompt": shared
        + "One continuous static talking-head shot. A generic adult East Asian man, short dark hair held by a dark red-and-black headband, light grey-blue V-neck shirt, centred upper chest to head visible against plain warm beige wall. Keep his face centred at x=0.48 and eyes near y=0.36, upper head fully in frame, shoulders extend to edges; don't zoom. Leave room to his right for a later separately composited inset. He looks naturally at camera while speaking, briefly glances down at 5 seconds, raises the reference pink tube from below frame and holds it at lower centre chest around 8 seconds while finishing his sentence. His mouth must visibly synchronize with this exact spoken English dialogue, calm natural male voice, finish within 12 seconds: \""
        + template["narration"]["text"]
        + '". No music, no other voices, no other products. Keep hands and tube anatomically stable. Camera never cuts.',
    }
    requests["application"] = {
        "duration": 13,
        "generate_audio": False,
        "prompt": shared
        + "One continuous static portrait face-close-up of a generic adult East Asian woman with natural bare skin and dark hair held back by a puffy pale blue headband, wearing a blue sweatshirt, against plain light beige bathroom wall. Full forehead and chin visible, face fills roughly 65 percent of frame width, eyes at 35 percent frame height. She is already gently spreading a thin visible white cream film with the fingertips of both hands across cheeks and nose at the opening. Continue application slowly and naturally for the entire shot, alternately cheeks and nose, looking toward camera like a mirror. Smile subtly, neutral product demonstration. No before/after transformation, no magically vanishing cream, no peel-off action, no beauty filter. Hands with five fingers each, realistic skin, consistent identity. Do not hold a bottle over face; no dropper or pump. The reference tube may sit low at the edge of the vanity, face and fingertip application are the focus. No camera movements or cuts. No speech.",
    }
    requests["product_montage"] = {
        "duration": 8,
        "generate_audio": False,
        "prompt": shared
        + "Exactly FIVE consecutive short handheld product shots, hard cuts at about 1.6, 3.2, 4.8 and 6.4 seconds. All show the SAME reference pink Medicube tube on an off-white bedroom vanity, held by one natural feminine hand with pale nude manicure and blue sweatshirt sleeve. Soft daylight, home skincare routine, not a floating studio commercial. Shot 1 (0-1.6s): tube front label centred, close-up from slightly above, slow natural hand tilt. Shot 2 (1.6-3.2s): cap open, tube tilted down, gently squeeze a small thin cream amount onto opposite fingertips, macro close-up. Shot 3 (3.2-4.8s): hold tube upright, rotate side then front, stable readable package. Shot 4 (4.8-6.4s): tight detail of cap and opening, gently close cap with thumb. Shot 5 (6.4-8s): front label close-up, slight diagonal hand tilt. No other products, no dropper, no pump, no different packaging, no face. Keep the tube and fingers stable across all five shots. Five clearly different compositions and hard cuts, not one long zoom.",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "template.json").write_text(json.dumps(template, indent=2), encoding="utf-8")
    plan = {
        "template_id": template["template_id"],
        "product": PRODUCT,
        "tasks": [],
        "submitted_by_this_script": False,
    }
    for key, spec in requests.items():
        payload = {
            "model": "doubao-seedance-2-5-260628",
            "content": [
                {"type": "text", "text": spec["prompt"]},
                {
                    "type": "image_url",
                    "image_url": {"url": PRODUCT_IMAGE},
                    "role": "reference_image",
                },
            ],
            "duration": spec["duration"],
            "resolution": "720p",
            "ratio": "9:16",
            "generate_audio": spec["generate_audio"],
        }
        (OUT / f"{key}.request.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        plan["tasks"].append(
            {
                "material_key": key,
                "seconds": spec["duration"],
                "request_file": f"{key}.request.json",
                "actions_from_template": [
                    s["action"]
                    for s in slots
                    if s["material_key"] == key
                    or key == "product_montage"
                    and s["material_key"].startswith("product_")
                ],
            }
        )
    (OUT / "generation_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print("Prepared reviewed template and three requests; no API call made.")


if __name__ == "__main__":
    build()
