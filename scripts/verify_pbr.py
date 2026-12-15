"""WO-011 offline checks. Screen-space tangent basis is right, up, toward viewer."""

import json

import cv2
import numpy as np
from audit_inputs import PLATES
from baker_io import LUMA, ROOT, read_png, require, sha
from plate_materials import TABLE

SUFFIXES = {"albedo", "normal", "rough", "metal", "height", "ao", "shadowcatch", "matid"}
DIRECTIONS = ("RLT", "BBF", "emissive", "density")


def complete_set():
    names = {p for p in PLATES if p.startswith("P") and not p.endswith("_white")}
    expected = {f"{name}_{key}.png" for name in names for key in SUFFIXES}
    expected.update(
        [
            "P08_toggle_housing_emissive.png",
            "thermal_lut.png",
            "curl_height.png",
            "curl_flow.png",
            "bluenoise_256.png",
        ]
    )
    return expected | {f"sixway_{axis}.png" for axis in DIRECTIONS}


def check_inventory(files):
    missing = complete_set() - set(files)
    require(not missing, f"Missing products {sorted(missing)}")


def project_controls(samples):
    """Resolve world-space vectors analytically in the camera basis."""
    nx, ny, nz = samples[:, 2:5].T
    ex, ey, ez = samples[:, 5:8].T
    horizontal = np.hypot(ex, ey)
    radius = np.hypot(horizontal, ez)
    right = (ex * ny - ey * nx) / horizontal
    up = (horizontal * nz - ez * (ex * nx + ey * ny) / horizontal) / radius
    front = (ex * nx + ey * ny + ez * nz) / radius
    return np.stack([right, up, front], 1) / np.linalg.norm(samples[:, 2:5], axis=1, keepdims=True)


def sweep(normals, reference):
    """Compare Lambertian transport with independent unpacked floating-point probes."""
    az = np.radians(np.arange(0, 360, 5))
    for elevation in (15, 45, 75):
        el = np.radians(elevation)
        light = np.stack(
            [np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.full_like(az, np.sin(el))]
        )
        observed = np.maximum(0, normals @ light)
        expected = np.maximum(0, reference @ light)
        require(
            np.max(np.abs(observed - expected)) < 5.0e-5,
            f"OpenGL +Y or normal response mismatch at {elevation} degrees",
        )


def backlight(normal, rgba, ao):
    """A unit rear emitter against an AO-weighted 18% ambient baseline."""
    inside = cv2.erode((rgba[..., 3] >= 32768).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(
        bool
    )
    require(inside.any(), "empty backlight receiver")
    luminance = (rgba[inside, :3] / 65535.0) @ LUMA
    baseline = luminance * (0.18 * ao[inside] / 65535.0)
    require(baseline.mean() > 0, "black receiver")
    direct = luminance * np.maximum(0, -normal[..., 2][inside])
    rise = float(direct.mean() / baseline.mean())
    require(rise <= 0.10, f"back-lit interior rise {rise:.3%}")
    return rise


def stack(root, name, entries):
    def get(suffix):
        return read_png(root / f"{name}_{suffix}.png")

    for suffix in SUFFIXES:
        e = entries[f"{name}_{suffix}"]
        require(
            e["source"] == name and e["file"] == e["id"] + ".png" and e["role"] == "pbr_" + suffix,
            "PBR map/source mismatch",
        )
        require(
            (e["height"], e["width"]) == ((3840, 2160) if name.startswith("P06") else (2160, 3840)),
            "incorrect native size",
        )
    nentry = entries[name + "_normal"]
    probe = name + "_normals.json"
    require(
        probe in nentry["sidecars"] and nentry["convention"] == "OpenGL +Y", "missing normal controls"
    )
    samples = np.asarray(json.loads((root / probe).read_text())["samples"])
    require(samples.shape == (1024, 8) and np.isfinite(samples).all(), "invalid normal controls")
    x, y = samples[:, :2].astype(int).T
    normal = get("normal").astype(np.float32) / 32767.5 - 1.0
    idx = get("matid")
    active = idx != 0
    require(np.all(active[y, x]), "empty sample")
    require(np.max(np.abs(np.sum(normal[active] ** 2, axis=1) - 1)) < 0.0001, "non-unit normal")
    sweep(normal[y, x], project_controls(samples))
    albedo = get("albedo")
    require(np.array_equal(active, albedo[..., 3] > 0), "material coverage mismatch")
    rise = backlight(normal, albedo, get("ao"))
    del normal
    require(idx.max() < len(TABLE), "unknown material")
    rough = get("rough").astype(np.float32) / 65535
    metal = get("metal")
    low, high, flag = np.array([v[1:4] for v in TABLE.values()], np.float32).T
    require(
        np.all(rough >= low[idx] - 1 / 65535) and np.all(rough <= high[idx] + 1 / 65535),
        "roughness outside material range",
    )
    require(np.all(metal == flag[idx] * np.iinfo(metal.dtype).max), "incorrect metalness")
    if name[:3] in ("P01", "P02"):
        require((idx == 1).any() and (idx == 2).any(), "missing wet or dry concrete")
    if name[:3] in ("P01", "P02", "P03", "P08"):
        (font,) = entries[name + "_albedo"]["fonts"]
        require(
            font["licence"] == "OFL-1.1"
            and font["file"].endswith(".ttf")
            and len(font["sha256"]) == 64,
            "type provenance",
        )
        if name.startswith("P08"):
            legend = entries[name + "_emissive"]
            require(
                legend["file"] == name + "_emissive.png"
                and legend["fonts"] == [font]
                and legend["transfer"] == "linear"
                and legend["source"] == name,
                "legend metadata",
            )
            emissive = get("emissive")
            require(
                font["text"] == "ПУСК"
                and emissive.shape == idx.shape
                and emissive.max() == 65535
                and not emissive[~active].any(),
                "missing or misplaced legend",
            )
    return f"PASS G.4 {name} — 72 azimuths × 3 elevations, rear rise {rise:.5%}"


def verify_stacks(root, doc):
    entries = {v["id"]: v for v in doc["assets"]}
    if not any(e["role"].startswith("pbr_") or e["id"].endswith("_albedo") for e in entries.values()):
        return
    require(len(doc["materials"]) == len(TABLE), "missing material table")
    for i, (name, lo, hi, metal, f0) in TABLE.items():
        require(
            doc["materials"][str(i)]
            == {
                "name": name,
                "roughness": [lo, hi],
                "metal": metal,
                "f0": f0 if f0 is not None else "base_colour",
            },
            "material table mismatch",
        )
    for name in sorted(PLATES):
        if name.startswith("P") and not name.endswith("_white"):
            yield stack(root, name, entries)


def verify_smoke(root, entries):
    byid = {e["id"]: e for e in entries}
    if not any(e.startswith("sixway_") for e in byid):
        return
    meta = json.loads((root / "sixway.json").read_text())
    require(meta["grid"] == [4, 6] and len(meta["samples"]) == 24, "missing flipbook samples")
    source = json.loads((ROOT / "assets/motion_studies/MANIFEST.json").read_text())
    (study,) = [e for e in source["assets"] if e["id"] == "M01"]
    require(meta["study_sha256"] == study["sha256"], "wrong motion study")
    require(
        meta["RLT"] == ["right", "left", "top"] and meta["BBF"] == ["bottom", "back", "front"],
        "directional convention",
    )
    for p in ("curl_flow.png", "curl_height.png"):
        require(sha(root / p) == meta["inputs"][p], "curl input changed")
    for axis in DIRECTIONS:
        entry = byid["sixway_" + axis]
        require(
            entry["grid"] == meta["grid"]
            and entry["tileable"]
            and entry["source"] == "M01"
            and entry["transfer"] == "linear"
            and entry["alpha"] == "none"
            and entry["blend"] == "n/a"
            and "sixway.json" in entry["sidecars"],
            "six-way metadata",
        )
        data = read_png(root / entry["file"])
        require(
            data.shape == ((1024, 1536, 3) if axis in ("RLT", "BBF") else (1024, 1536)),
            "six-way channel layout",
        )
        require(np.ptp(data) > 0, "empty six-way atlas")
