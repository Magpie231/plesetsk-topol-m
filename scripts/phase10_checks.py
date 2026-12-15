"""Independent visual observations and G.9 source review for the Phase 10 report."""

import re
from fractions import Fraction

from audit_runtime_gates import csv_rows
from baker_io import ROOT, require


def observations(path, times, offset):
    """Return observed start/end seconds relative to C00, never inferred from the lock."""
    unit = "tick" if times is None else "frame"
    result = {}

    def seconds(text):
        n = int(text)
        require(n >= 0, "negative observation index")
        if times is None:
            return Fraction(n, 120)
        require(n < len(times), f"observation beyond capture: {n}")
        return Fraction(int(times[n]), 1_000_000) - offset

    for key, start, end in csv_rows(path, ["cue", "start_" + unit, "end_" + unit]):
        require(key not in result, f"duplicate observation {key}")
        a, b = seconds(start), seconds(end) if end else None
        require(b is None or b >= a, f"reversed observation {key}")
        result[key] = a, b
    return result


def reference_duration(row, shots):
    """Recover integer in-shot lengths from the nearest-tick lock, never across cuts."""
    if row["derived"] or not row["dur_ticks"]:
        return None
    ref = row["ref"]
    frames = round(Fraction(row["dur_ticks"] * 25, 120))
    require(
        abs(frames * 120 - row["dur_ticks"] * 25) <= 12.5,
        f"{row['id']} duration is not a quantised reference interval",
    )
    # A duration can continue beyond the primary view. Verify a continuous
    # interval exists in the primary or a documented alternate view.
    origins = {ref["shot"]: ref["frame"], **row["params"].get("cross_check_frames", {})}
    for shot, first in origins.items():
        low, high = shots[shot]
        if low <= first <= first + frames <= high:
            return Fraction(frames, 25)
    raise ValueError(f"{row['id']} lacks a continuous reference interval")


def timing(cues, shots, observed):
    require(observed.keys() <= cues.keys(), "unknown cue observation")
    results = {}
    previous = None
    for key, row in cues.items():
        start, end = observed.get(key, (None, None))
        tol = row["tol_ticks"]
        ref = reference_duration(row, shots)
        target = ref if ref is not None else Fraction(row["dur_ticks"], 120)
        limit = Fraction(1, 25) if ref is not None else Fraction(tol, 120)
        onset = None if start is None else start * 120 - row["tick"]
        duration = None if end is None else end - start - target
        ordered = start is not None and (previous is None or start >= previous)
        if start is not None:
            previous = start
        duration_ok = (duration is None and not row["dur_ticks"]) or (
            duration is not None and abs(duration) <= limit
        )
        results[key] = {
            "onset_ticks": onset,
            "tol_ticks": tol,
            "duration_error": duration,
            "limit": limit,
            "reference": ref,
            "ordered": ordered,
            "passed": ordered and abs(onset) <= tol and duration_ok,
        }
    return results


SHADERS = {".glsl", ".vert", ".frag", ".comp", ".geom", ".tesc", ".tese"}
FORBIDDEN = {
    "reference path": r"(?<!\w)(?:refs|motion_studies)[\\/]+|aLLJIVimP7M|Sarmat-launch",
    "key art": r"(?<![a-z0-9])K00(?![a-z0-9])",
    "video decoder": r"(?:lib)?av(?:codec|format|util|filter)|swscale|ffmpeg|"
    r"libvlc|libmpv|QMediaPlayer|QVideoSink|Qt6?::Multimedia|"
    r"VideoCapture|decodebin|avdec_|(?:h26[45]|av1|vp[89])dec|dav1d",
}
NUMBER = r"([+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?f?)"
RGB = re.compile(
    r"\bvec[34]\s*\(\s*" + r"\s*,\s*".join([NUMBER] * 3) + r"\s*[,)]", re.IGNORECASE
)
LIGHTING = re.compile(
    r"blinn[\s_-]*phong|\bphong\b|"
    r"\bpow\s*\(\s*(?:(?:max|clamp)\s*\(\s*)?(?:dot\s*\(|n_?dot_?h\b)",
    re.IGNORECASE,
)


def scan(root=ROOT):
    """Report path, one-based line and rule. Shader matches need human review."""
    hits = []
    count = 0
    for folder in ("src", "tools", "assets/processed"):
        base = root / folder
        files = sorted(
            p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts
        )
        require(files, f"missing or empty scan root {base}")
        for path in files:
            count += 1
            name = path.relative_to(root).as_posix()
            for rule, pattern in FORBIDDEN.items():
                if re.search(pattern, name, re.IGNORECASE):
                    hits.append((name, 0, rule))
            if path.suffix.lower() in {".mkv", ".webm", ".mp4", ".mov"}:
                hits.append((name, 0, "video file"))
            with path.open("rb") as stream:
                head = stream.read(8192)
                if b"\0" in head:
                    continue
                text = (head + stream.read()).decode("utf-8", errors="replace")
            for i, line in enumerate(text.splitlines(), 1):
                for rule, pattern in FORBIDDEN.items():
                    # The approved offline capture script verifies output via the CLI.
                    if name == "tools/qa-capture.sh" and rule == "video decoder":
                        line = re.sub(r"\bffmpeg\b", "", line)
                    if re.search(pattern, line, re.IGNORECASE):
                        hits.append((name, i, rule))
            if path.suffix.lower() not in SHADERS:
                continue
            code = re.sub(
                r"//[^\n]*|/\*.*?\*/",
                lambda m: "\n" * m[0].count("\n") + " ",
                text,
                flags=re.DOTALL,
            )
            for m in LIGHTING.finditer(code):
                hits.append(
                    (name, 1 + code.count("\n", 0, m.start()), "Blinn-Phong heuristic")
                )
            for m in RGB.finditer(code):
                r, g, b = (float(x.rstrip("fF")) for x in m.groups())
                nearby = path.stem + " " + code[max(0, m.start() - 90) : m.start()]
                if r > g >= b and (
                    r >= 0.8
                    or re.search("fire|flame|hot|ember|thermal", nearby, re.IGNORECASE)
                ):
                    hits.append(
                        (name, 1 + code.count("\n", 0, m.start()), "literal fire RGB")
                    )
    return count, hits
