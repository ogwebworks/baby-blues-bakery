# The main refrigerated deli case (the "cake wall") per blender-brief.md: 2.7 x 0.85 x 1.3 m,
# three display levels (floor deck + two wire shelves), 7 cakes across each, 21 in all.
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import bmesh
import math
import bpy_kit as k
import bpy_food as food
import random

CASE_W, CASE_D, CASE_H = 2.7, 0.85, 1.3
SHELF_ZS = [0.33, 0.66, 1.0]
DECK_THICK = 0.03
FRAME = 0.05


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


def build_cabinet(origin=(0.0, 0.0, 0.0)):
    ox, oy, oz = origin
    parts = []
    mat_black = k.mat_simple("CaseBlack", "#17181a", roughness=0.5)
    mat_steel = k.mat_steel("CaseSteel")
    mat_glass = k.mat_glass("CaseGlass", roughness=0.01, smudge=0.035)
    mat_deck = k.mat_simple("CaseDeck", "#f3ead9", roughness=0.4)

    # base plinth (black, full width/depth, from floor to the first shelf's underside)
    plinth_h = SHELF_ZS[0] - DECK_THICK / 2
    plinth = _box("case_plinth", CASE_W, CASE_D, plinth_h, (ox, oy, oz + plinth_h / 2), mat_black)
    parts.append(plinth)

    # the 3 decks (floor deck + 2 wire shelves, approximated as thin solid decks for now)
    for i, z in enumerate(SHELF_ZS):
        deck = _box(f"case_deck_{i}", CASE_W - FRAME * 2, CASE_D - 0.08, DECK_THICK,
                    (ox, oy - 0.02, oz + z), mat_deck)
        parts.append(deck)
        parts.append(_box(f"case_lip_{i}", CASE_W - FRAME * 2, 0.012, 0.045,
                          (ox, oy + CASE_D / 2 - 0.054, oz + z - 0.003), mat_steel))
        # LED strip tucked up behind the lip above, washing down and back over this level's cakes
        above = SHELF_ZS[i + 1] - 0.03 if i < 2 else CASE_H - 0.02
        light_data = bpy.data.lights.new(f"case_lamp_{i}", "AREA")
        light_data.shape = "RECTANGLE"
        light_data.size, light_data.size_y = CASE_W - 0.2, 0.02
        light_data.energy = 9.0
        light_data.color = (1.0, 0.86, 0.68)
        lamp = bpy.data.objects.new(f"case_lamp_{i}", light_data)
        lamp.location = (ox, oy + CASE_D / 2 - 0.075, oz + above)
        k.look_at(lamp, (ox, oy + 0.02, oz + z))
        lamp.visible_camera = False
        bpy.context.collection.objects.link(lamp)
        parts.append(lamp)

    # back and side panels (black), up to the case height
    back = _box("case_back", CASE_W, 0.03, CASE_H, (ox, oy - CASE_D / 2 + 0.015, oz + CASE_H / 2), mat_black)
    parts.append(back)
    left = _box("case_left", 0.03, CASE_D, CASE_H, (ox - CASE_W / 2 + 0.015, oy, oz + CASE_H / 2), mat_black)
    parts.append(left)
    right = _box("case_right", 0.03, CASE_D, CASE_H, (ox + CASE_W / 2 - 0.015, oy, oz + CASE_H / 2), mat_black)
    parts.append(right)

    parts.append(_box("case_back_liner", CASE_W - 0.07, 0.004, CASE_H - 0.34,
                      (ox, oy - CASE_D / 2 + 0.034, oz + 0.33 + (CASE_H - 0.34) / 2), mat_deck))

    # stainless top
    top = _box("case_top", CASE_W, CASE_D, 0.03, (ox, oy, oz + CASE_H + 0.015), mat_steel)
    parts.append(top)

    # angled front glass: a slanted pane from the base to the top, leaning out slightly at the bottom
    glass_h = CASE_H - 0.03
    lean = 0.10
    bm = bmesh.new()
    y0 = oy + CASE_D / 2
    x0, x1 = ox - CASE_W / 2 + FRAME, ox + CASE_W / 2 - FRAME
    z0, z1 = oz + 0.32, oz + glass_h
    v00 = bm.verts.new((x0, y0 + lean, z0))
    v10 = bm.verts.new((x1, y0 + lean, z0))
    v11 = bm.verts.new((x1, y0, z1))
    v01 = bm.verts.new((x0, y0, z1))
    bm.faces.new((v00, v10, v11, v01))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("case_glass")
    bm.to_mesh(me)
    bm.free()
    glass = k.new_object(me, "case_glass")
    k.assign_material(glass, mat_glass)
    parts.append(glass)

    # black frame mullions along the glass edges (top rail + 2 verticals), thin boxes
    rail = _box("case_rail_top", CASE_W - FRAME, 0.05, 0.05,
               (ox, oy + CASE_D / 2 + lean * 0.3, oz + glass_h), mat_black)
    parts.append(rail)

    return parts


def place_catalog(built, origin=(0.0, 0.0, 0.0), cols=7):
    """built: [(cake_obj, label), ...] in catalog order. Places them floor row first (0-6),
    then middle shelf (7-13), then top shelf (14-20); renames to cake_01..cake_21 per the brief."""
    ox, oy, oz = origin
    margin = 0.16
    usable = CASE_W - margin * 2
    spacing = usable / cols
    x0 = ox + CASE_W / 2 - margin - spacing / 2  # +X is the viewer's left
    rnd = random.Random(21)
    placements = []
    for i, (cake, label) in enumerate(built):
        row = i // cols
        col = i % cols
        z = oz + SHELF_ZS[row] + DECK_THICK / 2
        x = x0 - col * spacing + rnd.uniform(-0.012, 0.012)
        cake.location = (x, oy + 0.08 + rnd.uniform(-0.02, 0.02), z)
        # hearts are modelled lobes-first; turn the point to the customer
        cake.rotation_euler.z = rnd.uniform(-0.16, 0.16) + (math.pi if cake.get("shape") == "heart" else 0)
        cake.name = f"cake_{i + 1:02d}"
        placements.append((cake, label, row, col))
    return placements


def build_cabinet_top_items(origin=(0.0, 0.0, 0.0)):
    """The stainless top, from the viewer's left (+X): framed menu card, three-step acrylic
    display, "Cinnamon Rolls" chalkboard, tray of cannoli and eclairs."""
    ox, oy, oz = origin
    top = oz + CASE_H + 0.03
    left = ox + CASE_W / 2
    y = oy + 0.2
    rnd = random.Random(4)
    parts = []
    mat_wood = k.mat_simple("SmallWood", "#6b4527", roughness=0.5)
    mat_card = k.mat_simple("MenuCardMat", "#fbf8ef", roughness=0.6)
    mat_ink = k.mat_simple("MenuInk", "#2b2622", roughness=0.7)
    mat_parchment = k.mat_simple("Parchment", "#e9dcc0", roughness=0.8)

    def pick(objs):
        parts.extend(objs if isinstance(objs, list) else [objs])

    # 1. framed menu card
    cx, w, h = left - 0.5, 0.2, 0.25
    pick(_box("menucard_frame", w + 0.028, 0.016, h + 0.028, (cx, y, top + h / 2 + 0.014), mat_wood))
    pick(_box("menucard_paper", w, 0.004, h, (cx, y + 0.0075, top + h / 2 + 0.014), mat_card))
    ty = y + 0.0102
    pick(food.text("menucard_title", "Today's Cakes", 0.027, (cx, ty, top + h - 0.022), mat_ink))
    pick(_box("menucard_rule", 0.12, 0.0006, 0.0012, (cx, ty, top + h - 0.045), mat_ink))
    pick(food.text("menucard_body", "Round\n6 in   8 in   10 in\n\nSquare\n6 in   8 in   10 in\n\nHeart\n6 in   8 in",
                   0.0165, (cx, ty, top + h * 0.42), mat_ink))

    # 2. three-step acrylic display, stepping up toward the back wall
    acrylic = k.mat_glass("AcrylicDisplay", roughness=0.02)
    dx, sw, sd = left - 0.98, 0.40, 0.105
    for i in range(3):
        sy, sz = y + 0.09 - i * sd, top + 0.045 + i * 0.055
        pick(_box(f"step_shelf_{i}", sw, sd, 0.005, (dx, sy, sz), acrylic))
        pick(_box(f"step_riser_{i}", sw, 0.004, sz - top, (dx, sy + sd / 2, (sz + top) / 2), acrylic))
        pick(_box(f"step_paper_{i}", sw - 0.03, sd - 0.015, 0.0008, (dx, sy, sz + 0.0032), mat_parchment))
        zt = sz + 0.0038
        if i < 2:
            kinds = [["choc", "peanut", "snicker"], ["oat", "thumb", "sugar"]][i]
            for j in range(9):
                kind = kinds[j // 3]
                c = food.cookie(f"cookie_{i}_{j}", kind, seed=i * 20 + j)
                lean = -0.16 if j % 3 else 0.0  # shingled, each resting on the one before
                c.location = (dx + sw / 2 - 0.055 - (j // 3) * 0.13 - (j % 3) * 0.021,
                              sy + rnd.uniform(-.005, .005), zt + (0.0055 if j % 3 else 0) + (j % 3) * 0.0015)
                c.rotation_euler = (rnd.uniform(-.04, .04), lean, rnd.uniform(0, 6))
                pick(c)
        else:
            for j in range(4):
                roll = food.cinnamon_roll(f"cinnamon_{j}", seed=j)
                roll.location = (dx + sw / 2 - 0.06 - j * 0.092, sy, zt)
                roll.rotation_euler.z = rnd.uniform(0, 6)
                pick(roll)
    pick(food.crumbs("step_crumbs", (dx, y + 0.09, top + 0.0495), 0.34, 0.08, 160, food.m_cookie(0), 1))
    pick(food.crumbs("top_crumbs", (dx, y + 0.17, top + 0.0002), 0.5, 0.08, 90, food.m_cookie(0), 2))

    # 3. chalkboard on a wooden stand
    sx = left - 1.52
    slate = k.mat_paint("SignSlate", "#26302b", roughness=0.75)
    chalk = k.mat_simple("SignChalk", "#ece8dc", roughness=0.9)
    for s in (-1, 1):
        pick(_box(f"sign_foot_{s}", 0.016, 0.09, 0.014, (sx + s * 0.085, y, top + 0.007), mat_wood))
        pick(_box(f"sign_post_{s}", 0.014, 0.014, 0.07, (sx + s * 0.085, y, top + 0.045), mat_wood))
    pick(_box("sign_frame", 0.27, 0.016, 0.165, (sx, y, top + 0.155), mat_wood))
    pick(_box("sign_slate", 0.246, 0.004, 0.141, (sx, y + 0.0072, top + 0.155), slate))
    pick(food.text("sign_text", "Cinnamon\nRolls", 0.043, (sx, y + 0.0095, top + 0.155), chalk))

    # 4. tray of cannoli and eclairs
    tx = left - 2.2
    mat_tray = k.mat_steel("PastryTray")
    pick(_box("pastrytray", 0.46, 0.27, 0.006, (tx, y, top + 0.004), mat_tray))
    for s in (-1, 1):
        pick(_box(f"pastrytray_side_{s}", 0.006, 0.27, 0.016, (tx + s * 0.23, y, top + 0.009), mat_tray))
        pick(_box(f"pastrytray_end_{s}", 0.46, 0.006, 0.016, (tx, y + s * 0.135, top + 0.009), mat_tray))
    pick(_box("pastrytray_paper", 0.43, 0.24, 0.0008, (tx, y, top + 0.0078), mat_parchment))
    for i in range(8):
        front, col = i < 4, i % 4
        o = food.cannoli(f"cannoli_{i}", i) if front else food.eclair(f"eclair_{i}", i)
        o.location = (tx + 0.155 - col * 0.103, y + (0.055 if front else -0.06) + rnd.uniform(-.005, .005), top + 0.0085)
        o.rotation_euler.z = math.pi / 2 + rnd.uniform(-.1, .1)
        pick(o)
    pick(food.crumbs("tray_crumbs", (tx, y, top + 0.0084), 0.4, 0.22, 120, food.m_cookie(0), 3))
    return parts
