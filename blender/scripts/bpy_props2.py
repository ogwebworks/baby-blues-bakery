# Larger room props per blender-brief.md: the design counter + turntable, the freestanding
# tiered cupcake stand, and the wall shelving + its stock (including the downloaded Poly Haven
# croissant/carrot-cake/hamburger-bun models for real photoreal variety, per the user's request
# to use open-source assets where they fit).
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import math
import bpy_kit as k

TAU = math.pi * 2
POLYHAVEN = os.path.join(os.path.dirname(__file__), "..", "assets", "polyhaven")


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


def _cyl(name, r, h, loc, mat=None, r2=None, vertices=32):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=vertices, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=vertices, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        k.assign_material(obj, mat)
    return obj


# --------------------------------------------------------------------------- design counter
def build_counter(w=1.1, d=0.7, h=0.92):
    parts = []
    mat_white = k.mat_paint("CounterWhite", "#f1eee5", roughness=0.42)
    mat_oak = k.mat_wood("CounterOak", os.path.join(POLYHAVEN, "oak_veneer_01"))
    mat_ceramic = k.mat_simple("TurntableCeramic", "#f7f5f0", roughness=0.22)
    mat_box = k.mat_simple("CakeBoxWhite", "#fbfaf5", roughness=0.6)
    mat_tip = k.mat_steel("PipingTip")

    top_t = 0.04
    body_h = h - top_t
    parts.append(_box("counter_body", w, d, body_h, (0, 0, body_h / 2), mat_white))
    n = max(2, int(w / 0.22))
    step = w / n
    x0 = -w / 2 + step / 2
    for i in range(n):
        bx = x0 + i * step
        parts.append(_box(f"counter_batten_{i}", 0.03, d + 0.01, body_h - 0.06,
                           (bx, 0, body_h / 2), mat_white))
    parts.append(_box("counter_top", w + 0.03, d + 0.03, top_t, (0, 0, body_h + top_t / 2), mat_oak))

    deck = body_h + top_t
    plate_r = 0.19
    ped_h = 0.05
    parts.append(_cyl("turntable_pedestal", plate_r * 0.35, ped_h,
                       (0, 0, deck + ped_h / 2), mat_ceramic, vertices=96))
    pt = deck + ped_h
    plate = k.lathe("turntable_plate", [(0, pt), (plate_r * 0.9, pt), (plate_r * 0.985, pt + 0.004), (plate_r, pt + 0.010),
                                        (plate_r * 0.992, pt + 0.016), (plate_r * 0.97, pt + 0.018), (0, pt + 0.018)], n=160)
    k.assign_material(plate, mat_ceramic)
    parts.append(plate)

    for i in range(3):
        bs = 0.22 - i * 0.006
        parts.append(_box(f"counter_cakebox_{i}", bs, bs, 0.02,
                           (w * 0.3, d * 0.22, deck + 0.01 + i * 0.021), mat_box))

    # piping nozzles standing on the counter
    for i, (dx, dy, tall) in enumerate([(0, 0, 0.036), (0.034, 0.018, 0.032), (0.03, -0.024, 0.038), (-0.03, 0.026, 0.034), (0.062, -0.004, 0.03)]):
        tip = k.lathe(f"piping_tip_{i}", [(0.0115, 0), (0.012, 0.0012), (0.0108, 0.003), (0.0042, tall), (0.0032, tall), (0.0098, 0.003)],
                      n=56, rib=0.22, rib_n=7, ribbed=(3, 4))
        tip.location = (-w * 0.36 + dx * 0.9, -d * 0.24 + dy, deck)
        k.assign_material(tip, mat_tip)
        parts.append(tip)
    return parts


# --------------------------------------------------------------------------- cupcake stand
def _mini_cupcake(name, mat_liner, mat_frost, style, topping_mat=None, seed=0):
    liner_r_top, liner_r_bot, liner_h = 0.028, 0.02, 0.03
    liner = k.lathe(f"{name}_liner", [(0, 0), (liner_r_bot, 0), (liner_r_top, liner_h), (liner_r_top * 0.9, liner_h), (0, liner_h * 0.95)],
                    n=144, rib=0.035, rib_n=36, ribbed=(1, 2))
    k.assign_material(liner, mat_liner)
    parts = [liner]
    if style == "swirl":
        frosting = k.rosette_mesh(f"{name}_frosting", radius=liner_r_top * 0.95, seed=seed, rings=4,
                                   height=0.034)
    elif style == "rose":
        frosting = k.rosette_mesh(f"{name}_frosting", radius=liner_r_top * 0.9, seed=seed, rings=2,
                                   height=0.02)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=liner_r_top * 0.85, segments=12, ring_count=8,
                                              location=(0, 0, liner_r_top * 0.3))
        frosting = bpy.context.active_object
        frosting.name = f"{name}_frosting"
        frosting.scale.z = 0.8
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.shade_smooth()
    frosting.location.z += liner_h
    k.assign_material(frosting, mat_frost)
    parts.append(frosting)
    if topping_mat:
        rnd = k.rng(seed + 500)
        n_top = 3 + int(rnd() * 3)
        bpy.context.view_layer.update()
        for i in range(n_top):
            ang = rnd() * TAU
            rr = rnd() * liner_r_top * 0.5
            # rest each one on the icing surface directly below it
            hit, p, _, _ = frosting.ray_cast((math.cos(ang) * rr, math.sin(ang) * rr, 0.2), (0, 0, -1))
            if not hit:
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0036, segments=10, ring_count=8,
                                                  location=(p.x, p.y, liner_h + p.z + 0.0015))
            t = bpy.context.active_object
            t.name = f"{name}_top_{i}"
            bpy.ops.object.shade_smooth()
            k.assign_material(t, topping_mat)
            parts.append(t)
    return parts


def build_cupcake_stand(tiers_r=(0.26, 0.19, 0.13), total_h=0.85):
    parts = []
    mat_white = k.mat_simple("StandWhite", "#f6f3ea", roughness=0.4)
    mat_liner = k.mat_simple("CupcakeLiner", "#fbfaf5", roughness=0.5)
    frost_colors = ["#f4d0da", "#cfe8df", "#f6e2a6", "#e3d3ef", "#f7c9b0"]
    topping_colors = [None, "#8a1f2b", "#8a5a2b", "#ffffff", None]

    n = len(tiers_r)
    # tier 0 (largest) lowest, shrinking upward, spread across the pedestal's height
    tier_zs = [0.05 + i * (total_h - 0.09) / (n - 1) for i in range(n)]

    parts.append(_cyl("stand_pedestal_base", 0.14, 0.03, (0, 0, 0.015), mat_white, vertices=96))
    pedestal_top = tier_zs[-1] - 0.01
    parts.append(_cyl("stand_pedestal", 0.025, pedestal_top - 0.03,
                       (0, 0, 0.03 + (pedestal_top - 0.03) / 2), mat_white))

    seed_counter = 0
    jit = k.rng(77)
    for ti, r in enumerate(tiers_r):
        tz = tier_zs[ti]
        parts.append(_cyl(f"stand_tier_{ti}", r, 0.02, (0, 0, tz), mat_white, vertices=96))
        n_cups = max(5, int(r * 26))
        for i in range(n_cups):
            ang = i * TAU / n_cups + (jit() - 0.5) * 0.09
            cx = math.cos(ang) * (r - 0.045 + (jit() - 0.5) * 0.01)
            cy = math.sin(ang) * (r - 0.045 + (jit() - 0.5) * 0.01)
            style = ["swirl", "rose", "dollop"][seed_counter % 3]
            fcolor = frost_colors[seed_counter % len(frost_colors)]
            tcolor = topping_colors[seed_counter % len(topping_colors)]
            mat_frost = k.mat_frosting(f"cupstand_frost_{seed_counter}", fcolor, roughness=0.35)
            topping_mat = k.mat_simple(f"cupstand_top_{seed_counter}", tcolor, roughness=0.3) if tcolor else None
            group = _mini_cupcake(f"cupstand_cup_{seed_counter}", mat_liner, mat_frost, style,
                                   topping_mat, seed=seed_counter)
            for o in group:
                o.location.x += cx
                o.location.y += cy
                o.location.z += tz + 0.01
            parts += group
            seed_counter += 1
    return parts


# --------------------------------------------------------------------------- wall shelving
def _bread_loaf(name, mat_bread, mat_bag):
    loaf = k.rounded_box(0.26, 0.11, 0.1, f"{name}_loaf", bevel=0.03, segments=3)
    k.assign_material(loaf, mat_bread)
    bag = k.rounded_box(0.29, 0.13, 0.12, f"{name}_bag", bevel=0.02, segments=2)
    k.assign_material(bag, mat_bag)
    return [loaf, bag]


def _fudge_tray(name, mat_tray):
    parts = [_box(f"{name}_tray", 0.26, 0.18, 0.015, (0, 0, 0.0075), mat_tray)]
    colors = ["#5a3a24", "#caa15a", "#7a4a2a", "#e8d9b0", "#4a2e1c", "#caa15a"]
    for i in range(6):
        col, row = i % 3, i // 3
        mat = k.mat_glossy(f"{name}_fudge_{i}", colors[i], roughness=0.3)
        x = -0.07 + col * 0.07
        y = -0.03 + row * 0.06
        _box(f"{name}_piece_{i}", 0.06, 0.05, 0.035, (x, y, 0.015 + 0.0175), mat)
        parts.append(bpy.data.objects[f"{name}_piece_{i}"])
    return parts


def _cookie_box(name, mat_box):
    parts = [_box(f"{name}_base", 0.22, 0.16, 0.03, (0, 0, 0.015), mat_box)]
    mat_cookie = k.mat_baked(f"{name}_cookiemat", "#d3a05e", "#a0682f")
    for i in range(6):
        col, row = i % 3, i // 3
        x, y = -0.07 + col * 0.07, -0.035 + row * 0.07
        bpy.ops.mesh.primitive_cylinder_add(radius=0.028, depth=0.012, vertices=20, location=(x, y, 0.036))
        c = bpy.context.active_object
        c.name = f"{name}_cookie_{i}"
        bpy.ops.object.shade_smooth()
        k.assign_material(c, mat_cookie)
        parts.append(c)
    return parts


def _sheet_pan_cupcakes(name, rows=2, cols=4):
    mat_pan = k.mat_steel(f"{name}_panmat")
    mat_liner = k.mat_simple(f"{name}_linermat", "#fbfaf5", roughness=0.5)
    w, d = cols * 0.075, rows * 0.075
    parts = [_box(f"{name}_pan", w + 0.03, d + 0.03, 0.015, (0, 0, 0.0075), mat_pan)]
    seed = 0
    for r in range(rows):
        for c in range(cols):
            x = -w / 2 + 0.0375 + c * 0.075
            y = -d / 2 + 0.0375 + r * 0.075
            mat_frost = k.mat_frosting(f"{name}_frost_{seed}", "#f1c6d6", roughness=0.35)
            group = _mini_cupcake(f"{name}_cup_{seed}", mat_liner, mat_frost, "swirl", seed=seed)
            for o in group:
                o.location.x += x
                o.location.y += y
                o.location.z += 0.015
            parts += group
            seed += 1
    return parts


def _import_polyhaven(folder, filename, name_prefix, scale=1.0):
    path = os.path.join(POLYHAVEN, folder, filename)
    if not os.path.exists(path):
        print("MISSING polyhaven asset:", path)
        return []
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    new_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]
    roots = [o for o in new_objs if o.parent is None]
    for i, o in enumerate(roots):
        o.name = f"{name_prefix}_{i}"
        if scale != 1.0:
            o.scale = (o.scale.x * scale, o.scale.y * scale, o.scale.z * scale)
    return roots


def build_wall_shelving(w=1.3, d=0.32, h=1.6, n_shelves=3):
    parts = []
    mat_metal = k.mat_simple("ShelfMetal", "#17181a", roughness=0.5)
    mat_oak = k.mat_wood("ShelfOak", os.path.join(POLYHAVEN, "oak_veneer_01"))
    mat_bread = k.mat_baked("BreadCrust", "#cf9750", "#8a5224")
    mat_bag = k.mat_glass("BreadBag")
    mat_tray = k.mat_simple("FudgeTray", "#e9e3da", roughness=0.4)
    mat_boxwhite = k.mat_simple("CookieBoxWhite", "#fbfaf5", roughness=0.6)

    post_r = 0.015
    for sx in (-w / 2 + post_r, w / 2 - post_r):
        parts.append(_cyl("shelf_post", post_r, h, (sx, 0, h / 2), mat_metal))

    shelf_zs = [h * (i + 1) / (n_shelves + 1) for i in range(n_shelves)]
    for i, z in enumerate(shelf_zs):
        parts.append(_box(f"shelf_board_{i}", w, d, 0.025, (0, 0, z), mat_oak))
        parts.append(_box(f"shelf_bracket_l_{i}", post_r * 2.2, d, 0.01, (-w / 2 + post_r, 0, z - 0.03), mat_metal))
        parts.append(_box(f"shelf_bracket_r_{i}", post_r * 2.2, d, 0.01, (w / 2 - post_r, 0, z - 0.03), mat_metal))

    def _shift(objs, x, y, z):
        for o in objs:
            o.location.x += x
            o.location.y += y
            o.location.z += z
        return objs

    z0 = shelf_zs[0] + 0.0125
    boxes = [_box(f"shelf_bakerybox_{i}", 0.16, 0.1, 0.02, (0, 0, 0.01 + i * 0.021), mat_boxwhite)
             for i in range(3)]
    _shift(boxes, -w * 0.32, 0, z0)
    parts += boxes

    loaf1 = _shift(_bread_loaf("shelf_loaf1", mat_bread, mat_bag), 0.0, 0, z0)
    parts += loaf1

    buns = _import_polyhaven("hamburger_buns", "hamburger_buns_2k.gltf", "ph_buns", scale=1.0)
    _shift(buns, w * 0.26, 0, z0 + 0.02)
    parts += buns

    z1 = shelf_zs[1] + 0.0125
    fudge = _shift(_fudge_tray("shelf_fudge", mat_tray), -w * 0.33, 0, z1)
    cookiebox = _shift(_cookie_box("shelf_cookiebox", mat_boxwhite), w * 0.02, 0, z1)
    parts += fudge + cookiebox

    z2 = shelf_zs[2] + 0.0125
    pan = _shift(_sheet_pan_cupcakes("shelf_pan", rows=2, cols=4), -w * 0.1, 0, z2)
    parts += pan

    croissants = _import_polyhaven("croissant", "croissant_2k.gltf", "ph_croissant", scale=1.0)
    _shift(croissants, w * 0.3, 0, z1 + 0.03)
    parts += croissants

    carrot_cake = _import_polyhaven("carrot_cake", "carrot_cake_2k.gltf", "ph_carrotcake", scale=1.0)
    _shift(carrot_cake, w * 0.3, 0, z2 + 0.02)
    parts += carrot_cake

    return parts
