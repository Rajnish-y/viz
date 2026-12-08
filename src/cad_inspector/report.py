from __future__ import annotations

from io import BytesIO
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont

from .dataset import CaseData
from .detection import Finding


COLORS = {"PRESENT": (39, 150, 73), "MISSING": (204, 54, 54), "UNCERTAIN": (227, 153, 26)}


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def render_panel(case: CaseData, photo_name: str, findings: list[Finding], width: int = 820) -> Image.Image:
    photo = case.photos[photo_name]
    scale = width / photo.shape[1]
    height = int(photo.shape[0] * scale)
    resized = cv2.resize(photo, (width, height), interpolation=cv2.INTER_AREA)
    canvas = Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(canvas)
    title_font = _font(16)
    label_font = _font(12)
    inspected = [finding for finding in findings if finding.center is not None and finding.radius is not None]
    for index, finding in enumerate(inspected, start=1):
        x = int(finding.center[0] * width)
        y = int(finding.center[1] * height)
        rx = max(10, int(finding.radius[0] * width))
        ry = max(10, int(finding.radius[1] * height))
        color = COLORS[finding.status]
        draw.ellipse((x-rx, y-ry, x+rx, y+ry), outline=color, width=4)
        badge = str(index)
        box = draw.textbbox((0, 0), badge, font=label_font)
        tw, th = box[2] - box[0], box[3] - box[1]
        bx, by = x - tw // 2 - 3, y - th // 2 - 2
        draw.ellipse((bx-4, by-3, bx+tw+4, by+th+3), fill=color)
        draw.text((bx, by), badge, fill=(255, 255, 255), font=label_font)

    mask = case.mask_ids
    if mask.shape != case.foreground.shape[:2]:
        mask = cv2.resize(mask, (case.foreground.shape[1], case.foreground.shape[0]), interpolation=cv2.INTER_NEAREST)
    cad_overlay = case.foreground.copy()
    # Amber identifies expected CAD parts without a calibrated photo decision.
    uncertain_rgb = COLORS["UNCERTAIN"]
    cad_overlay[mask != 0] = (uncertain_rgb[2], uncertain_rgb[1], uncertain_rgb[0])
    for finding in inspected:
        color_rgb = COLORS[finding.status]
        color_bgr = (color_rgb[2], color_rgb[1], color_rgb[0])
        cad_overlay[mask == finding.stencil] = color_bgr
    cad_overlay = cv2.addWeighted(case.foreground, 0.42, cad_overlay, 0.58, 0)
    cad_overlay = cv2.resize(cad_overlay, (width, height), interpolation=cv2.INTER_AREA)
    cad_canvas = Image.fromarray(cv2.cvtColor(cad_overlay, cv2.COLOR_BGR2RGB))

    panel_h = height + 180 + len(inspected) * 20
    panel = Image.new("RGB", (width * 2, panel_h), "white")
    panel.paste(cad_canvas, (0, 28))
    panel.paste(canvas, (width, 28))
    pdraw = ImageDraw.Draw(panel)
    pdraw.text((12, 5), "CAD mask: expected part regions", fill=(30, 38, 48), font=label_font)
    pdraw.text((width + 12, 5), "Real photo: numbered inspection regions", fill=(30, 38, 48), font=label_font)
    pdraw.text((14, height + 34), f"{case.case_id}  |  {photo_name}", fill=(30, 38, 48), font=title_font)
    y = height + 62
    counts = {status: sum(f.status == status for f in findings) for status in COLORS}
    summary = "  ".join(f"{s.title()}: {n}" for s, n in counts.items())
    pdraw.text((14, y), summary, fill=(60, 65, 74), font=label_font)
    y += 22
    decided = counts["PRESENT"] + counts["MISSING"]
    pdraw.text((14, y), f"Status entries: {len(findings)}/{len(case.labels)} parts | Decided from calibrated regions: {decided} | Need more evidence: {counts['UNCERTAIN']}", fill=(90, 94, 103), font=label_font)
    y += 22
    pdraw.text((14, y), "Amber CAD regions have no calibrated photo ROI in this view.", fill=(90, 94, 103), font=label_font)
    y += 22
    for index, finding in enumerate(inspected, start=1):
        evidence = "n/a" if finding.evidence is None else f"contrast {finding.evidence:.1f}"
        pdraw.text((14, y), f"{index}. {finding.status:<9} {finding.name}  ({evidence})", fill=COLORS[finding.status], font=label_font)
        y += 20
    return panel


def _fit_jpeg(image: Image.Image, destination: Path, limit_bytes: int) -> int:
    quality = 88
    current = image
    while True:
        buffer = BytesIO()
        current.save(buffer, format="JPEG", quality=quality, optimize=True, progressive=True)
        data = buffer.getvalue()
        if len(data) <= limit_bytes:
            destination.write_bytes(data)
            return len(data)
        if quality > 52:
            quality -= 8
        else:
            new_size = (int(current.width * 0.88), int(current.height * 0.88))
            current = current.resize(new_size, Image.Resampling.LANCZOS)
            quality = 76


def render_contact_sheet(panels: list[Image.Image], destination: str, limit_bytes: int = 1_000_000) -> int:
    cols = 2
    rows = (len(panels) + cols - 1) // cols
    cell_w = max(panel.width for panel in panels)
    cell_h = max(panel.height for panel in panels)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (232, 236, 242))
    for index, panel in enumerate(panels):
        x = (index % cols) * cell_w
        y = (index // cols) * cell_h
        sheet.paste(panel, (x, y))
    return _fit_jpeg(sheet, Path(destination), limit_bytes)
