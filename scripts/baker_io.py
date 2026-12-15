"""I/O shared by the offline bakers. No implicit writes to production assets."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DRY = Path("/tmp/phase04_dryrun")
LUMA = np.array([0.2126, 0.7152, 0.0722])


def require(condition, why):
    if not condition:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def read_png(path):
    pixels = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    require(pixels is not None and pixels.dtype in (np.uint8, np.uint16), f"invalid PNG {path}")
    if pixels.ndim == 3:
        pixels = cv2.cvtColor(pixels, cv2.COLOR_BGRA2RGBA if pixels.shape[2] == 4 else cv2.COLOR_BGR2RGB)
    return pixels


def save_png(path, image, *, compression=6):
    require(image.dtype in (np.uint8, np.uint16), f"bad depth for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if image.ndim == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGRA if image.shape[2] == 4 else cv2.COLOR_RGB2BGR)
    require(cv2.imwrite(str(path), image, [cv2.IMWRITE_PNG_COMPRESSION, compression]), str(path))


def register(out, tool, records, *, metadata=None):
    """Merge a single baker's products, retaining other bakers' entries."""
    path = out / "MANIFEST.json"
    manifest = json.loads(path.read_text()) if path.exists() else {"schema": 1, "assets": []}
    entries = {entry["file"]: entry for entry in manifest["assets"]}
    for filename, role, source, tileable, sidecars in records:
        image = read_png(out / filename)
        entries[filename] = dict(
            id=Path(filename).stem, file=filename, sha256=sha(out / filename),
            width=image.shape[1], height=image.shape[0], bit_depth=image.dtype.itemsize*8,
            transfer="linear", alpha="none", blend="n/a", role=role, source=source,
            phase=4, tool=Path(tool).name, version="1.0", upscale_factor=1.0,
            tileable=tileable, sidecars={s: sha(out / s) for s in sidecars})
        if metadata:
            entries[filename].update(metadata[filename])
    manifest["assets"] = [entries[k] for k in sorted(entries)]
    save_json(path, manifest)


def seam_metrics(image):
    """G.2: test every wrap step, separately for each axis and channel."""
    a = image.astype(np.float64)
    if a.ndim == 2:
        a = a[..., None]
    require(np.isfinite(a).all() and min(a.shape[:2]) > 1, "invalid tile")
    results = {}
    for axis, label in enumerate(("y", "x")):
        data = np.moveaxis(a, axis, 0)
        interior = np.abs(np.diff(data, axis=0))
        limit = interior.mean(axis=(0, 1)) + 3 * interior.std(axis=(0, 1))
        wrap = np.abs(data[0]-data[-1]).max(axis=0)
        require(np.all(wrap <= limit + 1e-10), f"seam {label}: max {wrap}, limit {limit}")
        results[label] = {"max": wrap.tolist(), "limit": limit.tolist()}
    return results
