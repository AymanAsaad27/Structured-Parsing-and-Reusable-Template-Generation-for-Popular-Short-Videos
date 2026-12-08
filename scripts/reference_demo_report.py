"""Two-page lab handoff draft from the completed reference-format demonstration."""

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "Beauty_Reference_Matched_Demo"


def main():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="BodySmall",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            spaceAfter=8,
            textColor=colors.HexColor("#273146"),
        )
    )
    styles["Title"].fontSize = 24
    styles["Title"].leading = 29
    styles["Title"].textColor = colors.HexColor("#524079")
    story = []

    def p(text, style="BodySmall"):
        story.append(Paragraph(text, styles[style]))

    def h(text):
        p(text, "Heading2")

    p("From reference video<br/>to a reusable format", "Title")
    p(
        "Topic 2 | Medicube demonstration | 28 November 2026<br/><b>Working draft for Ayman and the lab to revise before sharing.</b>"
    )
    p(
        "The revised demo transfers a recognizable presentation format: a talking presenter with an application inset, five brief handheld product shots, and a face-application ending. It replaces the earlier timing-only result, which used visually unsuitable footage."
    )
    pair = Table(
        [
            [
                Image(str(OUT / "comparison_0_5.jpg"), width=243, height=216),
                Image(str(OUT / "comparison_18_4.jpg"), width=243, height=216),
            ]
        ],
        colWidths=[251, 251],
    )
    pair.setStyle(
        TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)])
    )
    story.append(pair)
    p(
        "Opening and ending examples. Each image shows the reference on the left and the new Medicube output on the right."
    )
    h("What was carried over")
    rows = [
        ["Time", "Format / new material"],
        ["0.00-12.40 s", "Talking presenter + moving application inset"],
        ["12.40-13.43 s", "Handheld tube front"],
        ["13.43-14.47 s", "Dispensing / texture close-up"],
        ["14.47-15.47 s", "Handheld package turn"],
        ["15.47-16.60 s", "Cap and opening detail"],
        ["16.60-17.80 s", "Front-label detail"],
        ["17.80-22.40 s", "Tight face-application shot"],
    ]
    table = Table(rows, colWidths=[116, 386], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ede8f5")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#d8d6df")),
            ]
        )
    )
    story.append(table)
    story.append(PageBreak())
    h("How each task was carried out")
    for text in [
        "<b>1. Inspect and encode the reference.</b> Automatic shot boundaries were combined with assistant visual inspection of representative frames and OCR boxes. The template records the original 30 fps cuts, presenter framing, inset position keyframes, actions, headline styling and independent narration subtitles. Independent lab review remains pending.",
        "<b>2. Prepare matching new material.</b> Three Seedance 2.5 requests generated a 13-second talking presenter, a 13-second application clip and an 8-second five-shot handheld montage at 720p. Prompts were written from the reviewed action/framing plan using a product-only packaging reference. Original face footage, speech and watermark were not submitted.",
        "<b>3. Review and assemble.</b> Generated footage was inspected in contact sheets. The montage contained five usable shots; detected cuts were checked before splitting. The new voice was transcribed and aligned; the product-name spelling was corrected in captions. The same new woman appears in the inset and ending. Composition uses the template rather than the source footage.",
        "<b>4. Make reuse explicit.</b> Visual requirements are mandatory tags. A tube close-up cannot fill the presenter or application requirement. Missing coverage blocks rendering. The JSON can be imported into a new session with another matching material set; creating a render does not trigger a paid generation call.",
    ]:
        p(text)
    h("Measured result and usage")
    evidence = json.loads((OUT / "Render_Evidence.json").read_text(encoding="utf-8"))
    p(
        f"The export contains <b>{evidence['frames']} frames at {evidence['fps']} fps: {evidence['duration_seconds']:.2f} seconds</b>, with seven shot slots and zero planned duration error. It includes new narration plus replacement music. Frame timing and layout checks are engineering checks, not a validated style-similarity score."
    )
    usage = json.loads((OUT / "generation_usage.json").read_text(encoding="utf-8"))
    p(
        f"<b>Three paid tasks, zero paid retries; {sum(v['tokens'] for v in usage['tasks'].values()):,} API-reported tokens.</b> At 70 CNY per million tokens, estimated generation cost is <b>51.60 CNY</b>. The account invoice was not checked. Pricing reference: docs.volcengine.com/docs/ark/model-pricing."
    )
    h("Where the work stands")
    p(
        "This is one working example advancing Phases 3 and 4. It is not an exact replica: actors, fine hand movement, camera angle and lighting differ. The source's multi-product routine becomes a single-tube routine, so dispensing actions are adapted to the package. Generated imagery illustrates the editing method, not measured product performance."
    )
    p(
        "Next: have the lab review this comparison and template, automate layout/action extraction across other references, expand and evaluate the template library and material combinations, and finish Phase 2 beat/OCR/speech evaluation when independent references arrive. The full Phases 2-4 deliverables are not yet complete."
    )
    p(
        "<b>For the meeting:</b> play Reference_vs_Medicube.mp4, show Reusable_Template.json and its shot/layer fields, then open the saved studio session. The package includes source materials, prompts, narration alignment, usage and render evidence."
    )

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#797585"))
        canvas.drawString(46, 25, "Topic 2 | Assistant-prepared draft - lab review pending")
        canvas.drawRightString(549, 25, str(doc.page))

    SimpleDocTemplate(
        str(OUT / "Reference_Format_Demo_Report.pdf"),
        pagesize=(595, 842),
        rightMargin=46,
        leftMargin=46,
        topMargin=35,
        bottomMargin=38,
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    print("Report prepared")


if __name__ == "__main__":
    main()
