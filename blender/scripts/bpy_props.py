# Smaller room props per blender-brief.md: the wall clock, the three abstract color-field
# paintings, and the potted plant. (Design counter, cupcake stand and wall shelving follow
# in a second pass.)
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import math
import bpy_kit as k

TAU = math.pi * 2


def _box(name, w, d, h, loc, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (w, d, h)
    obj.location = loc
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        k.assign_material(obj, mat)
    return obj


# --------------------------------------------------------------------------- clock
def build_clock(name="clock", radius=0.16):
    """Built facing +Y by default (the room-interior-facing convention used throughout)."""
    parts = []
    mat_rim = k.mat_simple(f"{name}_rimmat", "#141414", roughness=0.4)
    mat_face = k.mat_simple(f"{name}_facemat", "#f6f1e4", roughness=0.5)
    mat_hand = k.mat_simple(f"{name}_handmat", "#1a1a1a", roughness=0.4)

    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=0.03, vertices=48)
    rim = bpy.context.active_object
    rim.name = f"{name}_rim"
    rim.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    k.assign_material(rim, mat_rim)
    parts.append(rim)

    bpy.ops.mesh.primitive_cylinder_add(radius=radius * 0.9, depth=0.012, vertices=48,
                                         location=(0, 0.012, 0))
    face = bpy.context.active_object
    face.name = f"{name}_face"
    face.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    k.assign_material(face, mat_face)
    parts.append(face)

    def _hand(hname, length, width, angle_deg):
        ang = math.radians(angle_deg)
        bpy.ops.mesh.primitive_cube_add(size=1)
        h = bpy.context.active_object
        h.name = hname
        h.scale = (width, 0.004, length)
        h.rotation_euler = (0, ang, 0)
        h.location = (math.sin(ang) * length / 2, 0.02, math.cos(ang) * length / 2)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        k.assign_material(h, mat_hand)
        return h

    parts.append(_hand(f"{name}_hour", radius * 0.5, 0.012, -35))
    parts.append(_hand(f"{name}_minute", radius * 0.78, 0.008, 160))

    for i in range(12):
        ang = i * TAU / 12
        major = (i % 3 == 0)
        s = 0.014 if major else 0.008
        bpy.ops.mesh.primitive_cube_add(size=1)
        t = bpy.context.active_object
        t.name = f"{name}_tick_{i}"
        t.scale = (s, 0.004, s)
        t.location = (math.sin(ang) * radius * 0.82, 0.018, math.cos(ang) * radius * 0.82)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        k.assign_material(t, mat_hand)
        parts.append(t)

    return parts


# --------------------------------------------------------------------------- paintings
def build_painting(name, w, h, color_a, color_b, mat_frame, wall_axis="x", thickness=0.03):
    """A framed abstract color-field canvas with a white mat board. Built centered at local
    origin, protruding toward +Y (wall_axis='x', for back/left-ish walls) or +X (wall_axis='y')
    - the room-interior-facing default used throughout; shift the returned parts to the mount
    point afterward."""
    mat_white = k.mat_simple(f"{name}_matboard", "#f7f5ef", roughness=0.7)
    mat_canvas = k.mat_colorfield(f"{name}_canvas", color_a, color_b)
    parts = []
    if wall_axis == "x":
        parts.append(_box(f"{name}_frame", w, thickness, h, (0, thickness * 0.5, 0), mat_frame))
        parts.append(_box(f"{name}_mat", w * 0.92, thickness * 0.3, h * 0.92,
                           (0, thickness * 0.88, 0), mat_white))
        parts.append(_box(f"{name}_canvas", w * 0.82, thickness * 0.22, h * 0.82,
                           (0, thickness * 1.1, 0), mat_canvas))
    else:
        parts.append(_box(f"{name}_frame", thickness, w, h, (thickness * 0.5, 0, 0), mat_frame))
        parts.append(_box(f"{name}_mat", thickness * 0.3, w * 0.92, h * 0.92,
                           (thickness * 0.88, 0, 0), mat_white))
        parts.append(_box(f"{name}_canvas", thickness * 0.22, w * 0.82, h * 0.82,
                           (thickness * 1.1, 0, 0), mat_canvas))
    return parts


# --------------------------------------------------------------------------- potted plant
def _leaf_blade(name, ang, length, mat, base_z):
    n = 6
    pts, radii = [], []
    for i in range(n):
        u = i / (n - 1)
        out = length * 0.8 * (u ** 1.3)
        pts.append((math.sin(ang) * out, math.cos(ang) * out, base_z + length * u))
        radii.append(length * 0.05 * (1 - u) + 0.003)
    leaf = k.swept_tube(name, pts, radii, n_sides=6, cap_start=True, cap_end=True)
    k.assign_material(leaf, mat)
    return leaf


def build_plant(name="plant", height=0.58, seed=5):
    parts = []
    mat_pot = k.mat_simple(f"{name}_potmat", "#9c5b3c", roughness=0.8)
    mat_soil = k.mat_simple(f"{name}_soilmat", "#241b15", roughness=0.95)
    leaf_mats = [k.mat_simple(f"{name}_leafmat_{i}", c, roughness=0.5)
                 for i, c in enumerate(["#3f6b3a", "#5c8a4c", "#355930"])]

    pot_h = height * 0.34
    bpy.ops.mesh.primitive_cone_add(radius1=height * 0.19, radius2=height * 0.24,
                                     depth=pot_h, vertices=20, location=(0, 0, pot_h / 2))
    pot = bpy.context.active_object
    pot.name = f"{name}_pot"
    bpy.ops.object.shade_smooth()
    k.assign_material(pot, mat_pot)
    parts.append(pot)

    bpy.ops.mesh.primitive_cylinder_add(radius=height * 0.215, depth=0.02, vertices=20,
                                         location=(0, 0, pot_h - 0.006))
    soil = bpy.context.active_object
    soil.name = f"{name}_soil"
    k.assign_material(soil, mat_soil)
    parts.append(soil)

    rnd = k.rng(seed)
    n_leaves = 12
    for i in range(n_leaves):
        ang = (i / n_leaves) * TAU + (rnd() - 0.5) * 0.4
        leaf_len = height * (0.46 + rnd() * 0.22)
        mat = leaf_mats[i % len(leaf_mats)]
        parts.append(_leaf_blade(f"{name}_leaf_{i}", ang, leaf_len, mat, pot_h))

    return parts

