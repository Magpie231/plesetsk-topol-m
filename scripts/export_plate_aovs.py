"""Run inside Blender. Export independent, scene-linear Cycles passes for Phase 4."""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_raw_plates_blender as raw
from plate_materials import INDEX


def export(name, folder):
    bpy.context.scene.render.image_settings.media_type = "IMAGE"
    raw.compose(name)
    scene = raw.scene
    settings = scene.render
    settings.film_transparent = True
    settings.image_settings.media_type = "MULTI_LAYER_IMAGE"
    settings.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    settings.image_settings.color_depth = "32"
    settings.image_settings.color_mode = "RGBA"
    settings.image_settings.exr_codec = "ZIP"
    layer = scene.view_layers[0]
    layer.name = "Plate"
    layer.use_pass_normal = True
    layer.use_pass_position = True
    layer.use_pass_material_index = True
    # Keep the same six camera samples. Trace AO separately from albedo.
    # Treat glass as a geometric surface here. Transmission is measured
    # independently from its original white and black renders.
    for mat in bpy.data.materials:
        if not mat.users or not mat.node_tree or mat.name.startswith("Dots Stroke"):
            continue
        label = mat.name.split(".")[0]
        if label not in INDEX:
            if mat.name == "Material":
                continue
            raise ValueError(f"Unmapped material {mat.name}")
        mat.pass_index = INDEX[label]
        tree = mat.node_tree
        tree.nodes.clear()
        ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 0.33
        shader = tree.nodes.new("ShaderNodeEmission")
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(ao.outputs["AO"], shader.inputs[0])
        tree.links.new(shader.outputs[0], out.inputs["Surface"])
    path = folder / (name + ".exr")
    settings.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("EXPORTED", path, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("plates", nargs="*")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    raw.args = argparse.Namespace(preview=False)
    folder = args.out_dir.resolve()
    if folder.is_relative_to(raw.ROOT / "assets"):
        parser.error("Use a scratch folder for AOVs")
    folder.mkdir(exist_ok=True, parents=True)
    plates = [p for p in raw.plate_names if p.startswith("P") and not p.startswith("P00")]
    for name in args.plates or plates:
        if name not in plates:
            parser.error(name)
        export(name, folder)
