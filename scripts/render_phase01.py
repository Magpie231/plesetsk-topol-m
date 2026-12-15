#!/usr/bin/env python3
"""Render the Phase 1 anchor overlay and sample review sheet without modifying source PNGs."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from verify_phase01 import SHEET, SIZE, block, clipping, colour_coverage, digest, pixels

INK = "#f2f4f8"
MUTED = "#afbccd"
CYAN = "#59f3e6"
GOLD = "#ffcd73"
BACKGROUND = "#101820"
CARD = "#1d2a37"
FONT = "DejaVuSans.ttf"
BOLD = "DejaVuSans-Bold.ttf"


def main():
    anchors_doc = block("anchors")
    cues_doc = block("cues")
    samples_doc = block("samples")
    anchors = anchors_doc["anchors"]
    samples = samples_doc["samples"]
    locked = all(d.get("locked") is True for d in (anchors_doc, cues_doc, samples_doc))
    colour_coverage(samples)
    rows = (len(samples) + 2) // 2
    sheet = Image.new("RGB", (1672, 156 + rows*394), BACKGROUND)
    draw = ImageDraw.Draw(sheet)

    def label(x, y, text, size=18, colour=INK, face=FONT):
        draw.text((x, y), text, fill=colour, font=ImageFont.truetype(face, size))

    label(28, 20, "PHASE 01    /    Frame review", 33, face=BOLD)
    badge = "LOCKED    •    v1" if locked else "PARTIAL    •    UNLOCKED"
    label(1304, 30, badge, 22, CYAN if locked else GOLD, BOLD)
    label(30, 75, "1280 × 720    /    25 fps    /    Display-encoded RGB    /    Cyan outlines mark anchors and sampled pixels. Insets show original colour.", 19, MUTED)

    def card(i, frame, heading):
        x, y = 24 + (i % 2)*820, 120 + (i // 2)*394
        draw.rounded_rectangle((x, y, x+803, y+377), 12, fill=CARD)
        label(x+16, y+12, heading, 20, face=BOLD)
        original = Image.fromarray(pixels(frame))
        sheet.paste(original.resize((560, 315), Image.Resampling.LANCZOS), (x+16, y+49))
        return x+16, y+49, original

    x, y, _ = card(0, 0, "S01     /     00000     /     Locked anchors A01–A09" if locked else "S01     /     00000     /     Layout proposals")
    cam = anchors_doc.get("camera") or {}
    if cam.get("horizon_y") is not None:
        hy = y + round(cam["horizon_y"] * 314)
        draw.line([(x, hy), (x+559, hy)], fill="#738491", width=1)
    for key, item in anchors.items():
        name, kind = key[:3], item["type"]
        col = GOLD if name in ("A05", "A06", "A07") else ("#ff5c5c" if name == "A02" else CYAN)
        if kind == "polyline":
            draw.line([(x+round(a*559), y+round(b*314)) for a, b in item["xy"]], fill=col, width=2)
        elif kind == "rect":
            a, b, w, h = item["xywh"]
            draw.rectangle((x+a*560, y+b*315, x+(a+w)*560-1, y+(b+h)*315-1), outline=col, width=2)
        elif kind == "segment":
            a, b = item["a"], item["b"]
            draw.line([(x+round(a[0]*559), y+round(a[1]*314)),
                       (x+round(b[0]*559), y+round(b[1]*314))], fill=col, width=3)
        elif kind == "ellipse":
            cx, cy = x + item["center"][0]*559, y + item["center"][1]*314
            rx, ry = item["rx_px"]*560/3840, item["ry_px"]*315/2160
            s, c = math.sin(math.radians(item["rot_deg"])), math.cos(math.radians(item["rot_deg"]))
            pts = [(cx + rx*c*math.cos(t) - ry*s*math.sin(t),
                    cy + rx*s*math.cos(t) + ry*c*math.sin(t)) for t in np.linspace(0, 2*math.pi, 160)]
            draw.line(pts, fill=col, width=2)
        elif kind == "point":
            px, py = x + round(item["xy"][0]*559), y + round(item["xy"][1]*314)
            draw.ellipse((px-3, py-3, px+3, py+3), fill=col)
        elif kind == "points":
            for pt in item["xy"]:
                px, py = x + round(pt[0]*559), y + round(pt[1]*314)
                draw.ellipse((px-3, py-3, px+3, py+3), outline=col, width=2)
    scale_px = (anchors_doc.get("scale") or {}).get("px_per_m")
    for i, (title, detail, colour) in enumerate([
        ("A01–A09", "All 9 on S01 f0000", CYAN),
        ("A02 / A05–07", "Hinge, UI, ring, fire", GOLD),
        (f"{scale_px} px/m" if scale_px else "Scene space S",
         f"vfov {cam.get('vfov_deg')}° · h {cam.get('height_m')}m" if cam.get("vfov_deg") else "Scene space S", INK),
    ]):
        label(x+576, y+20+i*100, title, 18, colour, BOLD)
        label(x+576, y+49+i*100, detail, 17, MUTED)

    for i, row in enumerate(samples, 1):
        n, total = clipping(row)
        heading = f"{row['id']}   /   {row['use']}      {row['shot']}   ·   {row['frame']:05d}   ·   {row['ts']}"
        x, y, src = card(i, row["frame"], heading)
        polygon = row["polygon_px"]
        points = [(x+round(a*559/1279), y+round(b*314/719)) for a, b in polygon]
        draw.line(points+[points[0]], width=4, fill=BACKGROUND)
        draw.line(points+[points[0]], width=2, fill=CYAN)
        xs, ys = zip(*polygon)
        side = max(40, max(xs)-min(xs)+24, max(ys)-min(ys)+24)
        left, top = (max(xs)+min(xs)-side)//2, (max(ys)+min(ys)-side)//2
        left, top = max(0, min(SIZE[0]-side, left)), max(0, min(SIZE[1]-side, top))
        crop = src.crop((left, top, left+side, top+side))
        sheet.paste(crop.resize((180, 180), Image.Resampling.NEAREST), (x+578, y))
        label(x+578, y+195, f"{row['clipped_pct']:g}% clipped", 20, GOLD if n else CYAN, BOLD)
        label(x+578, y+229, f"{n:,} / {total:,} px", 17, MUTED)
        note = {"R02": "Approved frame", "R03": "Approved frame", "R07": "Review only"}.get(
            row["id"], "Unclipped")
        if n:
            note = "Exclude from fit"
        label(x+578, y+277, note, 17, GOLD if n else INK)
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(SHEET)
    print(digest(SHEET), SHEET)


if __name__ == "__main__":
    main()
