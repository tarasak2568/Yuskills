"""Example Blender model. Dimensions are in meters."""

import bpy
from mathutils import Matrix


def build():
    if bpy.context.mode != "OBJECT":
        raise RuntimeError("Switch Blender to Object Mode before adding the table")
    width, depth, height = 1.20, 0.60, 0.75
    top_thickness, leg_width, inset = 0.035, 0.045, 0.045
    leg_height = height - top_thickness

    collection = bpy.data.collections.new("Oak Table")
    bpy.context.scene.collection.children.link(collection)
    wood = bpy.data.materials.new("Oiled Oak")
    wood.diffuse_color = (0.40, 0.20, 0.075, 1)
    wood.use_nodes = True
    shader = wood.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = wood.diffuse_color
    shader.inputs["Roughness"].default_value = 0.48

    def board(name, size, center):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center)
        obj = bpy.context.object
        obj.name = name
        obj.data.transform(Matrix.Diagonal((*size, 1)))
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        collection.objects.link(obj)
        obj.data.materials.append(wood)
        bevel = obj.modifiers.new("Rounded edges", "BEVEL")
        bevel.width = 0.003
        bevel.segments = 3

    board("Tabletop", (width, depth, top_thickness), (0, 0, height - top_thickness / 2))
    for side, x_sign in (("Left", -1), ("Right", 1)):
        for end, y_sign in (("Front", -1), ("Back", 1)):
            x = x_sign * (width / 2 - inset - leg_width / 2)
            y = y_sign * (depth / 2 - inset - leg_width / 2)
            board(f"Leg {side} {end}", (leg_width, leg_width, leg_height), (x, y, leg_height / 2))
