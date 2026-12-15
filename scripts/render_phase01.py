#!/usr/bin/env python3
"""Render the Phase 1 colour review and UI layout locally, without modifying source PNGs."""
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
    anchors = block("anchors")["anchors"]
    samples = block("samples")["samples"]
    colour_coverage(samples)
    rows = (len(samples) + 2) // 2
    sheet = Image.new("RGB", (1672, 156 + rows*394), BACKGROUND)
    draw = ImageDraw.Draw(sheet)

    def label(x, y, text, size=18, colour=INK, face=FONT):
        draw.text((x, y), text, fill=colour, font=ImageFont.truetype(face, size))

    label(28, 20, "PHASE 01    /    Frame review", 33, face=BOLD)
    label(1304, 30, "PARTIAL    •    UNLOCKED", 22, GOLD, BOLD)
    label(30, 75, "1280 × 720    /    25 fps    /    Display-encoded RGB    /    Cyan outlines mark the sampled pixels. Insets show the original colour.", 19, MUTED)

    def card(i, frame, heading):
        x, y = 24 + (i % 2)*820, 120 + (i // 2)*394
        draw.rounded_rectangle((x, y, x+803, y+377), 12, fill=CARD)
        label(x+16, y+12, heading, 20, face=BOLD)
        original = Image.fromarray(pixels(frame))
        sheet.paste(original.resize((560, 315), Image.Resampling.LANCZOS), (x+16, y+49))
        return x+16, y+49, original

    x, y, _ = card(0, 0, "S01     /     00000     /     Layout proposals")
    tree, = (r["xy"] for k, r in anchors.items() if k.startswith("A09_"))
    rect, = (r["xywh"] for k, r in anchors.items() if k.startswith("A05_"))
    draw.line([(x+round(a*559), y+round(b*314)) for a, b in tree], fill=CYAN, width=2)
    a, b, w, h = rect
    draw.rectangle((x+a*560, y+b*315, x+(a+w)*560-1, y+(b+h)*315-1), outline=GOLD, width=3)
    for i, (title, detail, colour) in enumerate([
        ("A09   Treeline", "Canopy envelope", CYAN),
        ("A05   Hover area", "UI placement", GOLD),
        ("2 of 9 shown", "Scene space S", INK),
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
