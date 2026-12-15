"""WO-005. Offline scenery and unmarked, nonfunctional exterior VFX props.

Run via blender -b --factory-startup --python-exit-code 1 -P
scripts/render_raw_plates_blender.py -- [P00 P01 ...] [--out-dir DIR].
Pass --preview for reduced-resolution look development outside assets.
This script reads composition data only. No source imagery is mapped onto surfaces.
"""

import argparse
import hashlib
import json
import math
import random
import re
import sys
from math import cos, pi, radians, sin, tan
from pathlib import Path

import bpy
import numpy as np
import yaml
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets/raw_plates"
SEED = 610305
VERSION = bpy.app.version_string


def canonical(doc, key):
    text = (ROOT / "docs" / doc).read_text()
    (block,) = re.findall(rf"^```yaml {key}\n(.*?)^```$", text, re.MULTILINE | re.DOTALL)
    result = yaml.safe_load(block)
    assert result["locked"] and result["version"] == 1
    return result


lock = canonical("CONTRACT.md", "anchors")
A = lock["anchors"]
C = lock["camera"]
W, H = [lock["canvas"][i + "_px"] for i in ("width", "height")]
F = H / (2 * tan(radians(C["vfov_deg"]) / 2))
Z = C["height_m"]
D = F / lock["scale"]["px_per_m"]
TILT = math.atan((C["horizon_y"] - C["principal_point"][1]) * H / F)
plate_names = [
    "P00_sky",
    "P01_pad_dormant",
    "P02_pad_open",
    "P03_lid_closed",
    "P04_lid_open125",
    "P05_lid_edge",
    "P06_hull",
    "P07_sabot_1",
    "P07_sabot_2",
    "P07_sabot_3",
    "P07_sabot_4",
    "P07_sabot_5",
    "P08_toggle_housing",
    "P09_guard_closed",
    "P10_guard_open",
    "P11_switch_thrown",
    "K00_master_key_art",
]
PAIRS = {name for name in plate_names if name.startswith(("P06", "P07", "P09", "P10"))}
prompts = {
    "P00": "Low stratus with a pearl-grey ceiling, a pale mauve horizon and no direct sun.",
    "P01": "Birch and spruce woodland, irregular damp concrete pours, weathered olive disc, black sky.",
    "P02": "Matching poured apron and autumn woodland, recessed olive panels and stepped trim, black sky.",
    "P03": "Isolate the olive painted disc from the closed set, with worn radial seams.",
    "P04": "Isolate the tilted set piece with its ribbed underside in view.",
    "P05": "Thin edge-on inventory view with a vertical weathered rim and worn trim.",
    "P06": "Full-length blank charcoal silhouette on a native-scale portrait canvas.",
    "P07": "Single curled dark composite ribbon with a worn rim and small raised pads.",
    "P08": "Unmarked brushed metal console with a recessed nameplate and toggle.",
    "P09": "Translucent ruby acrylic cover over a blank console silhouette, lowered.",
    "P10": "Translucent ruby acrylic cover over a blank console silhouette, raised.",
    "P11": "Isolated brushed metal lever in its alternate pose.",
    "K00": "Cinematic orange-white burst, turbulent shadowed billows, warm spill on wet concrete.",
}


def srgb(rgb):
    return tuple((v / 3294.6 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in rgb) + (1.0,)


def node(kind, **attrs):
    n = tree.nodes.new("ShaderNode" + kind)
    for name, value in attrs.items():
        setattr(n, name, value)
    return n


def put(n, i, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, n.inputs[i])
    else:
        n.inputs[i].default_value = value


def op(kind, *args):
    n = node("Math", operation=kind)
    for i, v in enumerate(args):
        put(n, i, v)
    return n.outputs[0]


def mul(a, b):
    return op("MULTIPLY", a, b)


def add(a, b):
    return op("ADD", a, b)


def vector(kind, a, b):
    n = node("VectorMath", operation=kind)
    put(n, 0, a)
    put(n, 1, b)
    return n.outputs[0]


def channel(v, i):
    n = node("SeparateXYZ")
    put(n, 0, v)
    return n.outputs[i]


def noise(coord, scale, detail=4, rough=0.58, distortion=0.0):
    n = node("TexNoise")
    for k, v in [
        ("Vector", coord),
        ("Scale", scale),
        ("Detail", detail),
        ("Roughness", rough),
        ("Distortion", distortion),
    ]:
        put(n, k, v)
    return n.outputs["Fac"]


def ramp(f, stops):
    n = node("ValToRGB")
    put(n, 0, f)
    r = n.color_ramp
    r.elements.remove(r.elements[1])
    for i, (pos, col) in enumerate(stops):
        e = r.elements.new(pos) if i else r.elements[0]
        e.position = pos
        e.color = srgb(col) if isinstance(col, tuple) else (col, col, col, 1)
    return n.outputs[0]


def blend(f, a, b, mode="MIX"):
    n = node("MixRGB", blend_type=mode)
    for i, v in enumerate((f, a, b)):
        put(n, i, v)
    return n.outputs[0]


def material(name):
    global tree, output
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    output = node("OutputMaterial")
    return m


def surface(col, rough=0.7, opacity=1, *, unlit=False, normal=None, metal=0):
    if lit and not unlit:
        shader = node("BsdfPrincipled")
        put(shader, "Base Color", col)
        put(shader, "Roughness", rough)
        put(shader, "Metallic", metal)
        if normal is not None:
            put(shader, "Normal", normal)
    else:
        shader = node("Emission")
        put(shader, 0, col)
    result = shader.outputs[0]
    if opacity != 1:
        n = node("MixShader")
        put(n, 0, opacity)
        put(n, 1, node("BsdfTransparent").outputs[0])
        put(n, 2, result)
        result = n.outputs[0]
    put(output, "Surface", result)


def mesh(name, verts, faces, mat=None, parent=None):
    geo = bpy.data.meshes.new(name)
    geo.from_pydata(verts, [], faces)
    geo.update()
    obj = bpy.data.objects.new(name, geo)
    scene.collection.objects.link(obj)
    if mat:
        geo.materials.append(mat)
    obj.parent = parent
    return obj


def canvas(key):
    return (H, W) if key == "P06" else (W, H)


def reset(key):
    global scene, cam, rng, lit
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=True)
    bpy.data.orphans_purge(do_recursive=True)
    lit = key == "K00"
    rng = random.Random(SEED)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    s = scene.cycles
    s.samples = (16 if lit else 2) if args.preview else (20 if lit else 6)
    s.seed = SEED
    s.use_adaptive_sampling = False
    s.use_denoising = False
    s.max_bounces = 2 if lit else 0
    s.transparent_max_bounces = 12
    s.volume_biased = True
    if lit:
        s.use_auto_tile = True
        s.tile_size = 512
    s.volume_bounces = 1
    s.volume_step_rate = 1.25
    s.volume_max_steps = 70
    s.pixel_filter_type = "BOX"
    r = scene.render
    r.resolution_x, r.resolution_y = canvas(key)
    r.resolution_percentage = 25 if args.preview else 100
    r.dither_intensity = 0
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "16"
    r.image_settings.compression = 40
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Seamless")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs[0].default_value = (0, 0, 0, 1)
    data = bpy.data.cameras.new("Editorial")
    data.sensor_fit = "VERTICAL"
    data.sensor_height = 24
    data.lens = F * 24 / H
    data.clip_end = 1200
    cam = bpy.data.objects.new("Editorial", data)
    scene.collection.objects.link(cam)
    cam.location = (0, 0, Z)
    cam.rotation_euler = (pi / 2 + TILT, 0, 0)
    scene.camera = cam


def at(xy, depth=None, height=0):
    """Ray through a normalized canvas point to a Y or Z plane."""
    x, y = xy
    u = (x - C["principal_point"][0]) * W / F
    v = (C["principal_point"][1] - y) * H / F
    ray = Vector((u, cos(TILT) - v * sin(TILT), sin(TILT) + v * cos(TILT)))
    k = depth / ray.y if depth is not None else (height - Z) / ray.z
    return Vector((0, 0, Z)) + k * ray


def sky():
    m = material("Fractus")
    uv = node("TexCoord").outputs["Window"]
    t = vector("MULTIPLY", uv, (1.35, 1.6, 1))
    height = channel(uv, 1)
    f = add(
        height,
        add(
            mul(0.29, add(noise(t, 3, 5, 0.55), -0.5)),
            mul(0.155, add(noise(vector("MULTIPLY", t, (1, 2.8, 1)), 5, 6), -0.5)),
        ),
    )
    col = ramp(
        f,
        [
            (0, (174, 172, 179)),
            (0.37, (175, 173, 180)),
            (0.48, (177, 175, 182)),
            (0.57, (173, 171, 178)),
            (0.69, (181, 180, 187)),
            (0.87, (195, 193, 201)),
            (1, (199, 198, 205)),
        ],
    )
    surface(col, unlit=True)
    return mesh(
        "Cloud deck",
        [(-650, 400, -400), (650, 400, -400), (650, 400, 480), (-650, 400, 480)],
        [(0, 1, 2, 3)],
        m,
    )


def group(name, loc=(0, 0, 0), angles=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = loc
    obj.rotation_euler = angles
    return obj


def bevel(obj, amount, edge=None):
    if amount:
        b = obj.modifiers.new("Rolled edge", "BEVEL")
        b.width = amount
        b.segments = 3
        if edge:
            obj.data.materials.append(edge)
            b.material = 1
    return obj


def box(loc, size, m, p=None, b=0, edge=None, rot=(0, 0, 0)):
    x, y, z = [v * 0.5 for v in size]
    vs = [(i * x, j * y, k * z) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    obj = mesh(m.name, vs, faces, m, p)
    obj.location = loc
    obj.rotation_euler = rot
    return bevel(obj, b, edge)


def lathe(loc, profile, m, p=None, n=80, rot=(0, 0, 0), cap=True):
    vs = [(r * cos(i * 2 * pi / n), r * sin(i * 2 * pi / n), z) for r, z in profile for i in range(n)]
    fs = []
    for k in range(len(profile) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            fs.append((a, b, b + n, a + n))
    if cap:
        fs.extend([tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))])
    obj = mesh(m.name, vs, fs, m, p)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def disc(loc, r, h, m, p=None, n=96, rot=(0, 0, 0)):
    return lathe(loc, [(r, -h / 2), (r, h / 2)], m, p, n, rot)


def band(loc, r, w, h, m, p=None, n=160):
    return lathe(loc, [(r, 0), (r, h), (r - w, h), (r - w, 0), (r, 0)], m, p, n, cap=False)


def beam(a, b, r, m, p=None, n=8):
    v = Vector(b) - Vector(a)
    return disc(
        (Vector(b) + Vector(a)) * 0.5, r, v.length, m, p, n, v.to_track_quat("Z", "Y").to_euler()
    )


def tone(name, base, spread=0.18, grain=32, brush=None, alpha=1, wear=False):
    m = material(name)
    xyz = node("TexCoord").outputs["Object"]
    scale = vector("MULTIPLY", xyz, brush) if brush else xyz
    broad = noise(xyz, 2.7, 5)
    detail = noise(scale, grain, 3, 0.63)
    f = add(mul(0.38, broad), mul(0.62, detail))
    dark, light = [tuple(max(6, min(245, c * (1 + k * spread))) for c in base) for k in (-1, 1)]
    col = ramp(f, [(0.22, dark), (0.78, light)])
    if wear:
        speckle = add(mul(0.6, noise(xyz, 13, 5, 0.68)), mul(0.4, noise(xyz, 141, 2)))
        col = blend(ramp(speckle, [(0.62, 0), (0.70, 1)]), col, srgb((99, 65, 43)))
        col = blend(ramp(detail, [(0.74, 0), (0.83, 0.7)]), col, srgb((157, 142, 121)))
        if name in {
            "Olive enamel",
            "Faded enamel",
            "Weathered green",
            "Deep moss",
            "Satin nickel",
            "Worn edge",
        }:
            # Runs in old paint and fine abrasion across the grain.
            streak = noise(vector("MULTIPLY", xyz, (1.5, 1, 0.11)), 38, 5, 0.64, 0.19)
            wear_field = add(mul(0.62, broad), mul(0.38, streak))
            col = blend(
                ramp(wear_field, [(0.46, 0), (0.65, 0.33), (0.73, 0.55)]), col, srgb((125, 115, 86))
            )
            flakes = add(mul(0.59, wear_field), mul(0.41, noise(xyz, 66, 3, 0.73)))
            col = blend(ramp(flakes, [(0.625, 0), (0.643, 0.79)]), col, srgb((76, 49, 37)))
            scratch = noise(vector("MULTIPLY", xyz, (0.036, 1, 0.18)), 215, 2, 0.58)
            col = blend(
                ramp(scratch, [(0.61, 0), (0.72, 0.18), (0.82, 0.46)]), col, srgb((173, 164, 142))
            )
    surface(col, 0.45 if brush else 0.7, alpha, metal=0.5 if brush else 0)
    return m


def metals():
    return (
        tone("Graphite", (39, 39, 36), 0.35),
        tone("Worn edge", (133, 126, 111), 0.42, 90, wear=True),
        tone("Etched alloy", (166, 161, 152), 0.25, 11, (0.28, 41, 13), wear=True),
        tone("Oxide", (105, 69, 55), 0.46, 56, wear=True),
    )


def switch_art(key):
    dark, edge, steel, _rust = metals()
    panel = tone("Satin nickel", (133, 132, 125), 0.32, 9, (0.18, 31, 4), wear=True)
    pewter = tone("Machine grey", (92, 95, 93), 0.22, 70)
    brass = tone("Brass", (143, 110, 65), 0.32, 35)
    p = group("Console", at((0.5, 0.52), 8.8), (radians(67), 0, radians(-9)))
    if key == "P08":
        box((0, 0, -0.31), (4.12, 5.86, 0.65), pewter, p, 0.18, edge)
        box((0, 0, 0.02), (4.04, 5.78, 0.14), dark, p, 0.07)
        box((0, 0, 0.135), (3.99, 5.73, 0.14), panel, p, 0.065, steel)
        box((0, -1.85, 0.205), (3.12, 1.01, 0.06), dark, p, 0.028)
        box((0, -1.85, 0.235), (3.03, 0.93, 0.07), edge, p, 0.03, steel)
        box((0, -1.85, 0.271), (2.79, 0.70, 0.015), pewter, p, 0.007)
        for x in (-1.66, 1.66):
            for y in (-2.56, 2.56):
                disc((x, y, 0.21), 0.171, 0.024, dark, p)
                band((x, y, 0.208), 0.189, 0.016, 0.009, _rust, p)
                band((x, y, 0.214), 0.164, 0.009, 0.009, edge, p)
                bevel(disc((x, y, 0.23), 0.147, 0.04, steel, p), 0.011, pewter)
                disc((x, y, 0.254), 0.127, 0.014, edge, p)
                box(
                    (x, y, 0.265),
                    (0.226, 0.027, 0.014),
                    dark,
                    p,
                    0.005,
                    rot=(0, 0, rng.uniform(0, pi)),
                )
        for x in (-1.42, 1.42):
            disc((x, -1.85, 0.284), 0.052, 0.02, dark, p)
            disc((x, -1.85, 0.297), 0.043, 0.02, steel, p, 6)
        for x in (-1.06, 1.06):
            box((x, 1.57, 0.31), (0.21, 0.75, 0.21), pewter, p, 0.05, steel)
            disc((x, 1.9, 0.48), 0.21, 0.29, steel, p, 48, (0, pi / 2, 0))
        for z, r, h, m, n in [
            (0.23, 0.96, 0.05, dark, 96),
            (0.275, 0.91, 0.07, pewter, 96),
            (0.335, 0.82, 0.05, steel, 96),
            (0.422, 0.737, 0.142, edge, 6),
            (0.49, 0.67, 0.049, panel, 6),
            (0.524, 0.525, 0.04, dark, 96),
            (0.565, 0.498, 0.06, brass, 96),
            (0.60, 0.42, 0.09, dark, 96),
        ]:
            disc((0, 0.27, z), r, h, m, p, n)
        for i in range(4):
            disc((0, 0.27, 0.627 + i * 0.052), 0.391 - i * 0.04, 0.04, pewter, p)
    if key in ("P08", "P11"):
        lever = group("Knob", (0, 0.27, 0.71), (radians(49 if key == "P08" else -32), 0, 0), p)
        lathe(
            (0, 0, 0),
            [
                (0.2, -0.1),
                (0.21, 0),
                (0.152, 0.16),
                (0.138, 0.78),
                (0.24, 1.58),
                (0.23, 1.65),
                (0.19, 1.7),
            ],
            steel,
            lever,
        )
        disc((0, 0, 1.68), 0.217, 0.045, pewter, lever)
        disc((0, 0, 1.711), 0.195, 0.02, panel, lever)
        for i in range(12):
            disc((0, 0, 1.17 + i * 0.032), 0.19 + i * 0.004, 0.008, edge, lever)
    else:
        ruby = tone("Cast ruby", (184, 17, 26), 0.16, 23, alpha=0.68)
        lip = tone("Ruby edge", (120, 11, 16), 0.17, 36, alpha=0.88)
        rim = tone("Acrylic return", (218, 30, 29), 0.14, 32, alpha=0.82)
        # Same pivot in both plates. The raised catalogue view is centred separately.
        if key == "P10":
            cam.data.shift_y = 0.34
        hood = group("Acrylic", (0, 1.9, 0.48), (-radians(116 if key == "P10" else 0), 0, 0), p)
        disc((0, 0, 0), 0.218, 1.91, lip, hood, 80, (0, pi / 2, 0))
        disc((0, 0, 0), 0.096, 2.52, steel, hood, 72, (0, pi / 2, 0))
        for x in (-0.91, 0.91):
            box((x, -0.704, 0.869), (0.14, 2.041, 2.041), lip, hood, 0.059, rim)
            box((x, -2.12, 0.96), (0.14, 0.89, 1.81), lip, hood, 0.06, rim, (-0.12, 0, 0))
        box((0, -1.16, 1.897), (2.03, 2.84, 0.154), ruby, hood, 0.074, rim)
        box((0, -2.88, 1.529), (2.03, 1.05, 0.164), ruby, hood, 0.068, rim, (0.91, 0, 0))
        box((0, -3.19, 0.634), (2.01, 0.161, 1.049), ruby, hood, 0.073, rim)
        box((0, -3.25, 0.165), (2.13, 0.37, 0.18), lip, hood, 0.071, rim)
        for x in (-0.73, 0.73):
            box((x, -1.209, 1.976), (0.059, 2.45, 0.04), rim, hood, 0.017)


def ribbons(index, parent=None):
    charcoal = tone("Woven carbon", (32, 31, 28), 0.41, 61, (1, 1, 5), wear=True)
    worn = tone("Laminate", (62, 56, 46), 0.48, 52, wear=True)
    if parent is None:
        parent = group(
            "Cutout",
            at((0.5, 0.50), 7),
            (0.18 + 0.115 * index, -0.60 + 0.18 * index, (-0.52 + 0.15 * index)),
        )
    width = 0.21 + 0.025 * index
    points, quads = [], []
    for i in range(101):
        u = i / 100 - 0.5
        t = u * (1.23 + 0.14 * index)
        x = 5.65 * sin(t) / (1.23 + 0.14 * index)
        z = 5.65 * (cos(t) - 0.92) / (1.23 + 0.14 * index)
        for dy, dz in ((-width, 0), (width, 0), (width, -0.097), (-width, -0.097)):
            points.append((x + dz * sin(t), dy + 0.045 * sin(8 * u), z + dz * cos(t)))
        if i:
            for j in range(4):
                a, b = (i - 1) * 4 + j, (i - 1) * 4 + (j + 1) % 4
                quads.append((a, b, b + 4, a + 4))
        if i in (9, 32, 68, 91):
            box((x, 0, z + 0.021), (0.19, width * 1.75, 0.115), worn, parent, 0.02, rot=(0, t, 0))
    quads += [(0, 1, 2, 3), (403, 402, 401, 400)]
    bevel(mesh("Curve", points, quads, charcoal, parent), 0.012, worn)


def silhouette():
    # An unmarked display miniature, scaled as a single inventory portrait.
    scale = lock["scale"]
    # Keep the same art mesh. This inventory crop has a constant pixel scale
    # along the entire silhouette and uses the long side of the canvas.
    h = 5.66
    cam.data.type = "ORTHO"
    cam.data.shift_x = 0.5 / W  # Odd pixel width on an even-sized portrait.
    cam.data.ortho_scale = W * h / (scale["px_per_m"] * scale["hull_length_m"])
    cam.rotation_euler = (pi / 2, 0, 0)
    cam.location = (0, 0, 0)
    r = 0.5 * h * scale["hull_diameter_m"] / scale["hull_length_m"]
    slate = tone("Slate", (39, 39, 36), 0.33, 104)
    ink = tone("Rubber", (24, 25, 24), 0.35, 47)
    carbon = tone("Composite", (32, 33, 31), 0.28, 123, (1, 1, 3))
    p = group("Portrait", (0, 6.55, 0))
    profile = [
        (r * k, (z - 0.5) * h)
        for k, z in [
            (0.91, 0),
            (1, 0.012),
            (1, 0.68),
            (0.94, 0.74),
            (0.86, 0.77),
            (0.86, 0.84),
            (0.77, 0.89),
            (0.6, 0.931),
            (0.35, 0.97),
            (0.079, 0.999),
            (0.04, 1),
        ]
    ]
    lathe((0, 0, 0), profile, carbon, p, 128)
    for z in (0.02, 0.22, 0.44, 0.66):
        disc((0, 0, h * (z - 0.5)), r * 1.001, 0.03, ink, p)
        disc((0, 0, h * (z - 0.5) + 0.019), r * 1.001, 0.006, slate, p)


def set_paints():
    global olive, pale, seam, ferric, moss, patina, ferrule, ink
    olive = tone("Olive enamel", (77, 87, 63), 0.32, 63, wear=True)
    pale = tone("Faded enamel", (94, 103, 81), 0.25, 52, wear=True)
    moss = tone("Deep moss", (48, 58, 39), 0.31, 14, wear=True)
    patina = tone("Weathered green", (59, 70, 54), 0.36, 84, wear=True)
    ink, ferrule, seam, ferric = metals()


def collar_space():
    # Fit the stage ellipse by projecting both depth extrema to the apron.
    rim = A["A03_collar_rim"]
    x, y = rim["center"]
    lo, hi = [at((x, y + k * rim["ry_px"] / H), height=0.16) for k in (1, -1)]
    center = (lo + hi) * 0.5
    ry = (hi.y - lo.y) / 2
    rx = rim["rx_px"] * math.sqrt(lo.y * hi.y) / F
    p = group("Scenic ellipse", center)
    p.scale = (rx, ry, 1)
    # Off-axis perspective shears a ground circle. Counter-shear to the art ellipse.
    p.rotation_euler.z = -0.023
    return p


def hero_disc(key):
    set_paints()
    p = collar_space()
    if key in ("P01", "P02", "K00"):
        clay = tone("Seal", (47, 46, 39), 0.42, 52)
        void = tone("Recess", (19, 22, 17), 0.53, 51)
        band((0, 0, -0.18), 1.085, 0.148, 0.045, clay, p, 192)
        for r, w, z, h, m in [
            (1.06, 0.09, -0.145, 0.04, ferrule),
            (1.028, 0.04, -0.13, 0.066, patina),
            (1.005, 0.048, -0.12, 0.12, pale),
            (0.957, 0.039, -0.21, 0.196, moss),
            (0.938, 0.025, -0.064, 0.042, olive),
            (0.916, 0.051, -0.245, 0.047, patina),
            (0.894, 0.03, -0.203, 0.026, pale),
        ]:
            band((0, 0, z), r, w, h, m, p, 200)
        # Stage scenery: irregular enamel panels and trim in a shallow recess.
        # The through-cut floor exposes a sculpted backdrop behind the lip.
        lining = tone("Streaked lining", (55, 63, 49), 0.44, 7, (3, 3, 0.2), wear=True)
        band((0, 0, -1.57), 0.889, 0.026, 1.36, lining, p, 240)
        for z, r, h, w, paint in [
            (-0.32, 0.879, 0.038, 0.041, moss),
            (-0.395, 0.87, 0.022, 0.021, olive),
            (-0.95, 0.874, 0.11, 0.066, patina),
            (-0.883, 0.827, 0.033, 0.024, pale),
            (-1.05, 0.807, 0.16, 0.138, moss),
            (-0.924, 0.756, 0.051, 0.063, olive),
            (-0.94, 0.707, 0.08, 0.03, ferrule),
            (-1.61, 0.69, 0.68, 0.037, ink),
            (-1.47, 0.675, 0.084, 0.076, patina),
            (-1.46, 0.61, 0.016, 0.03, olive),
        ]:
            band((0, 0, z), r, w, h, paint, p, 240)
        disc((0, 0, -1.57), 0.69, 0.04, void, p, 200)
        for i in range(24):
            t = 2 * pi * i / 24
            frame = group("Scenic relief", (0.849 * cos(t), 0.849 * sin(t), -0.604), (0, 0, t), p)
            box((0, 0, 0), (0.025, 0.012, 0.484), moss, frame, 0.003, olive)
            if i % 3 == 0:
                box((-0.028, 0, 0.064), (0.076, 0.128, 0.294), moss, frame, 0.01, patina)
                box((-0.065, 0, 0.07), (0.04, 0.088, 0.179), ink, frame, 0.009, olive)
                box((-0.077, 0, -0.067), (0.067, 0.134, 0.049), olive, frame, 0.005, pale)
            disc((-0.11, 0, -0.25), 0.011, 0.04, patina, frame, 8)
        for i in range(52):
            t = i * 2 * pi / 52
            disc((1.04 * cos(t), 1.04 * sin(t), -0.088), 0.011, 0.014, ink, p, 6)
        for t in (-1.7, -1.33, -0.34, 0.59, 2.53, 3.55):
            q = group("Weathered trim", (1.05 * cos(t), 1.05 * sin(t), -0.093), (0, 0, t), p)
            box((0, 0, 0), (0.23, 0.39, 0.09), ferric, q, 0.012, ferrule)
            for y in (-0.146, 0.146):
                for x in (-0.084, 0.079):
                    disc((x, y, 0.068), 0.023, 0.068, ink, q, 8)
                    disc((x, y, 0.117), 0.017, 0.043, ferric, q, 6)
        for i, xy in enumerate(A["A08_vent_domes"]["xy"]):
            q = group("Low green dome", at(xy, height=0.23))
            disc((0, 0, 0.04), 0.32, 0.27, moss, q)
            disc((0, 0, 0.16), 0.358, 0.067, ink, q)
            band((0, 0, 0.111), 0.342, 0.014, 0.017, ferrule, q)
            for n in range(12):
                t = 2 * pi * n / 12
                disc((0.32 * cos(t), 0.32 * sin(t), 0.211), 0.024, 0.052, moss, q, 6)
            disc((0, 0, 0.495), 0.108, 0.027, olive, q)
            band((0, 0, 0.50), 0.12, 0.013, 0.016, patina, q)
            lathe(
                (0, 0, 0),
                [(0.35 * cos(k * pi / 26), 0.19 + 0.32 * sin(k * pi / 26)) for k in range(14)],
                patina,
                q,
            )
            band((0, 0, 0.189), 0.356, 0.027, 0.032, olive, q)
        marker = group("Apron detail", at((0.627, 0.829), height=0.1))
        disc((0, 0, 0.058), 0.46, 0.13, ferrule, marker)
        disc((0, 0, 0.31), 0.264, 0.46, moss, marker)
        disc((0, 0, 0.52), 0.313, 0.13, olive, marker)
        amber = tone("Old amber", (168, 148, 102), 0.3, 43, wear=True)
        lathe(
            (0, 0, 0),
            [(0.29 * cos(k * pi / 22), 0.59 + 0.23 * sin(k * pi / 22)) for k in range(12)],
            amber,
            marker,
        )
        shrub = group("Rear pedestal", at((0.595, 0.772), height=0.1))
        lathe(
            (0, 0, 0),
            [(0.44, 0), (0.44, 0.16), (0.24, 0.22), (0.084, 0.89), (0.10, 1.05)],
            moss,
            shrub,
            12,
        )
    if key == "P02":
        return
    # Poses are independent visual studies. No mechanical interior.
    cues = canonical("TIMELINE_CUES.md", "cues")["cues"]
    opened = next(r["params"]["angle_deg"] for r in cues if r["id"] == "C05")
    angle = radians({"K00": opened, "P04": opened, "P05": 90}.get(key, 0))
    r = p.scale.x
    anchor = A["A02_lid_hinge_axis"]
    axis = [at(anchor[k], height=0.19) for k in ("a", "b")]
    pivot = (axis[0] + axis[1]) * 0.5
    center = p.location.copy()
    center.x += (A["A01_silo_center"]["xy"][0] - A["A03_collar_rim"]["center"][0]) * W * D / F
    turn = Matrix.Rotation(-angle, 3, "Y")
    center.y -= 0.72
    origin = pivot + turn @ (center - pivot)
    # A vertical disc viewed off centre is still oblique. Align the
    # vertical edge plane with the ray from the camera to its centre.
    yaw = math.atan2(-origin.x, origin.y) if key == "P05" else -0.023
    q = group("Olive cover", origin, (0, -angle, yaw))
    q.scale = (r * 0.955, p.scale.y * 0.929, 0.75)
    disc((0, 0, 0.10), 0.982, 0.195, moss, q, 256)
    band((0, 0, 0.036), 0.99, 0.024, 0.14, patina, q, 240)
    disc((0, 0, 0.201), 0.962, 0.054, olive, q, 256)
    band((0, 0, 0.227), 0.961, 0.019, 0.012, pale, q, 256)
    for i in range(16):
        t = i * 2 * pi / 16
        spoke = group("Enamel joint", (0, 0, 0), (0, 0, t), q)
        box((0.504, 0, 0.232), (0.874, 0.005, 0.014), patina, spoke)
        box((0.504, 0.004, 0.236), (0.874, 0.002, 0.008), pale, spoke)
        box((0.57, 0, -0.046), (0.737, 0.049, 0.11), patina, spoke, 0.009, olive)
        for radius in (0.31, 0.88):
            disc((radius, 0, -0.114), 0.017, 0.031, ink, spoke, 8)
        for angle_offset in (0, 0.13, 0.26):
            a = t + angle_offset
            disc((0.969 * cos(a), 0.969 * sin(a), 0.225), 0.007, 0.018, ferric, q, 6)
    for radius in (0.2, 0.51, 0.91):
        band((0, 0, -0.12), radius, 0.034, 0.141, olive, q)
    for radius in (0.29, 0.70, 0.936):
        band((0, 0, 0.227), radius, 0.0029, 0.005, patina, q, 256)
    for n in range(96):
        t = n * pi / 48
        radius = 0.952
        bead = pale if n % 3 else ferrule
        box(
            (radius * cos(t), radius * sin(t), 0.239),
            (0.004, 0.041, 0.005),
            bead,
            q,
            0.001,
            patina,
            (0, 0, t),
        )
    disc((0, 0, 0.229), 0.087, 0.023, patina, q)
    disc((0, 0, 0.245), 0.056, 0.013, olive, q)
    box((-0.894, 0, 0.158), (0.286, 0.755, 0.207), patina, q, 0.027, pale)
    for y in (-0.24, 0, 0.24):
        disc((-0.91, y, 0.32), 0.049, 0.12, moss, q, 10)
        disc((-0.91, y, 0.401), 0.037, 0.05, olive, q, 6)
    # Narrow relief at the outer edge, with small alternating worn tabs.
    band((0, 0, 0.006), 0.995, 0.022, 0.030, ink, q, 256)
    band((0, 0, 0.140), 0.995, 0.014, 0.023, pale, q, 256)
    for i in range(36):
        t = 2 * pi * i / 36
        box(
            (0.988 * cos(t), 0.988 * sin(t), 0.081),
            (0.01, 0.04, 0.07),
            olive,
            q,
            0.004,
            patina,
            (0, 0, t),
        )
    for j in (-1, 0, 1):
        disc((-0.98, 0.23 * j, 0.13), 0.054, 0.192, moss, q, 40, (pi / 2, 0, 0))
        disc((-0.98, 0.23 * j + 0.075, 0.13), 0.056, 0.017, ferrule, q, 40, (pi / 2, 0, 0))
    if key in ("P04", "P05"):
        centre_inventory()


def centre_inventory():
    # Translate the sensor crop only. Preserve perspective, scale and pose.
    from bpy_extras.object_utils import world_to_camera_view

    bpy.context.view_layer.update()
    coords = [
        world_to_camera_view(scene, cam, o.matrix_world @ Vector(v))
        for o in scene.objects
        if o.type == "MESH"
        for v in o.bound_box
    ]
    a = np.array([tuple(c) for c in coords])
    x, y = ((a.min(0) + a.max(0)) / 2)[:2]
    cam.data.shift_x = (x - 0.5) * W / H
    cam.data.shift_y = y - 0.5


def apron():
    m = material("Rain on aggregate")
    v = node("NewGeometry").outputs["Position"]
    x, y = channel(v, 0), channel(v, 1)
    coarse = noise(v, 0.41, 7, 0.67, 0.28)
    scuff = noise(vector("MULTIPLY", v, (1, 3, 1)), 1.8, 5, 0.64)
    grain = noise(v, 83, 3, 0.68)
    grit = noise(v, 188, 2, 0.52)
    field = add(mul(0.44, coarse), add(mul(0.25, scuff), add(mul(0.18, grain), mul(0.13, grit))))
    col = ramp(
        field,
        [
            (0.23, (64, 61, 54)),
            (0.46, (109, 103, 97)),
            (0.60, (132, 126, 120)),
            (0.82, (173, 166, 152)),
        ],
    )
    # Irregular dark inclusions, leaching and grit in the aggregate.
    col = blend(ramp(grain, [(0.683, 0), (0.766, 0.59)]), col, srgb((54, 48, 42)))
    # Each pour has its own broken seam. The transverse seams are
    # staggered at the sides, while long receding ones share a vanishing point.
    wobble = add(mul(0.044, add(noise(v, 8, 3), -0.5)), mul(0.107, add(noise(v, 1.7, 4), -0.5)))
    lines = []

    def gap(axis, offset):
        return op("ABSOLUTE", add(add(axis, offset), wobble))

    for offset in (-10.7, -3.83, 1.25, 9.93):
        lines.append(gap(x, offset))
    for position, skew in ((10.7, 0.052), (18.91, -0.074), (24.16, -0.101)):
        shift = op("GREATER_THAN", x, 3.83)
        lines.append(gap(y, add(-position, add(mul(skew, x), mul(1.07, shift)))))
    j = lines[0]
    for line in lines[1:]:
        j = op("MINIMUM", j, line)
    col = blend(
        ramp(j, [(0, 0.78), (0.009, 0.59), (0.015, 0.25), (0.05, 0.13), (0.134, 0)]),
        col,
        srgb((56, 50, 46)),
    )
    # Fine discontinuous fissures follow distorted mineral boundaries.
    cells = node("TexVoronoi", feature="DISTANCE_TO_EDGE")
    warp = node("TexNoise")
    put(warp, 0, v)
    put(warp, "Scale", 3.7)
    put(warp, "Detail", 6)
    put(cells, "Vector", vector("ADD", v, vector("MULTIPLY", warp.outputs[1], (0.35, 0.29, 0))))
    put(cells, "Scale", 0.48)
    fissure = ramp(cells.outputs["Distance"], [(0, 0.82), (0.002, 0.52), (0.004, 0)])
    broken = ramp(noise(v, 0.94, 4, 0.64), [(0.47, 0), (0.541, 0.72), (0.65, 1)])
    col = blend(mul(fissure, broken), col, srgb((40, 34, 29)))
    col = blend(ramp(grit, [(0.176, 0.64), (0.32, 0)]), col, srgb((153, 150, 143)))
    staining = add(mul(0.68, noise(v, 0.29, 6, 0.57, 0.53)), mul(0.32, scuff))
    col = blend(ramp(staining, [(0.26, 0.49), (0.432, 0.14), (0.495, 0)]), col, srgb((76, 67, 55)))
    pie = vector("ADD", v, (1.22, -13.67, 0))
    radius = op(
        "SQRT",
        add(
            op("POWER", op("ABSOLUTE", channel(pie, 0)), 2),
            op("POWER", op("ABSOLUTE", channel(pie, 1)), 2),
        ),
    )
    rust = ramp(
        mul(0.1, add(radius, mul(1.38, add(coarse, -0.5)))),
        [(0.394, 0), (0.405, 0.64), (0.435, 0.24), (0.493, 0)],
    )
    col = blend(rust, col, srgb((80, 55, 39)))
    puddles = add(
        mul(0.69, noise(vector("MULTIPLY", v, (0.82, 1.12, 1)), 0.40, 7, 0.61, 0.52)),
        mul(0.31, staining),
    )
    wet = ramp(puddles, [(0.504, 0), (0.533, 0.11), (0.559, 0.41), (0.569, 0.55), (0.577, 1)])
    col = blend(mul(wet, 0.67), col, srgb((72, 65, 57)))
    rough = add(0.74, mul(-0.68, wet))
    bump = node("Bump")
    put(bump, "Distance", 0.009)
    put(bump, "Strength", mul(0.45, add(1, mul(wet, -0.93))))
    put(bump, "Height", field)
    surface(col, rough, normal=bump.outputs["Normal"])
    corners = [
        at(t)
        for t in [(-0.4, 1.24), (1.4, 1.24), (1.26, 0.83), (0.53, 0.663), (0.109, 0.668), (-0.4, 1.20)]
    ]
    # Cut a matching opening in the two scenic planes.
    from mathutils.geometry import tessellate_polygon

    stage = collar_space()
    bpy.context.view_layer.update()
    for surface_name, outer, z, paint in [
        ("Apron", corners, 0, m),
        (
            "Verge",
            [Vector((x, y, -0.025)) for x, y in [(-135, 1), (135, 1), (135, 109), (-135, 109)]],
            -0.025,
            tone("Autumn sedge", (82, 68, 41), 0.64, 12, wear=True),
        ),
    ]:
        inner = []
        for t in np.linspace(0, -2 * pi, 240, endpoint=False):
            pt = stage.matrix_world @ Vector((0.94 * cos(t), 0.94 * sin(t), 0))
            inner.append(Vector((pt.x, pt.y, z)))
        faces = tessellate_polygon([outer, inner])
        mesh(surface_name, outer + inner, faces, paint)
    for side, xy in enumerate(A["A04_mast_bases"]["xy"]):
        tower(xy, side)
    return corners


def tower(xy, side):
    silver = tone("Dull zinc", (107, 106, 102), 0.34, 23)
    red = tone("Weathered red paint", (100, 56, 45), 0.54, 34, wear=True)
    base = at(xy, 25.0) if side == 0 else at(xy)
    m = group("Lattice", base)
    if side == 0:
        box(
            (0, 0, -base.z / 2),
            (1.46, 1.42, base.z + 0.03),
            tone("Concrete footing", (102, 92, 77), 0.44, 35),
            m,
            0.045,
        )
        box((0, 0, 0.014), (1.67, 1.64, 0.052), red, m, 0.015)
    box((0, 0, 0.135), (1.58, 1.58, 0.27), red, m, 0.04, silver)

    def leg(k, t):
        u = (0.36 - 0.075 * t) if side == 0 else 0.49 - 0.13 * t
        return Vector(
            (
                u * (1 if k % 2 else -1),
                u * (1 if k < 2 else -1),
                t * (at((xy[0], 0.024), base.y).z - base.z),
            )
        )

    steps = 20
    for i in range(steps):
        metal = red if (i // 4) % 2 == 0 else silver
        for k, l in [(0, 1), (1, 3), (3, 2), (2, 0)]:
            a, b = leg(k, i / steps), leg(l, i / steps)
            c, d = leg(k, (i + 1) / steps), leg(l, (i + 1) / steps)
            beam(a, c, 0.037, metal, m)
            beam(a, b, 0.026, metal, m)
            beam(a, d, 0.018, metal, m)
            if i % 2 == 0:
                beam(b, c, 0.015, metal, m)


def sapling(pine, index, mats):
    """Forked trunks, boughs and small branching sprays, instanced by woodland()."""
    vs, fs, ids = [], [], []
    U = rng.uniform

    def twig(a, b, r, mi):
        v = Vector((r, 0, 0))
        w = Vector((0, r, 0))
        for off in (v, w):
            i = len(vs)
            vs.extend([a - off, a + off, b + off * 0.44, b - off * 0.44])
            fs.append((i, i + 1, i + 2, i + 3))
            ids.append(mi)

    def spray(c, d, size, mi):
        # Five irregular vertices per leaf cluster, folded across the midrib.
        i = len(vs)
        side = Vector((-d.y, d.x, U(-0.37, 0.37))) * size * U(0.23, 0.48)
        shaft = (d + Vector((0, 0, U(-1.15, -0.36) if pine else U(-1, 0.88)))) * size
        vs.extend(
            [
                c,
                c + shaft * 0.27 + side,
                c + shaft * 0.8 + side * 0.53,
                c + shaft,
                c + shaft * 0.54 - side,
            ]
        )
        fs.extend([(i, i + 1, i + 4), (i + 1, i + 2, i + 3, i + 4)])
        ids.extend([mi, mi])

    lean = Vector((U(-0.052, 0.052), U(-0.023, 0.023), 1))
    bark = 0 if pine else 1
    top = Vector((0, 0, 0))
    for k in range(9):
        end = (k + 1) * lean / 9 + Vector((U(-0.005, 0.005), U(-0.005, 0.005), 0))
        twig(top, end, 0.007 * (1 - k / 11), bark)
        top = end
    base = 2 if pine else 5 + 3 * (index % 4)
    turns = range(72 if pine else 55)
    for n in turns:
        t = 0.14 + 0.83 * n / len(turns) + U(-0.02, 0.02)
        a = lean * t
        phi = 2.399 * n + U(-0.4, 0.4)
        d = Vector((cos(phi), sin(phi), 0))
        length = U(0.65, 1.22) * (
            0.194 * (1 - t) ** 0.69 if pine else 0.178 * (1 - ((t - 0.55) / 0.49) ** 2) ** 0.58
        )
        lift = U(-0.07, 0.005) if pine else U(0.025, 0.164) * (1 - t) ** 0.4
        b = a + d * length + Vector((0, 0, lift))
        twig(a, b, 0.0021, 0 if pine or n % 3 else bark)
        branch_tone = U(-0.42, 0.55)
        for j in range(10):
            c = a.lerp(b, U(0.28, 1))
            angle = phi + (-1) ** j * U(0.56, 1.65)
            side = Vector((cos(angle), sin(angle), 0))
            cut = U(0.026, 0.077)
            tip = (
                c + side * cut + Vector((0, 0, cut * U(-0.72, -0.08) if pine else cut * U(0.22, 1.13)))
            )
            twig(c, tip, 0.00094, 0)
            for k in range(12):
                pos = c.lerp(tip, U(0.12, 1.07))
                angle = phi + U(-pi, pi)
                normal = Vector((cos(angle), sin(angle), 0))
                pos += normal * U(0, 0.022) + Vector((0, 0, U(-0.019, 0.019)))
                hue = (
                    U(-0.55, 1.04)
                    + branch_tone
                    + 0.79 * t
                    + 0.56 * (pos - a).length / max(length, 0.01)
                )
                shade = min(2, max(0, int(hue)))
                spray(pos, normal, U(0.009, 0.036) if pine else U(0.009, 0.034), base + shade)
    o = mesh("Spruce" if pine else "Birch", vs, fs)
    for m in mats:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", np.asarray(ids, np.int32))
    geo = o.data
    geo.use_fake_user = True
    bpy.data.objects.remove(o, do_unlink=True)
    return geo


def verge(corners, mats):
    """Thin, bent seed stems and low weeds in patches separated by exposed soil."""
    vs, fs, ids = [], [], []
    U = rng.uniform
    for _ in range(12800):
        x, y = U(-36, 36), U(15, 36)
        if all(
            (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x) >= -1.5
            for a, b in zip(corners, corners[1:] + corners[:1])
        ):
            continue
        patch = (
            sin(1.43 * x + 0.39 * y) + 0.56 * sin(2.8 * y + 0.35 * x) + 0.41 * sin(4.21 * x - 0.55 * y)
        )
        if patch < U(-2.52, -0.13):
            continue
        size = U(0.035, 0.165) * (0.96 + patch * 0.29)
        tint = rng.randrange(5)
        for _ in range(rng.randint(3, 9)):
            bx = x + U(-0.14, 0.14)
            by = y + U(-0.13, 0.13)
            h = size * U(0.52, 1.65)
            dx = U(-0.094, 0.144)
            w = U(0.002, 0.009)
            i = len(vs)
            vs.extend(
                [
                    (bx - w, by, -0.034),
                    (bx + w, by, -0.034),
                    (bx + dx * 0.36 + 0.7 * w, by, 0.65 * h),
                    (bx + dx * 0.36 - 0.7 * w, by, 0.65 * h),
                    (bx + dx, by + 0.06, h),
                ]
            )
            fs.extend([(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)])
            ids.extend([tint, tint])
            if rng.random() < 0.095:
                i = len(vs)
                vs.extend(
                    [
                        (bx + dx - w * 1.45, by, h),
                        (bx + dx + w * 1.45, by, h),
                        (bx + dx * 1.13, by, h + 0.026),
                    ]
                )
                fs.append((i, i + 1, i + 2))
                ids.append(5)
    grass = mesh("Bent grass and seed heads", vs, fs)
    for k in (8, 9, 12, 15, 6, 10):
        grass.data.materials.append(mats[k])
    grass.data.polygons.foreach_set("material_index", np.asarray(ids, np.int32))


def woodland(corners):
    colours = [
        (45, 36, 25),
        (135, 125, 106),
        (29, 32, 21),
        (42, 48, 29),
        (55, 58, 31),
        (63, 48, 21),
        (84, 68, 19),
        (113, 89, 31),
        (49, 41, 18),
        (72, 56, 22),
        (90, 75, 28),
        (72, 54, 14),
        (101, 75, 19),
        (128, 94, 29),
        (41, 40, 19),
        (62, 57, 24),
        (79, 69, 34),
    ]
    mats = [tone("Autumn", col, 0.46, 196) for col in colours]
    mats[1] = tone("Peeling bark", (138, 126, 105), 0.77, 103, (1, 0.65, 4.1), wear=True)
    trees = [sapling(i < 4, i, mats) for i in range(16)]
    xs, ys = np.array(A["A09_treeline"]["xy"]).T
    for row, (depth, count) in enumerate(((65, 132), (49, 130), (41, 116), (35, 91), (32, 82))):
        for i in range(count):
            x = (i + rng.uniform(0, 0.98)) / count * 1.06 - 0.03
            y = depth + rng.uniform(-2.5, 2.5)
            canopy = float(np.interp(x, xs, ys))
            height = at((x, canopy), y).z
            p = at((x, C["horizon_y"]), y)
            pine = rng.random() < (0.43 if row == 0 else 0.245)
            factor = rng.uniform(0.76, 0.98) if row < 2 else rng.uniform(0.42, 0.87)
            if row == 4:
                factor = rng.uniform(0.22, 0.55)
                pine = rng.random() < 0.065
            o = bpy.data.objects.new(
                "Conifer" if pine else "Deciduous",
                trees[rng.randrange(4) if pine else rng.randrange(4, 16)],
            )
            scene.collection.objects.link(o)
            o.location = (p.x, y, -0.05)
            h = height * factor
            wide = rng.uniform(0.56, 1.01) if row < 4 else rng.uniform(1.05, 1.63)
            o.scale = (h * wide, h * wide, h)
            o.rotation_euler.z = rng.uniform(-1.15, 1.15)
    # The distant belt remains visible between near crowns. Dapple the
    # contour with individual heights instead of exposing sky at ground level.
    back = material("Distant canopy")
    point = node("NewGeometry").outputs["Position"]
    pigment = add(mul(0.7, noise(point, 0.61, 5, 0.69)), mul(0.3, noise(point, 4, 3)))
    surface(ramp(pigment, [(0.23, (36, 35, 20)), (0.47, (65, 59, 29)), (0.7, (109, 94, 45))]))
    belt = []
    faces = []
    for i in range(2049):
        x = 1.04 * i / 2048 - 0.02
        top = max(0.531, float(np.interp(x, xs, ys)) + 0.018)
        y = top + rng.uniform(-0.004, 0.006)
        belt.extend([at((x, 0.62), 91), at((x, y), 91)])
        if i:
            n = 2 * i
            faces.append((n - 2, n, n + 1, n - 1))
    mesh("Far tree belt", belt, faces, back)
    for x, tree_type, wide in (
        (0.11, 6, 0.52),
        (0.161, 10, 0.73),
        (0.198, 2, 0.87),
        (0.371, 7, 0.52),
        (0.883, 0, 0.71),
        (0.942, 3, 0.86),
        (0.989, 1, 0.81),
    ):
        y = 31.5
        h = at((x, float(np.interp(x, xs, ys))), y).z
        o = bpy.data.objects.new("Foreground crown", trees[tree_type])
        scene.collection.objects.link(o)
        o.location = (at((x, 0.5), y).x, y, -0.05)
        o.scale = (h * wide, h * wide, h)
    verge(corners, mats)


def landscape(key):
    woodland(apron())
    hero_disc(key)


def thermal_image():
    path = args.lut_dir / "thermal_lut.exr"
    meta = json.loads((args.lut_dir / "thermal_lut.json").read_text())
    assert meta["peak_linear"] > 1 and meta["samples"] == 1024
    image = bpy.data.images.load(str(path), check_existing=True)
    image.colorspace_settings.name = "Non-Color"
    return image


def thermal(u):
    pixels = np.array(thermal_image().pixels[:]).reshape(-1, 4)
    if isinstance(u, float):
        return tuple(pixels[round(1023 * u)])
    n = node("ValToRGB")
    put(n, 0, u)
    elements = n.color_ramp.elements
    elements.remove(elements[1])
    for i in range(32):
        knot = elements.new(i / 31) if i else elements[0]
        knot.color = tuple(pixels[round(1023 * i / 31)])
    return n.outputs["Color"]


def smoke():
    # A continuous, bounded participating medium. Overlapping ellipsoids
    # and two scales of turbulence form the density and thermal-age fields.
    m = material("Wind-sheared volume")
    m.cycles.volume_step_rate = 1.45
    world = node("NewGeometry").outputs["Position"]
    loc = at(A["A07_ignition_origin"]["xy"], D)
    xyz = vector("SUBTRACT", world, tuple(loc))
    warp = node("TexNoise")
    put(warp, 0, xyz)
    put(warp, "Scale", 0.68)
    put(warp, "Detail", 5)
    put(warp, "Roughness", 0.63)
    offset = vector("SUBTRACT", warp.outputs[1], (0.5, 0.5, 0.5))
    q = vector("ADD", xyz, vector("MULTIPLY", offset, (2.7, 2.1, 2.9)))

    def ellipse(center, rx, ry, rz):
        a = vector("SUBTRACT", q, center)
        length = node("VectorMath", operation="LENGTH")
        put(length, 0, vector("MULTIPLY", a, (1 / rx, 1 / ry, 1 / rz)))
        return length.outputs["Value"]

    d = ellipse((0.45, -0.4, 1.95), 4.5, 3.55, 4.3)
    for c, r in [
        ((-0.45, 0.31, 6.6), (4.4, 3.3, 3.8)),
        ((-2.9, -0.65, 6.95), (3.65, 3.15, 3.05)),
        ((2.55, 0.35, 7.7), (3.26, 3.26, 3.01)),
        ((-2.73, -3.05, 3.83), (2.25, 1.69, 2.04)),
        ((2.22, -0.34, 2.07), (3.58, 2.5, 2.71)),
        ((0.6, 0, 0.31), (6.01, 3.2, 1.63)),
    ]:
        d = op("MINIMUM", d, ellipse(c, *r))
    turbul = noise(q, 1.22, 5, 0.63)
    d = add(d, mul(0.72, add(turbul, -0.5)))
    density = ramp(d, [(0, 1), (0.79, 0.91), (0.92, 0.5), (1.04, 0)])
    soot = mul(density, add(0.96, mul(2.65, turbul)))
    hot = ellipse((0.66, -0.92, 1.73), 4.31, 3.73, 4.88)
    hot = add(hot, mul(0.89, add(turbul, -0.51)))
    # A cooler lobe occludes the incandescent column on the left.
    fold = ellipse((-2.38, -3.39, 3.71), 2.18, 1.55, 1.81)
    hot = add(hot, mul(0.58, ramp(fold, [(0.52, 1), (0.97, 0)])))
    age = ramp(hot, [(0.22, 0), (0.79, 0.26), (0.93, 0.52), (1.16, 0.88), (1.51, 1)])
    power = ramp(
        hot,
        [
            (0, 1),
            (0.67, 0.92),
            (0.81, 0.68),
            (0.98, 0.132),
            (1.08, 0.049),
            (1.24, 0.02),
            (1.72, 0.011),
        ],
    )
    volume = node("VolumePrincipled")
    put(volume, "Density Attribute", "")
    put(volume, "Color Attribute", "")
    put(volume, "Color", blend(0.45, thermal(0.94), (0.36, 0.32, 0.28, 1)))
    put(volume, "Density", soot)
    put(volume, "Anisotropy", 0.18)
    put(volume, "Emission Color", thermal(age))
    put(volume, "Emission Strength", mul(soot, mul(12, power)))
    put(output, "Volume", volume.outputs[0])
    box(loc + Vector((0, 0, 5)), (17, 12, 15), m)


def art():
    backdrop = sky()
    for prop in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_volume_scatter"):
        setattr(backdrop, prop, False)
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.52, 0.53, 0.57, 1)
    bg.inputs[1].default_value = 1.95
    smoke()
    src = at(A["A07_ignition_origin"]["xy"], D)
    values = np.array(thermal_image().pixels[:]).reshape(-1, 4)
    for offset, power, radius, u in [
        ((0, -3.5, 2.3), 2100, 1.8, 0.41),
        ((-3, 5, 6), 10500, 2.5, 0.36),
        ((1.6, -1, 3.6), 2400, 2, 0.28),
        ((-2.3, -2.7, 1.1), 1900, 1.34, 0.46),
        ((4.9, -1.4, 2.0), 6080, 1.64, 0.39),
    ]:
        light = bpy.data.lights.new("Warm bounce", "POINT")
        rgb = values[round(u * 1023), :3]
        light.color = tuple(rgb / rgb.max())
        light.energy = power
        light.shadow_soft_size = radius
        obj = bpy.data.objects.new("Fire spill", light)
        scene.collection.objects.link(obj)
        obj.location = src + Vector(offset)
    for i, (x, y, rot) in enumerate(
        (
            (0.117, 0.361, -0.68),
            (0.093, 0.163, 0.64),
            (0.756, 0.169, -0.93),
            (0.859, 0.369, 0.89),
            (0.76, 0.507, 0.22),
        )
    ):
        prop = group("Ribbon", at((x, y), 7.1), (0.53, rot, 0.51 * i))
        prop.scale = (0.1, 0.1, 0.1)
        ribbons(i + 1, prop)


def stable_png(path):
    """Discard Blender's timestamp, path and profiling chunks. Keep IDAT intact."""
    png = path.read_bytes()
    chunks = [png[:8]]
    pos = 8
    while pos < len(png):
        end = pos + 12 + int.from_bytes(png[pos : pos + 4], "big")
        if png[pos + 4 : pos + 8] not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"):
            chunks.append(png[pos:end])
        pos = end
    assert pos == len(png) and chunks[-1][4:8] == b"IEND"
    clean = b"".join(chunks)
    if clean != png:
        tmp = path.with_suffix(".png.tmp")
        tmp.write_bytes(clean)
        tmp.replace(path)


def denoise(path):
    """Cycles on this distro lacks the integrated OpenImageDenoise binary."""
    import subprocess
    from tempfile import TemporaryDirectory

    image = bpy.data.images.load(str(path), check_existing=False)
    w, h = image.size
    if not args.preview:
        assert (w, h) == (W, H)
    rgba = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(rgba)
    rgba = rgba.reshape(h, w, 4)
    with TemporaryDirectory() as folder:
        arrays = Path(folder)
        np.save(arrays / "source.npy", rgba[:, :, :3])
        subprocess.run(
            [
                "python3",
                str(ROOT / "scripts" / "phase03_oidn.py"),
                str(arrays),
                str(args.oidn_dir or ""),
            ],
            check=True,
        )
        dest = np.load(arrays / "denoised.npy")
    render = bpy.data.images.new("Filtered Cycles", width=w, height=h, float_buffer=True)
    # Key art only. Shoulder on warm spill in scene-linear RGB. Neutral
    # clouds and the clipped core retain their original white balance.
    warmth = np.clip((dest[:, :, 0] - dest[:, :, 2]) / 0.48, 0, 1)
    for channel, strength in enumerate((0.072, 0.107, 0.28)):
        dest[:, :, channel] *= 1 - strength * warmth
    rgba[:, :, :3] = np.clip(dest, 0, 1)
    rgba[:, :, 3] = 1
    render.pixels.foreach_set(rgba.ravel())
    render.save_render(str(args.out_dir / path.name), scene=scene)
    bpy.data.images.remove(render)
    bpy.data.images.remove(image)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest():
    """Only publish the full set, with hashes taken from the final PNG files."""
    data = []
    for name in sorted(plate_names + [p + "_white" for p in PAIRS]):
        file = args.out_dir / (name + ".png")
        with file.open("rb") as f:
            header = f.read(26)
        assert header[:8] == b"\x89PNG\r\n\x1a\n" and header[24:] == bytes([16, 2])
        key = name[:3]
        width, height = canvas(key)
        assert (int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")) == (
            width,
            height,
        )
        role = "look_target_only" if key == "K00" else "raw_plate"
        matte = "white" if name.endswith("_white") else "black"
        prompt = prompts[key]
        if key not in ("K00", "P00"):
            prompt += " Shadeless albedo on pure " + matte + "."
        if key == "P07":
            prompt += " Variation " + name.split("_")[2] + "."
        record = {
            "id": name,
            "file": file.name,
            "sha256": digest(file),
            "phase": 3,
            "role": role,
            "source": "WO-005B, offline scene from CONTRACT §5.3"
            if key not in {"P07", "P09", "P10"}
            else "WO-005, original offline scene from CONTRACT §5.3",
            "width": width,
            "height": height,
            "bit_depth": 16,
            "transfer": "srgb",
            "alpha": "none",
            "blend": "opaque",
            "upscale_factor": 1.0,
            "seed": SEED,
            "tool": f"Blender {VERSION} headless Cycles",
            "version": VERSION,
            "model": "Cycles CPU",
            "model_version": VERSION,
            "script": "scripts/render_raw_plates_blender.py",
            "prompt": prompt,
            "prompt_type": "procedural art direction",
            "samples": 20 if key == "K00" else 1 if key == "P00" else 6,
        }
        if key == "K00":
            if record["sha256"] == "3182a7eebda4a41393c004def7069f3fcd89666ffd9ee3968995f9b08e448634":
                record["source_commit"] = "5ebb4bd3eeff760caa63d9ebdeb38548fe37e2c5"
                record["source"] = "WO-005, original offline scene from CONTRACT §5.3"
            record["denoiser"] = "OpenImageDenoise 1.4.3, RT, linear RGB"
            record["grade"] = "Linear warm-spill shoulder after denoising"
            record["thermal_lut_sha256"] = digest(args.lut_dir / "thermal_lut.exr")
        data.append(record)
    output = {"schema": 1, "phase": 3, "contract_version": "1.8", "assets": data}
    (args.out_dir / "MANIFEST.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n"
    )


def key_bands(name):
    """Resume the native frame in horizontal bands. No resize or blending."""
    folder = args.bands
    folder.mkdir(exist_ok=True, parents=True)
    r = scene.render
    r.use_border = True
    r.use_crop_to_border = True
    pieces = []
    count = 8
    for index in range(count):
        path = folder / f"part{index}.png"
        pieces.append(path)
        r.border_min_y = index / count
        r.border_max_y = (index + 1) / count
        if path.exists():
            continue
        r.filepath = str(path)
        print("Rendering band", index, flush=True)
        bpy.ops.render.render(write_still=True)
        stable_png(path)
    # Blender stores pixel rows bottom-up. Read in linear space, then use
    # the same Standard display transform and 16-bit PNG format on output.
    r.use_border = False
    pixels = np.empty((H, W, 4), np.float32)
    for index, path in enumerate(pieces):
        im = bpy.data.images.load(str(path), check_existing=False)
        assert tuple(im.size) == (W, H // count)
        im.pixels.foreach_get(pixels[index * (H // count) : (index + 1) * (H // count)].ravel())
        bpy.data.images.remove(im)
    frame = bpy.data.images.new("K00", width=W, height=H, float_buffer=True)
    frame.pixels.foreach_set(pixels.ravel())
    target = args.out_dir / (name + ".png")
    frame.save_render(str(target), scene=scene)
    bpy.data.images.remove(frame)
    if not args.raw_key:
        denoise(target)
    stable_png(target)


def save(name):
    path = args.out_dir / (name + ".png")
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if lit and not args.raw_key:
        denoise(path)
    stable_png(path)
    print("WRITTEN", path, flush=True)


def coverage_pass(name):
    """Measure coverage with the same camera rays as the plate, outside the delivery set."""
    folder = args.coverage_dir.resolve()
    if folder.is_relative_to(DEST.resolve()) or folder == args.out_dir.resolve():
        raise ValueError("Use a scratch directory for coverage proofs")
    folder.mkdir(parents=True, exist_ok=True)
    colours = []
    for rgb in [(0, 0, 0, 1), (1, 0, 0, 1), (0, 1, 0, 1)]:
        mat = material("Coverage")
        surface(rgb, unlit=True)
        colours.append(mat)
    # Red = cover. Green = foreground lattice. All other objects remain
    # present as opaque holdouts, including the small foreground trim.
    seen = set()
    for obj in scene.objects:
        if obj.type != "MESH" or obj.data in seen:
            continue
        seen.add(obj.data)
        owner = obj
        while owner.parent:
            owner = owner.parent
        channel_id = 1 if owner.name == "Olive cover" else 2 if owner.name == "Lattice" else 0
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = colours[channel_id]
    scene.render.filepath = str(folder / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    stable_png(Path(scene.render.filepath))


def compose(name):
    key = name[:3]
    reset(key)
    if key == "P00":
        sky()
        scene.cycles.samples = 1
    elif key in ("P08", "P09", "P10", "P11"):
        switch_art(key)
    elif key in ("P03", "P04", "P05"):
        hero_disc(key)
    elif key in ("P01", "P02", "K00"):
        landscape(key)
        if lit:
            art()
    elif key == "P06":
        silhouette()
    elif key == "P07":
        ribbons(int(name[-1]))
    else:
        raise ValueError(key)


def build(name):
    compose(name)
    key = name[:3]
    if lit and args.bands and not args.preview:
        key_bands(name)
        return
    save(name)
    if args.coverage_dir and key in {"P01", "P03"}:
        coverage_pass(name)
    if name in PAIRS:
        scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (1, 1, 1, 1)
        save(name + "_white")


def run():
    global args
    parser = argparse.ArgumentParser()
    parser.add_argument("plates", nargs="*")
    parser.add_argument("--out-dir", type=Path, default=DEST)
    parser.add_argument("--lut-dir", type=Path, default=Path("/tmp/phase04_dryrun"))
    parser.add_argument("--raw-key", action="store_true")
    parser.add_argument("--oidn-dir", type=Path)
    parser.add_argument("--finish-key", type=Path, help="Resume with a raw Cycles K00")
    parser.add_argument("--manifest", action="store_true", help="Index an existing full set")
    parser.add_argument("--bands", type=Path, help="Fresh scratch directory for resumable K00 tiles")
    parser.add_argument(
        "--coverage-dir", type=Path, help="Optional foreground and isolated coverage proofs"
    )
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if (args.preview or args.raw_key) and args.out_dir.resolve().is_relative_to(DEST.resolve()):
        parser.error("Use a scratch folder for previews")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.finish_key:
        assert args.finish_key.name == "K00_master_key_art.png"
        reset("K00")
        denoise(args.finish_key)
        stable_png(args.out_dir / args.finish_key.name)
        return
    if args.manifest:
        for name in plate_names + sorted(p + "_white" for p in PAIRS):
            stable_png(args.out_dir / (name + ".png"))
        manifest()
        return
    choices = set(plate_names) | {p[:3] for p in plate_names}
    if set(args.plates) - choices:
        parser.error("Invalid plate key")
    for name in plate_names:
        if not args.plates or name in args.plates or name[:3] in args.plates:
            build(name)
    if not args.plates and not args.preview and not args.raw_key:
        manifest()


if __name__ == "__main__":
    run()
