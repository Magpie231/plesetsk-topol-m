#!/usr/bin/env python3
"""Compare editorial milestones to SDR output. See scripts/phase10_compare.md."""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import audit_runtime_gates as gates
import numpy as np
import phase01_look as look
import phase10_checks as checks
from baker_io import ROOT, require, sha
from PIL import Image, ImageDraw, ImageFont

# WO-017 editorial selections, not an alternative cue clock.
STILLS = {
    0: "C00",
    100: "C04",
    185: "C05",
    206: "C06",
    232: "C07",
    600: "C07",
    240: "C09",
    264: "C10",
    614: "C10",
    750: "C11",
    800: "C11",
}


@dataclass(frozen=True)
class Still:
    frame: int
    shot: str
    label: str
    tick: int
    basis: str


def plan(s04_tick=None):
    timeline = look.qa.block("cues")
    samples = look.qa.block("samples")
    clock = timeline["clock"]
    require(
        timeline["locked"]
        and samples["locked"]
        and (clock["tick_hz"], clock["ref_fps"]) == (120, 25),
        "unexpected timeline lock",
    )
    cues = {r["id"]: r for r in timeline["cues"]}
    shots = {r["id"]: (r["first_frame"], r["last_frame"]) for r in timeline["shots"]}
    frames = dict(STILLS)
    for row in samples["samples"] + look.qa.block("look")["regions"]:
        frames.setdefault(row["frame"], row["id"])
    stills = []
    for frame, label in frames.items():
        (shot,) = [k for k, (a, b) in shots.items() if a <= frame <= b]
        if frame == 0:
            origin, base, basis = 0, cues["C00"]["tick"], "idle"
        elif label in cues and (cues[label]["ref"] or {}).get("frame") == frame:
            origin, base, basis = frame, cues[label]["tick"], f"{shot} / {label}"
        elif shot == "S01":
            start = cues["C03"]
            origin, base, basis = start["ref"]["frame"], start["tick"], "S01 / C03"
            require(start["ref"]["shot"] == shot, "S01 anchor changed")
        elif shot == "S03":
            anchors = [
                (abs(frame - f), f, k)
                for k, r in cues.items()
                for s, f in r["params"].get("cross_check_frames", {}).items()
                if s == shot
            ]
            _, origin, key = min(anchors)
            base, basis = cues[key]["tick"], f"S03 / {key}"
        elif shot == "S04":
            # No timing tie to this angle exists in the lock.
            origin = 750
            base = cues["C11"]["tick"] if s04_tick is None else s04_tick
            basis = "S04 editorial" if s04_tick is None else "S04 user anchor"
        else:
            raise ValueError(f"missing in-shot alignment for {shot}")
        tick = base + round(Fraction((frame - origin) * 120, 25))
        require(0 <= tick <= cues["C17"]["tick"], "milestone outside timeline")
        stills.append(Still(frame, shot, label, tick, basis))
    return sorted(stills, key=lambda s: (s.tick, s.frame)), cues, shots


def nearest(times, tick, offset):
    """Sidecar microseconds, with ties resolved toward the earlier frame."""
    target = (offset + Fraction(tick, 120)) * 1_000_000
    i = int(np.searchsorted(times, float(target)))
    candidates = [n for n in (i - 1, i) if 0 <= n < len(times)]
    err, index = min((abs(int(times[n]) - target), n) for n in candidates)
    require(err <= Fraction(1_000_000, 120), f"no capture within one tick of {tick}")
    return index


def extract(video, times, indices, dest):
    """Select decoded indices once in ascending order, without seek or rate conversion."""
    args = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-count_frames",
        "-show_entries",
        "stream=width,height,nb_read_frames",
        "-of",
        "json",
        video,
    ]
    (info,) = json.loads(subprocess.check_output(args))["streams"]
    require(
        (info["width"], info["height"]) in (look.qa.SIZE, (3840, 2160)),
        "invalid capture size",
    )
    require(
        int(info["nb_read_frames"]) == len(times), "video/sidecar frame count mismatch"
    )
    ordered = sorted(set(indices))
    select = "+".join(f"eq(n\\,{i})" for i in ordered)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            video,
            "-map",
            "0:v:0",
            "-vf",
            "select=" + select,
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-threads",
            "2",
            "-start_number",
            "0",
            dest / "%04d.png",
        ],
        check=True,
    )
    files = sorted(dest.glob("*.png"))
    require(len(files) == len(ordered), "incomplete video decode")
    return dict(zip(ordered, files))


def load_sdr(path):
    data = gates.png(path)
    require(
        data.ndim == 3
        and data.shape[2] in (3, 4)
        and data.shape[1::-1] in (look.qa.SIZE, (3840, 2160)),
        f"expected 720p or 2160p RGB(A) output: {path}",
    )
    if data.dtype == np.uint16:
        data = ((data.astype(np.uint32) + 128) // 257).astype(np.uint8)
    rgba = data.shape[2] == 4
    if rgba:
        # Qt saves straight-alpha PNGs. Show the actual vignette over black.
        data = (
            (data[:, :, :3].astype(np.uint16) * data[:, :, 3:] + 127) // 255
        ).astype(np.uint8)
    return data, rgba


def grades(frame, ref, image, transfer):
    """Share the Phase 1 grader, adding the two geometry masks and clipped SDR core."""
    scale = image.shape[1] // 1280
    results = {}
    for row, patch, valid in look.grading_regions(frame):
        x, y, r, b = [i * scale for i in row["box"]]
        results[row["id"]] = look.compare(patch, valid, image[y:b, x:r], transfer)
    for row in look.qa.block("samples")["samples"]:
        if row["frame"] != frame or row["id"] in results:
            continue
        mask = look.qa.polygon_mask(row)
        valid = mask & (ref.max(2) < 250)
        if row["use"] == "lut_core":
            # Compare only displayed SDR values here. No HDR or LUT inference.
            valid = mask
        require(valid.any(), f"no usable pixels in {row['id']}")
        results[row["id"]] = look.compare(ref, valid, image, transfer)
    return results


def sheet(path, still, ref, image, grades, source, transfer):
    right = Image.fromarray(image).resize(look.qa.SIZE, Image.Resampling.LANCZOS)
    if grades:
        badge = f"max ΔE00  {max(grades.values()):.2f}"
    else:
        # Header context only. Whole-image means are not a regional gate.
        mean_error = look.compare(
            ref, np.ones(ref.shape[:2], bool), np.asarray(right), transfer
        )
        badge = f"scene ΔE00  {mean_error:.2f}"

    # Show both halves in the same sRGB display encoding.
    def srgb(im, encoding):
        if encoding == "srgb":
            return im
        v = look.linear(np.arange(256), encoding)
        lut = np.rint(
            255 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
        ).astype(np.uint8)
        return Image.fromarray(lut[np.asarray(im)])

    canvas = Image.new("RGB", (2560, 804), "#131d2a")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("DejaVuSans.ttf", 26)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 28)
    draw.text(
        (28, 23),
        f"REFERENCE    /    {still.shot}    f{still.frame:04d}",
        font=bold,
        fill="#f5f7fc",
    )
    draw.text((1248, 25), still.basis, font=font, anchor="rt", fill="#b9cbdc")
    header = f"{source}    /    {still.label}    ·    tick {still.tick:04d}"
    draw.text(
        (1308, 23),
        header,
        font=bold if bold.getlength(header) < 820 else bold.font_variant(size=24),
        fill="#f5f7fc",
    )
    colour = (
        "#b9cbdc"
        if not grades
        else ("#f9ac91" if max(grades.values()) > 6 else "#7eebcc")
    )
    draw.rounded_rectangle((2146, 14, 2532, 67), radius=10, fill="#233448")
    draw.text((2339, 40), badge, font=font, anchor="mm", fill=colour)
    canvas.paste(srgb(Image.fromarray(ref), "bt1886"), (0, 84))
    canvas.paste(srgb(right, transfer), (1280, 84))
    canvas.save(path, compress_level=4)


def verdict(ok):
    return "PASS" if ok else "FAIL"


def report(args, cues, shots, times, sheets, colours, exrs, rgba, digests):
    observed = (
        checks.observations(args.observations, times, args.c00_offset_s)
        if args.observations
        else {}
    )
    timing = checks.timing(cues, shots, observed)
    count, hits = checks.scan()
    expect = {f"L{i:02d}" for i in range(1, 9)} | {f"R{i:02d}" for i in range(1, 10)}
    require(colours.keys() == expect, "incomplete colour panel")
    good_times = all(r["passed"] for r in timing.values())
    good_colour = all(error <= 6 for _, error in colours.values())
    pace = gates.cadence(times) if times is not None else None
    ok = good_times and good_colour and not hits and (pace is None or pace["passed"])
    lines = [
        "## Phase 10 comparison evidence",
        "",
        "| Automated check | Result | Evidence |",
        "|---|---|---|",
        f"| SDR regions | {verdict(good_colour)} | {sum(e <= 6 for _, e in colours.values())}/17 within ΔE00 6 |",
        f"| Visual timing | {verdict(good_times) if observed else 'MISSING'} | {len(observed)}/18 observations |",
        f"| G.9 scan | {verdict(not hits)} | {count} files, {len(hits)} findings |",
        f"| Runtime readers | PASS | {len(sheets)} PNGs including {rgba} RGBA, {exrs} paired EXRs |",
    ]
    if pace:
        lines.append(
            f"| Sidecar cadence | {verdict(pace['passed'])} | {pace['frames']} frames, longest gap {pace['max_ms']:.3f} ms, C00 at {float(args.c00_offset_s):.6f} s |"
        )
    else:
        lines.append("| Live capture | Offline | Tick-indexed stills only |")
    lines.extend(
        [
            "",
            (
                f"SDR transfer is {args.transfer}. RGBA is composited over black. "
                "EXR readability does not establish HDR headroom or bloom energy."
            ),
            (
                "S03 and S04 use alternate views. Confirm composition equivalence before sign-off. "
                "S04 has no locked timing anchor and contributes no duration evidence."
            ),
            "Raw plates, shader intent, actual A/V sync and remaining manual gates still require review.",
            "",
            "### Frame matches",
            "",
            "| Reference | Selection | Basis | Tick | Source | Sheet |",
            "|---|---|---|---:|---|---|",
        ]
    )
    for s, source, name in sheets:
        lines.append(
            f"| {s.shot} f{s.frame:04d} | {s.label} | {s.basis} | {s.tick} | {source} | [{name}]({name}) |"
        )
    lines.extend(
        [
            "",
            "### SDR colour",
            "",
            (
                "R01 compares displayed values only because the reference core clips. "
                "R08 and R09 use the registered geometry polygons. Scene means in ungraded headers are informational."
            ),
            "",
            "| Region | Frame | ΔE00 | Result |",
            "|---|---:|---:|---|",
        ]
    )
    for key, (frame, error) in sorted(colours.items()):
        lines.append(f"| {key} | {frame} | {error:.4f} | {verdict(error <= 6)} |")
    lines.extend(
        [
            "",
            "### Observed timing",
            "",
            (
                "Errors are observed minus target. Each measured duration uses the locked in-shot length. "
                "Authored durations use their tick tolerances. Blank duration errors on instantaneous cues are expected."
            ),
            "",
            "| Cue | Onset error, ticks | ± ticks | Duration basis | Error, ms | ± ms | Result |",
            "|---|---:|---:|---|---:|---:|---|",
        ]
    )
    for key, r in timing.items():
        dur = r["duration_error"]
        onset = r["onset_ticks"]
        basis = (
            f"{int(r['reference'] * 25)} frames"
            if r["reference"] is not None
            else "timeline"
        )
        result = verdict(r["passed"])
        if onset is None or (dur is None and cues[key]["dur_ticks"]):
            result = "MISSING"
        elif not r["ordered"]:
            result = "FAIL order"
        err = "—" if dur is None else f"{float(dur * 1000):+.3f}"
        when = "—" if onset is None else f"{float(onset):+.3f}"
        lines.append(
            f"| {key} | {when} | {r['tol_ticks']} | {basis} | {err} | {float(r['limit'] * 1000):.3f} | {result} |"
        )
    if hits:
        lines.extend(["", "### G.9 findings", ""])
        lines.extend(f"- {rule} at {name} line {n}" for name, n, rule in hits)
    lines.extend(["", "### Evidence digests", "", "| File | SHA-256 |", "|---|---|"])
    lines.extend(f"| {name} | {value} |" for name, value in sorted(digests.items()))
    (args.out_dir / "comparison.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return ok


def compare(args, temp):
    stills, cues, shots = plan(args.s04_tick)
    if args.plan:
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(["tick", "filename", "label", "shot", "frame", "basis"])
        for s in stills:
            out.writerow(
                [s.tick, f"tick_{s.tick:04d}.png", s.label, s.shot, s.frame, s.basis]
            )
        return True
    require(
        args.out_dir and (args.capture or args.offline),
        "select --capture or --offline and --out-dir",
    )
    args.out_dir.mkdir(parents=True, exist_ok=True)
    times = None
    indices = {}
    digests = {"docs/TIMELINE_CUES.md": sha(ROOT / "docs/TIMELINE_CUES.md")}
    if args.capture:
        csv_path = args.frames_csv or Path(str(args.capture) + ".frames.csv")
        times = gates.frame_times(csv_path)
        indices = {s.tick: nearest(times, s.tick, args.c00_offset_s) for s in stills}
        files = extract(args.capture, times, indices.values(), temp)
        digests.update({p.name: sha(p) for p in (args.capture, csv_path)})
    else:
        require(
            not args.frames_csv and not args.c00_offset_s,
            "offline ticks already start at C00",
        )
    if args.observations:
        digests[args.observations.name] = sha(args.observations)
    sheets, colours = [], {}
    exrs = rgba = 0
    for s in stills:
        if times is None:
            path = args.offline / f"tick_{s.tick:04d}.png"
            source = "OFFLINE"
            digests[path.name] = sha(path)
        else:
            index = indices[s.tick]
            path = files[index]
            source = f"CAPTURE  #{index}  {times[index] / 1e6:.6f}s"
        image, has_alpha = load_sdr(path)
        rgba += int(has_alpha)
        exr = path.with_suffix(".exr")
        if args.full_report and exr.exists():
            require(
                gates.linear_image(exr).shape == image.shape,
                f"incompatible linear dump {exr}",
            )
            digests[exr.name] = sha(exr)
            exrs += 1
        ref_path = args.refs / f"{s.frame:05d}.png"
        digests["reference/" + ref_path.name] = sha(ref_path)
        ref = look.reference_image(s.frame)
        errors = grades(s.frame, ref, image, args.transfer)
        colours.update({key: (s.frame, e) for key, e in errors.items()})
        name = f"{s.label}_{s.shot}_f{s.frame:04d}_t{s.tick:04d}.png"
        sheet(args.out_dir / name, s, ref, image, errors, source, args.transfer)
        digests[name] = sha(args.out_dir / name)
        sheets.append((s, source, name))
    print(f"Wrote {len(sheets)} comparison sheets to {args.out_dir}")
    if args.full_report:
        ok = report(args, cues, shots, times, sheets, colours, exrs, rgba, digests)
        print(f"{verdict(ok)} comparison checks in {args.out_dir / 'comparison.md'}")
        return ok
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--plan", action="store_true", help="print required offline filenames as CSV"
    )
    mode.add_argument("--offline", type=Path, help="directory of tick_NNNN.png files")
    mode.add_argument("--capture", type=Path, help="recorded SDR MKV")
    p.add_argument("--frames-csv", type=Path, help="default is CAPTURE.frames.csv")
    p.add_argument(
        "--c00-offset-s",
        type=Fraction,
        default=Fraction(0),
        help="C00 seconds from capture start",
    )
    p.add_argument(
        "--s04-tick", type=int, help="override editorial alignment of S04 f0750"
    )
    p.add_argument("--transfer", choices=("srgb", "bt1886"), default="srgb")
    p.add_argument("--refs", type=Path, default=look.qa.FRAMES)
    p.add_argument("--out-dir", type=Path)
    p.add_argument(
        "--observations",
        type=Path,
        help="observed cue starts and ends for --full-report",
    )
    p.add_argument("--full-report", action="store_true")
    args = p.parse_args(argv)
    old = look.qa.FRAMES
    look.qa.FRAMES = args.refs
    look.reference_image.cache_clear()
    try:
        require(args.c00_offset_s >= 0, "C00 precedes capture")
        require(
            not args.observations or args.full_report,
            "use --full-report with --observations",
        )
        with tempfile.TemporaryDirectory() as folder:
            return 0 if compare(args, Path(folder)) else 1
    except (
        ValueError,
        OSError,
        KeyError,
        RuntimeError,
        subprocess.CalledProcessError,
        csv.Error,
    ) as e:
        print(f"FAIL {e}", file=sys.stderr)
        return 1
    finally:
        look.qa.FRAMES = old
        look.reference_image.cache_clear()


if __name__ == "__main__":
    sys.exit(main())
