"""Export one object hierarchy as GLB, optionally rendering the scene camera poster."""
import argparse
import sys
from pathlib import Path

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="Product object including its children")
    parser.add_argument("--glb", required=True, type=Path)
    parser.add_argument("--poster", type=Path, help="Optional PNG from the active scene camera")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    root = bpy.context.view_layer.objects.get(args.root)
    if not root:
        parser.error(f"Object not found in the active view layer: {args.root}")
    glb = args.glb.resolve()
    poster = args.poster.resolve() if args.poster else None
    if glb.suffix.lower() != ".glb" or glb.exists():
        parser.error("--glb requires a new .glb path")
    scene = bpy.context.scene
    if poster and (poster.suffix.lower() != ".png" or poster.exists() or not scene.camera):
        parser.error("--poster requires a new .png path and an active scene camera")
    objects = [root, *root.children_recursive]
    if not any(obj.type == "MESH" for obj in objects):
        parser.error("The product hierarchy must contain a mesh")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.name in bpy.context.view_layer.objects:
            obj.select_set(True)
    glb.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB",
                                       use_selection=True, export_cameras=False, export_lights=False)
    if "FINISHED" not in result or not glb.is_file():
        raise RuntimeError("GLB export failed")
    if poster:
        poster.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(poster)
        scene.render.image_settings.file_format = "PNG"
        if "FINISHED" not in bpy.ops.render.render(write_still=True) or not poster.is_file():
            raise RuntimeError("Poster render failed")


if __name__ == "__main__":
    main()
