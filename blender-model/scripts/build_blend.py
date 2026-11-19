"""Run inside Blender with --python build_blend.py -- --model script.py --output model.blend."""

import argparse
import json
from pathlib import Path
import runpy
import sys

import bpy


def import_asset(path):
    path = path.resolve()
    if not path.is_file() or path.suffix.lower() not in (".glb", ".gltf"):
        raise ValueError(f"Expected a glTF or GLB model: {path}")
    existing = set(bpy.data.objects)
    images = set(bpy.data.images)
    status = bpy.ops.import_scene.gltf(filepath=str(path))
    added = set(bpy.data.objects) - existing
    if "FINISHED" not in status or not any(obj.type == "MESH" for obj in added):
        raise ValueError(f"No mesh imported from {path}")
    root = bpy.data.objects.new(path.stem, None)
    bpy.context.scene.collection.objects.link(root)
    for obj in added:
        if obj.parent is None:
            obj.parent = root
    for image in set(bpy.data.images) - images:
        if image.source == "FILE" and not image.packed_file:
            image.pack()
    credit = path.with_name("credit.json")
    if credit.is_file():
        info = json.loads(credit.read_text(encoding="utf-8-sig"))
        root.name = info.get("title") or path.stem
        root["asset_credit"] = json.dumps(info, ensure_ascii=False)
    return root


def main():
    parser = argparse.ArgumentParser(description="Build a model in Blender and save a new .blend file.")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--asset", type=Path, action="append", default=[])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = args.output.resolve()
    if output.suffix.lower() != ".blend" or output.exists():
        parser.error("--output must be a new .blend file")
    if not args.model.is_file():
        parser.error(f"Model script does not exist: {args.model}")

    new_scene = not bpy.data.filepath
    if new_scene:
        if bpy.app.background:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        else:
            # A fresh GUI process uses --factory-startup. Keep its window and workspace.
            for obj in list(bpy.context.scene.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
        bpy.context.scene.unit_settings.system = "METRIC"
    imported = [import_asset(path) for path in args.asset]
    build = runpy.run_path(str(args.model.resolve()), init_globals={"imported_assets": imported}).get("build")
    if not callable(build):
        parser.error("Model script must define build()")
    build()
    bpy.context.view_layer.update()
    if not bpy.context.scene.objects:
        raise RuntimeError("The resulting scene is empty")
    if new_scene and not bpy.app.background:
        for area in bpy.context.window.screen.areas:
            if area.type == "VIEW_3D":
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(area=area, region=region):
                    bpy.ops.view3d.view_all(center=False)
                break
    output.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True)
    if "FINISHED" not in result or not output.is_file():
        raise RuntimeError(f"Blender could not save {output}")


if __name__ == "__main__":
    main()
