# The glass-door reach-in fridge per blender-brief.md: 0.84 x 0.66 x 2.02 m, black frame,
# a single glass door slightly ajar, 4 white wire shelves, cool LED strip - plus its stock
# (pies/cheesecakes in clamshells, pudding cups, glazed pound cakes).
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import bmesh
import math
import bpy_kit as k
import bpy_food as food
import random

FRIDGE_W, FRIDGE_D, FRIDGE_H = 0.84, 0.66, 2.02
SHELF_ZS = [0.42, 0.82, 1.22, 1.62]
FRAME_T = 0.05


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


def _wire_shelf(name, w, d, loc, mat, n_rods=9):
    parts = []
    frame_t = 0.012
    rod_r = 0.004
    ox, oy, oz = loc
    parts.append(_box(f"{name}_front", w, frame_t, rod_r * 2, (ox, oy - d / 2 + frame_t / 2, oz), mat))
    parts.append(_box(f"{name}_back", w, frame_t, rod_r * 2, (ox, oy + d / 2 - frame_t / 2, oz), mat))
    parts.append(_box(f"{name}_left", frame_t, d, rod_r * 2, (ox - w / 2 + frame_t / 2, oy, oz), mat))
    parts.append(_box(f"{name}_right", frame_t, d, rod_r * 2, (ox + w / 2 - frame_t / 2, oy, oz), mat))
    step = w / (n_rods + 1)
    x0 = ox - w / 2 + step
    for i in range(n_rods):
        rx = x0 + i * step
        parts.append(_box(f"{name}_rod_{i}", rod_r * 2, d, rod_r * 2, (rx, oy, oz), mat))
    return parts


def build_fridge(origin=(0.0, 0.0, 0.0)):
    ox, oy, oz = origin
    parts = []
    mat_black = k.mat_simple("FridgeBlack", "#1a1a1c", roughness=0.55)
    mat_wire = k.mat_simple("FridgeWire", "#f2f2ec", roughness=0.35, metallic=0.2)
    mat_glass = k.mat_glass("FridgeGlass", roughness=0.02, smudge=0.05)
    mat_led = k.mat_emissive("FridgeLed", "#bfe8ff", strength=2.0, roughness=0.6)
    mat_interior = k.mat_simple("FridgeInterior", "#e9e9e4", roughness=0.5)

    plinth_h = 0.08
    parts.append(_box("fridge_plinth", FRIDGE_W, FRIDGE_D, plinth_h,
                       (ox, oy, oz + plinth_h / 2), mat_black))

    body_h = FRIDGE_H - plinth_h
    parts.append(_box("fridge_back", FRIDGE_W, 0.03, body_h,
                       (ox, oy - FRIDGE_D / 2 + 0.015, oz + plinth_h + body_h / 2), mat_interior))
    parts.append(_box("fridge_left", FRAME_T, FRIDGE_D, body_h,
                       (ox - FRIDGE_W / 2 + FRAME_T / 2, oy, oz + plinth_h + body_h / 2), mat_black))
    parts.append(_box("fridge_right", FRAME_T, FRIDGE_D, body_h,
                       (ox + FRIDGE_W / 2 - FRAME_T / 2, oy, oz + plinth_h + body_h / 2), mat_black))
    parts.append(_box("fridge_top", FRIDGE_W, FRIDGE_D, FRAME_T,
                       (ox, oy, oz + FRIDGE_H - FRAME_T / 2), mat_black))

    parts.append(_box("fridge_led", FRIDGE_W - FRAME_T * 2.4, 0.02, 0.012,
                       (ox, oy - FRIDGE_D / 2 + 0.08, oz + FRIDGE_H - FRAME_T - 0.02), mat_led))

    # white liner, so the side walls bounce light like a real reach-in instead of swallowing it
    for sx in (-1, 1):
        parts.append(_box(f"fridge_liner_{sx}", 0.004, FRIDGE_D - 0.05, body_h - 0.06,
                          (ox + sx * (FRIDGE_W / 2 - FRAME_T - 0.002), oy, oz + plinth_h + body_h / 2), mat_interior))
        # vertical LED bars behind the door jambs, aimed back across the shelves
        light_data = bpy.data.lights.new(f"fridge_lamp_{sx}", "AREA")
        light_data.shape = "RECTANGLE"
        light_data.size, light_data.size_y = 0.03, 1.7
        light_data.energy = 5.0
        light_data.color = (0.86, 0.94, 1.0)
        lamp = bpy.data.objects.new(f"fridge_lamp_{sx}", light_data)
        lamp.location = (ox + sx * (FRIDGE_W / 2 - FRAME_T - 0.02), oy + FRIDGE_D / 2 - 0.04, oz + 1.06)
        k.look_at(lamp, (ox - sx * 0.12, oy - 0.2, oz + 1.06))
        lamp.visible_camera = False
        bpy.context.collection.objects.link(lamp)
        parts.append(lamp)

    shelf_w = FRIDGE_W - FRAME_T * 2.2
    shelf_d = FRIDGE_D - 0.1
    for i, z in enumerate(SHELF_ZS):
        parts += _wire_shelf(f"fridge_shelf_{i}", shelf_w, shelf_d, (ox, oy - 0.02, oz + z), mat_wire)

    # glass door: hinged on the right (+X) side, opened slightly outward (toward +Y, into the room)
    door_w = FRIDGE_W - FRAME_T * 1.6
    door_h = body_h - 0.04
    hinge_x = ox + FRIDGE_W / 2 - FRAME_T * 0.8
    door_y0 = oy + FRIDGE_D / 2 - 0.02  # the +Y side - the room-facing opening, matching the cabinet
    open_angle = math.radians(-9)
    z0, z1 = oz + plinth_h + 0.02, oz + plinth_h + 0.02 + door_h
    ca, sa = math.cos(open_angle), math.sin(open_angle)
    def _rot(p):
        return (p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca)
    r_far = _rot((-door_w, 0.0))
    r_hinge = _rot((0.0, 0.0))
    bm = bmesh.new()
    v00 = bm.verts.new((hinge_x + r_far[0], door_y0 + r_far[1], z0))
    v10 = bm.verts.new((hinge_x + r_hinge[0], door_y0 + r_hinge[1], z0))
    v11 = bm.verts.new((hinge_x + r_hinge[0], door_y0 + r_hinge[1], z1))
    v01 = bm.verts.new((hinge_x + r_far[0], door_y0 + r_far[1], z1))
    bm.faces.new((v00, v10, v11, v01))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("fridge_door")
    bm.to_mesh(me)
    bm.free()
    door = k.new_object(me, "fridge_door")
    k.assign_material(door, mat_glass)
    parts.append(door)
    mid = _rot((-door_w / 2, 0.0))
    rail = 0.045
    for nm, dx, w_, h_, z_ in (("top", 0, door_w, rail, z1), ("bottom", 0, door_w, rail, z0),
                               ("hinge", door_w / 2, rail, door_h + rail, (z0 + z1) / 2),
                               ("latch", -door_w / 2, rail, door_h + rail, (z0 + z1) / 2),
                               ("handle", -door_w / 2 + 0.01, 0.018, 0.5, oz + 1.05)):
        dy = 0.05 if nm == "handle" else 0.0
        off = _rot((dx, dy))
        r = _box(f"fridge_door_{nm}", w_, 0.018 if nm == "handle" else 0.035, h_,
                 (hinge_x + mid[0] + off[0], door_y0 + mid[1] + off[1], z_), mat_black)
        r.rotation_euler.z = open_angle
        parts.append(r)

    return parts


# --------------------------------------------------------------------------- stock items
PUDDING = [("#e9c98b", 0.012, True), ("#f3dc86", 0.024, False), ("#e9c98b", 0.008, True), ("#f3dc86", 0.02, False)]
SHORTCAKE = [("#ecd3a0", 0.018, True), ("#d8475c", 0.012, False), ("#fbf4e4", 0.014, False), ("#d8475c", 0.012, False)]
SHELVES = [
    [("cherry", "Cherry\nCheesecake"), ("strawberry", "Strawberry\nCheesecake"), ("keylime", "Key Lime Pie")],
    [("coconut", "Coconut\nCream Pie"), ("peanut", "Peanut Butter\nCup Pie"), ("cookies", "Cookies & Cream\nPie")],
]


def build_and_place_stock(origin=(0.0, 0.0, 0.0)):
    ox, oy, oz = origin
    rnd = random.Random(11)
    mat_label = k.mat_simple("ShelfLabel", "#fbfaf4", roughness=0.55)
    mat_ink = k.mat_simple("ShelfInk", "#24211d", roughness=0.7)
    front = oy - 0.02 + (FRIDGE_D - 0.1) / 2

    def label(x, z, body):
        _box("fridge_label", 0.125, 0.002, 0.036, (x, front + 0.003, z - 0.012), mat_label)
        lines = body.count("\n") + 1
        food.text("fridge_label_text", body, 0.0125 if lines > 1 else 0.014, (x, front + 0.0045, z - 0.012), mat_ink)

    def fill(make, xs, ys, z, turn):
        """First item is built, the rest are turned and nudged copies, so no two sit the same."""
        first = make()
        spots = [(x, y) for x in xs for y in ys]
        for i, (x, y) in enumerate(spots):
            loc = (x + rnd.uniform(-.006, .006), y + rnd.uniform(-.012, .012), z)
            rot = rnd.uniform(-turn, turn)
            if i == 0:
                first.location, first.rotation_euler.z = loc, rot
            else:
                food.duplicate(first, f"{first.name}_{i}", loc, rot)

    ys = (oy + 0.13, oy - 0.10)
    for row, items in enumerate(SHELVES):
        z = oz + SHELF_ZS[row] + 0.005
        for i, (kind, body) in enumerate(items):
            x = ox + (1 - i) * 0.232  # first item on the viewer's left (+X)
            fill(lambda: food.boxed_pie(f"stock_{kind}", kind, seed=row * 7 + i), [x], ys, z, 3.1)
            label(x, z, body)
    z = oz + SHELF_ZS[2] + 0.005
    cup_ys = (oy + 0.17, oy + 0.07, oy - 0.04, oy - 0.15)
    for side, layers, garnish, body in ((1, PUDDING, "wafer", "Banana Pudding"), (-1, SHORTCAKE, "berry", "Strawberry\nShortcake")):
        xs = [ox + side * (0.075 + j * 0.105) for j in range(3)]
        fill(lambda: food.pudding_cup(f"stock_{garnish}", layers, garnish, seed=side + 5), xs, cup_ys, z, 3.1)
        label(ox + side * 0.18, z, body)
    z = oz + SHELF_ZS[3] + 0.005
    for side in (1, -1):
        fill(lambda: food.boxed_loaf(f"stock_loaf_{side}", seed=side + 3), [ox + side * 0.175], (oy + 0.16, oy + 0.01, oy - 0.14), z, 0.05)
        label(ox + side * 0.175, z, "Glazed\nPound Cake")
