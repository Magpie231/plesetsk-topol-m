#!/usr/bin/env python3
"""Draw the proposed composition separately from photographic evidence."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from phase01_look import preview, swatches
from render_phase01 import INK, BACKGROUND, CARD, MUTED, GOLD, CYAN, BOLD, FONT
from verify_phase01 import SHEET, block, digest

OUTPUT = SHEET.with_name("phase01_look.png")


def main():
    design, timeline, curves = preview()
    sheet = Image.new("RGB", (1600, 1216), BACKGROUND)
    draw = ImageDraw.Draw(sheet)

    def text(x, y, s, size=18, ink=INK, bold=False, anchor="lt"):
        draw.text((x, y), s, fill=ink, anchor=anchor,
                  font=ImageFont.truetype(BOLD if bold else FONT, size))

    locked = design.get("locked") is True
    text(48, 40, "Composition and light", 42, bold=True)
    text(1552, 51, "PHASE 01    /    REFERENCE LOCK" if locked else "PHASE 01    /    ART DIRECTION", 21, CYAN if locked else GOLD, True, "rt")
    text(48, 110, "01    /    Canvas layout     •     3840 × 2160", 22, CYAN, True)
    text(1050, 110, "02    /    Reference colour", 22, CYAN, True)
    left, top, w, h = 48, 160, 960, 540
    draw.rectangle((left, top, left+w, top+h), fill=CARD)

    def point(pair):
        return left + round(pair[0]*w), top + round(pair[1]*h)

    def line(a, b, colour):
        draw.line((point(a), point(b)), colour, 1)

    for i in range(1, 16):
        line([i/16, 0], [i/16, 1], "#30404c")
    for i in range(1, 9):
        line([0, i/9], [1, i/9], "#30404c")
    horizon = (design.get("camera") or design.get("preview"))["horizon_y"]
    line([0, horizon], [1, horizon], "#738491")
    text(left+20, top+20, "Scene space S    /    Locked S01 anchors & camera" if locked else "Screen space    /    Proposed placements", 18, MUTED)
    text(left+20, top+63, "A01   Centre        A02   Pivot        A03   Rim        A04   Frame edges        A05   Hover area", 17)
    text(left+20, top+101, "A06   Sprite ring        A07   Light        A08   Background pair        A09   Canopy", 17)
    offsets = [(0, 59), (-39, 6), (47, 8), (0, -24), (0, 0),
               (33, 50), (0, -26), (0, -24), (30, -35)]
    for key, item in design["anchors"].items():
        name, kind = key[:3], item["type"]
        color = GOLD if name in ("A05", "A07") else CYAN
        if kind == "ellipse":
            x, y = point(item["center"])
            a, b = item["rx_px"]/4, item["ry_px"]/4
            s, c = math.sin(math.radians(item["rot_deg"])), math.cos(math.radians(item["rot_deg"]))
            outline = [(x + a*c*math.cos(t) - b*s*math.sin(t),
                        y + a*s*math.cos(t) + b*c*math.sin(t)) for t in np.linspace(0, 2*math.pi, 201)]
            draw.line(outline, color, 2)
            labels = [outline[0]]
        elif kind == "rect":
            x, y, width, height = item["xywh"]
            draw.rectangle([point((x, y)), point((x+width, y+height))], outline=color, width=2)
            labels = [point((x+width/2, y+height/2))]
        elif kind == "segment":
            a, b = point(item["a"]), point(item["b"])
            draw.line([a, b], color, 4)
            labels = [((a[0]+b[0])//2, (a[1]+b[1])//2)]
        elif kind == "polyline":
            labels = list(map(point, item["xy"]))
            draw.line(labels, color, 2)
            labels = [labels[0]]
        else:
            labels = [point(item["xy"])] if kind == "point" else list(map(point, item["xy"]))
            for x, y in labels:
                draw.ellipse((x-5, y-5, x+5, y+5), color)
        dx, dy = offsets[int(name[1:])-1]
        for x, y in labels:
            text(max(left+25, min(left+w-25, x+dx)), y+dy, name, 15, color, True, "mm")

    for i, (region, patch, valid) in enumerate(swatches(block("look")["regions"])):
        colour = tuple(int(x) for x in np.median(patch[valid], axis=0))
        y = top + i*69
        draw.rounded_rectangle((1050, y, 1160, y+55), 6, fill=colour)
        text(1180, y+7, region["name"], 19, INK, True)
        text(1180, y+34, f"{region['id']}   /   frame {region['frame']:05d}", 16, MUTED)
        text(1552, y+19, "  ".join(map(str, colour)), 18, INK, False, "rt")

    text(48, 748, "03    /    Animation curves", 22, CYAN, True)
    text(1552, 752, "Relative strength per row    /    Widget seconds", 18, MUTED, False, "rt")
    rate = timeline["clock"]["tick_hz"]
    end = timeline["cues"][-1]["tick"]
    tracks = [("angle_curve", "Lid pose"), ("light", "Light"), ("bloom_k", "Bloom"),
              ("smoke", "Smoke"), ("haze_px", "Haze")]
    for i, (key, label) in enumerate(tracks):
        y = 808+i*61
        draw.rectangle((184, y, 1544, y+54), fill=CARD)
        text(48, y+18, label, 18)
        for j in range(1, end//rate):
            x = 184+1360*j*rate/end
            draw.line((x, y, x, y+54), "#364550")
        values = curves[key]
        paths = [(184+j*1360/end, y+46-38*v) for j, v in enumerate(values/values.max())]
        draw.line(paths, GOLD if key in ("light", "bloom_k") else CYAN, 3)
    for j in range(end//rate+1):
        text(184+1360*j*rate/end, 1133, str(j), 16, MUTED, anchor="mt")
    text(48, 1174, "Colours are display RGB medians. Layout and timeline are locked to S01/S06 measurements (CONTRACT v1.4)." if locked else "Colours are display RGB medians. The layout and timing are authored for the widget.", 17, MUTED)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUTPUT)
    print(digest(OUTPUT), OUTPUT)


if __name__ == "__main__":
    main()
