"""The rest of the shop: lit pastry case, pie fridge, cookie stand, bread rack and the street wall seen
from inside. Fills SPOTS with where every item stands, so the page knows what can be clicked."""
import math, os, random
import bpy
from mathutils import Vector, Matrix
import storefront as st
import bpy_kit as k
import surfaces as sf
import pastries as ps

R = random.Random(5)
SPOTS = {}   # name: [centre x, y, z, half width, half depth, half height]
box, tube, plane, bent, copy = st.box, st.tube, st.plane, st.bent, st.copy_tree


def spot(name, x, y, z, w, d, h): SPOTS[name] = [round(v, 3) for v in (x, y, z + h / 2, w / 2, d / 2, h / 2)]


_made = {}
def item(name, v=0):
    key = (name, v)
    if key not in _made: _made[key] = ps.ITEMS[name](v); _made[key].location = (0, 0, -30)
    return _made[key]


def put(name, v, x, y, z, rot=0.0, s=1.0): return copy(item(name, v), (x, y, z), rot, s)


def grouped(name, before, loc, rot):
    g = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(g)
    for o in set(bpy.data.objects) - before - {g}:
        if o.parent is None and o.location.z > -20: o.parent = g
    g.location = loc; g.rotation_euler = (0, 0, rot); return g


def rod_shelf(M, x0, x1, y0, y1, z, gap=.026):
    """Coated wire shelf: long front and back rails with close rods between"""
    W = M["wire_white"]
    for y in (y0, (y0 + y1) / 2, y1): tube("rail", [(x0, y, z - .004), (x1, y, z - .004)], .0032, W)
    for x in (x0, x1): tube("rail", [(x, y0, z - .004), (x, y1, z - .004)], .0032, W)
    n = int((x1 - x0) / gap)
    for i in range(1, n): x = x0 + (x1 - x0) * i / n; tube("rod", [(x, y0 - .002, z), (x, y1, z)], .0017, W)


def pan(M, x, y, z, w, d):
    box("pan", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + .002, M["brushed"], .001)
    for a in ((x - w / 2 - .003, x + w / 2 + .003, y - d / 2 - .003, y - d / 2 + .001), (x - w / 2 - .003, x + w / 2 + .003, y + d / 2 - .001, y + d / 2 + .003), (x - w / 2 - .003, x - w / 2 + .001, y - d / 2, y + d / 2), (x + w / 2 - .001, x + w / 2 + .003, y - d / 2, y + d / 2)): box("pan_rim", *a, z, z + .017, M["brushed"], .0015)
    box("paper", x - w / 2 + .008, x + w / 2 - .008, y - d / 2 + .008, y + d / 2 - .008, z + .002, z + .0026, M["paper"], .0001, 1, .004); return z + .0026


def tag(M, name, x, y, z, w=.105, lean=-.22):
    """Small scalloped chalkboard on two wooden feet"""
    h = w * .62; g0 = set(bpy.data.objects); pts = []
    for i in range(120): a = math.tau * i / 120; e = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6); q = 1 + .05 * math.cos(a * 8) - .035 * math.cos(a * 4); pts.append((math.cos(a) * e * q * w / 2, math.sin(a) * e * q * h / 2))
    for s, t, m, off in ((1, .005, M["tagframe"], 0), (.86, .0058, M["slate"], -.0004)):
        n = len(pts); V = [(p[0] * s, -y0 + off, p[1] * s) for y0 in (0, t) for p in pts]; F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]; me = bpy.data.meshes.new("tag"); me.from_pydata(V, [], F); o = k.new_object(me, "tag"); me.materials.append(m); k.add_bevel(o, .0008, 2)
    key = "tag_" + name
    if key not in M: M[key] = sf.printed(key, os.path.join(st.SIGNS, key + ".png"), .95, True)
    plane("tag_text", 0, -.0066, 0, w * .84, w * .84 * 400 / 640, M[key])
    for s in (-1, 1): box("tag_foot", s * w * .27 - .006, s * w * .27 + .006, -.016, .016, -h / 2 - .008, -h / 2 + .006, M["tagframe"], .002)
    g = grouped("tag_" + name, g0, (x, y, z + h / 2 + .008), 0); g.rotation_euler = (lean, 0, R.uniform(-.06, .06))


def fill(names, x, y, z, w, d, nx, ny, rot=0.0, jig=.004, kinds=3):
    for i in range(nx):
        for j in range(ny): n = names[(i + j * 2) % len(names)]; put(n, (i * 2 + j) % kinds, x - w / 2 + w * (i + .5) / nx + R.uniform(-jig, jig), y - d / 2 + d * (j + .5) / ny + R.uniform(-jig, jig), z, rot + R.uniform(-.10, .10), R.uniform(.97, 1.04))


def pastry_case(M, cup):
    x0, x1, y0, y1, top = 1.98, 3.72, 2.68, 3.42, 1.27; B = M["black"]
    box("case_base", x0, x1, y0 + .02, y1, .07, .44, B, .008, 3); box("case_kick", x0 + .04, x1 - .04, y0 + .08, y1 - .02, 0, .07, M["rubber"], .003); box("case_grille", x0 + .12, x1 - .12, y0 + .012, y0 + .022, .13, .33, M["bronze"], .003)
    for i in range(9): box("case_slot", x0 + .14, x1 - .14, y0 + .006, y0 + .014, .145 + i * .020, .153 + i * .020, B, .001)
    box("case_deck", x0 + .015, x1 - .015, y0 + .03, y1 - .03, .44, .452, M["brushed"], .002); box("case_lip", x0, x1, y0, y0 + .03, .40, .475, M["brushed"], .006, 3); box("case_top", x0 - .012, x1 + .012, y0 + .10, y1 + .012, top - .04, top, M["brushed"], .006, 4); box("case_back", x0, x1, y1 - .02, y1, .44, top - .04, M["cream"], .003)
    for x in (x0 + .012, x1 - .012, (x0 + x1) / 2): box("case_post", x - .012, x + .012, y1 - .045, y1 - .02, .44, top - .04, B, .003)
    # raked front glass, square-cut side panes, steel trim
    me = bpy.data.meshes.new("case_glass"); f, b, zb, zt = y0 + .012, y0 + .115, .47, top - .035; me.from_pydata([(x0 + .01, f, zb), (x1 - .01, f, zb), (x1 - .01, b, zt), (x0 + .01, b, zt)], [], [(0, 1, 2, 3)]); g = k.new_object(me, "case_glass"); me.materials.append(M["caseglass"]); g.modifiers.new("s", "SOLIDIFY").thickness = .006
    for x in (x0 + .004, x1 - .004): me = bpy.data.meshes.new("case_side"); me.from_pydata([(x, f, zb), (x, y1 - .02, zb), (x, y1 - .02, zt), (x, b, zt)], [], [(0, 1, 2, 3)]); g = k.new_object(me, "case_side"); me.materials.append(M["caseglass"]); g.modifiers.new("s", "SOLIDIFY").thickness = .006
    for x in (x0 + .004, x1 - .004): tube("case_edge", [(x, f - .002, zb - .01), (x, b - .002, zt + .005)], .007, B)
    levels = ((.735, y0 + .13), (1.0, y0 + .18))
    for z, yf in levels:
        rod_shelf(M, x0 + .03, x1 - .03, yf, y1 - .05, z); box("case_strip", x0 + .05, x1 - .05, yf + .004, yf + .018, z - .022, z - .012, M["caselight"], .002)
    box("case_strip", x0 + .05, x1 - .05, y0 + .15, y0 + .17, top - .056, top - .046, M["caselight"], .002)
    for z, yc, e in ((top - .06, y0 + .20, 2.6), (.975, y0 + .24, 1.7), (.71, y0 + .22, 1.7)):
        l = bpy.data.lights.new("case", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = 1.6, .05; l.energy = e; l.color = (1, .80, .55); o = bpy.data.objects.new("case", l); o.location = (2.85, yc, z); o.rotation_euler = (math.radians(14), 0, 0); o.visible_camera = o.visible_glossy = False; bpy.context.collection.objects.link(o)
    cols = (2.275, 2.85, 3.425); plan = (("napoleon", ["napoleon"], 4, 3, math.pi / 2, .455), ("cream_puff", ["cream_puff"], 5, 3, 0, .455), ("eclair", ["eclair"], 7, 2, math.pi / 2, .455)), (("cannoli", ["cannoli"], 7, 2, math.pi / 2, .44), ("danish", ["danish", "danish_apple", "danish_blue"], 4, 3, 0, .44), ("cinnamon_roll", ["cinnamon_roll"], 4, 3, 0, .44)), (("square", ["square0", "square1", "square2"], 6, 4, 0, .30), ("croissant", None, 3, 3, 0, .30), ("muffin", None, 4, 3, 0, .30))
    for (z, yc, d), row in zip(((1.003, 3.115, .30), (.738, 3.095, .34), (.452, 3.06, .36)), plan):
        for x, (name, kinds, nx, ny, rot, _) in zip(cols, row):
            zz = pan(M, x, yc, z, .50, d)
            if kinds: fill(kinds, x, yc, zz, .48, d - .02, nx, ny, rot)
            elif name == "croissant":
                for i in range(9):
                    for r in st.model("croissant", (x - .15 + (i % 3) * .15, yc - .105 + i // 3 * .105, zz + .004), .85 + R.uniform(-.04, .04), .4 + R.uniform(-.3, .3)): pass
            else:
                for i in range(12): copy(cup[2], (x - .165 + (i % 4) * .11, yc - .115 + i // 4 * .115, zz), R.uniform(0, 6), .98)
            tag(M, name, x, yc - d / 2 - .018, z + .001, .10); spot(name, x, yc, z, .50, d, .15 if name == "muffin" else .10)
    # on top: gloves box, tip jar, ivy
    j = k.lathe("tipjar", [(0, .003), (.044, .0), (.050, .006), (.050, .105), (.042, .122), (.044, .135), (.041, .135), (.039, .122), (.046, .104), (.046, .010), (0, .008)], n=96); j.location = (2.2, 3.12, top); j.data.materials.append(M["acrylic"])
    st.model("potted_plant_02", (3.52, 3.18, top), .9, 1.0)


def cookie_stand(M):
    x, y, z0, w, d, h = 1.36, 3.06, .902, .60, .36, .50; A = M["acrylic"]; t = .005
    for a in ((x - w / 2, x - w / 2 + t, y - d / 2, y + d / 2, z0, z0 + h), (x + w / 2 - t, x + w / 2, y - d / 2, y + d / 2, z0, z0 + h), (x - w / 2, x + w / 2, y + d / 2 - t, y + d / 2, z0, z0 + h), (x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0 + h, z0 + h + t)): box("acrylic", *a, A, .0008, 1)
    plan = ((.004, ("cookie0", "cookie1")), (.168, ("cookie2", "cookie3")), (.332, ("cookie4", "square1")))
    for dz, pair in plan:
        box("acrylic_shelf", x - w / 2 + t, x + w / 2 - t, y - d / 2 + .01, y + d / 2 - t, z0 + dz, z0 + dz + t, A, .0008, 1)
        for s, n in zip((-1, 1), pair):
            cx = x + s * .143; zz = z0 + dz + t; box("paper", cx - .13, cx + .13, y - .145, y + .155, zz, zz + .0006, M["paper"], .0001, 1, .003)
            for i in range(3):
                for j in range(3):
                    for e in range(3 if (i + j) % 2 else 2):
                        if n.startswith("square") and e: continue
                        put(n, (i + j + e) % 3, cx - .085 + i * .085 + R.uniform(-.004, .004), y - .078 + j * .088 + R.uniform(-.004, .004), zz + .001 + e * .0145, R.uniform(0, 6) if not n.startswith("square") else R.uniform(-.1, .1), .96)
            if not n.startswith("square"): tag(M, n, cx, y - .163, zz, .092); spot(n, cx, y, zz, .27, .32, .12)
    spot("bars", x + .143, y, z0 + .337, .27, .32, .12)


def pie_fridge(M):
    """Tall glass-door fridge against the right-hand wall. Built facing the street, then turned."""
    b = set(bpy.data.objects); W, D, H = .82, .68, 1.98; Bk = M["black"]; f = -D / 2
    for a in ((-W / 2, -W / 2 + .045, f + .05, D / 2, .12, H), (W / 2 - .045, W / 2, f + .05, D / 2, .12, H), (-W / 2, W / 2, D / 2 - .04, D / 2, .12, H), (-W / 2, W / 2, f + .05, D / 2, H - .17, H), (-W / 2, W / 2, f + .05, D / 2, .10, .24)): box("fridge_body", *a, Bk, .008, 3)
    for a in ((-W / 2 + .046, -W / 2 + .050, f + .06, D / 2 - .04, .24, H - .17), (W / 2 - .050, W / 2 - .046, f + .06, D / 2 - .04, .24, H - .17), (-W / 2 + .046, W / 2 - .046, D / 2 - .046, D / 2 - .041, .24, H - .17), (-W / 2 + .046, W / 2 - .046, f + .06, D / 2 - .04, .24, .246)): box("fridge_liner", *a, M["white"], .001)
    box("fridge_sign", -W / 2 + .03, W / 2 - .03, f + .044, f + .052, H - .15, H - .02, M["cream"], .004); plane("fridge_text", 0, f + .043, H - .085, .19, .12, M["tag_pies"])
    for a in ((-W / 2, -W / 2 + .06, .12, H - .175), (W / 2 - .06, W / 2, .12, H - .175), (-W / 2 + .06, W / 2 - .06, .12, .20), (-W / 2 + .06, W / 2 - .06, H - .25, H - .175)): box("fridge_door", a[0], a[1], f, f + .045, a[2], a[3], Bk, .006, 3)
    box("fridge_glass", -W / 2 + .055, W / 2 - .055, f + .016, f + .022, .19, H - .24, M["caseglass"], .0005, 1); tube("fridge_handle", bent([(W / 2 - .03, f, 1.30), (W / 2 - .03, f - .045, 1.30), (W / 2 - .03, f - .045, .86), (W / 2 - .03, f, .86)], .02), .009, M["brushed"])
    for s in (-1, 1):
        box("fridge_led", s * (W / 2 - .062) - .006, s * (W / 2 - .062) + .006, f + .058, f + .072, .28, H - .28, M["coollight"], .003); l = bpy.data.lights.new("fridge", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = .05, 1.3; l.energy = 3.4; l.color = (.95, .97, 1); o = bpy.data.objects.new("fridge", l); o.location = (s * (W / 2 - .07), f + .09, .98); o.rotation_euler = (math.pi / 2, 0, s * .9); o.visible_camera = o.visible_glossy = False; bpy.context.collection.objects.link(o)
    local = {}
    for i, z in enumerate((.36, .72, 1.08, 1.42)):
        rod_shelf(M, -W / 2 + .055, W / 2 - .055, f + .09, D / 2 - .06, z)
        if i < 3:
            for s in (-1, 1): n = f"pie{i * 2 + (s > 0)}"; [put(n, v, s * .168, yy, z + .003 + lift, R.uniform(-.4, .4), .95) for v, (yy, lift) in enumerate(((-.10, 0), (.17, 0)) if i else ((-.10, 0),))]; put(n, 0, s * .168, -.10, z + .070, R.uniform(-.4, .4), .95) if i != 2 else None; local[n] = (s * .168, -.02, z, .32, .40, .16)
        else:
            for c in range(7):
                for rr in range(3): put(f"cup{(c // 2) % 3 if c < 6 else 2}", rr, -.285 + c * .095, -.15 + rr * .105, z + .003, R.uniform(0, 6))
            for c in range(3): local[f"cup{c}"] = (-.2375 + c * .19 + (.047 if c == 2 else 0), -.04, z, .19 + (.095 if c == 2 else 0), .34, .15)
    for c in (-1, 1): [tube("fridge_foot", [(c * .34, y, 0), (c * .34, y, .13)], .018, M["rubber"]) for y in (-.24, .24)]
    gx, gy = 4.6 - D / 2 - .03, 1.55; grouped("fridge", b, (gx, gy, 0), -math.pi / 2)
    for n, (x, y, z, w, d, h) in local.items(): spot(n, gx + y, gy - x, z, d, w, h)  # turned a quarter: x -> -y, y -> x


def bread_rack(M):
    x0, x1, y0, y1 = 2.0, 3.6, 4.22, 4.62
    for z in (.30, .72, 1.14, 1.56, 1.98): box("rack", x0, x1, y0, y1, z, z + .028, M["timber_x"], .004, 3)
    for x in (x0 + .015, x1 - .015):
        for y in (y0 + .015, y1 - .015): box("rack_post", x - .014, x + .014, y - .014, y + .014, 0, 2.30, M["black"], .002)
    for y in (y0 + .015, y1 - .015): box("rack_rail", x0, x1, y - .008, y + .008, 2.26, 2.29, M["black"], .002)
    for z in (.328, .748, 1.168, 1.588):
        for i in range(9): n = i // 3; put(f"loaf{n}", i % 2, x0 + .13 + i * .167, y0 + .20, z + .001, R.uniform(-.06, .06), 1.0)
    for i in range(3): tag(M, f"loaf{i}", x0 + .297 + i * .50, y0 + .012, 1.588, .13); spot(f"loaf{i}", x0 + .297 + i * .50, y0 + .2, 1.168, .50, .34, .62)
    for i in range(5): z = 2.008 + (i // 3) * .105; box("cakebox", x0 + .10 + (i % 3) * .30 + (i // 3) * .12, x0 + .37 + (i % 3) * .30 + (i // 3) * .12, y0 + .06, y0 + .33, z, z + .10, M["paper"], .002, 2, .02)


def street_wall(M):
    """Inside face of the front wall: painted lining, casings, clock, mat, framed print, broom"""
    L, Rr, y = -3.4, 4.6, .16; D = st.DOOR; holes = [(D[0] - .02, D[1] + .02, -1, D[3] + .02)] + [(a - .02, b + .02, c - .02, d + .02) for a, b, c, d in st.WIN]; ed = sorted({L, Rr, *[v for h in holes for v in h[:2]]})
    for a, b in zip(ed, ed[1:]):
        spans = [(0, 2.70)]
        for h in holes:
            if a >= h[0] - 1e-6 and b <= h[1] + 1e-6: spans = [p for z0, z1 in spans for p in ((z0, min(z1, h[2])), (max(z0, h[3]), z1)) if p[1] - p[0] > .02]
        for z0, z1 in spans: box("lining", a, b, .14, y, z0, z1, M["bluewall"], .0004, 1)
    for x0, x1, z0, z1 in ((D[0], D[1], .0, D[3]), (st.WIN[0][0], st.WIN[1][1], st.WIN[0][2], st.WIN[0][3])):
        for a in ((x0 - .10, x0 - .005, z0 - (.09 if z0 else 0), z1 + .095), (x1 + .005, x1 + .10, z0 - (.09 if z0 else 0), z1 + .095), (x0 - .005, x1 + .005, z1 + .004, z1 + .095)): box("casing", a[0], a[1], y - .002, y + .018, a[2], a[3], M["white"], .004, 3)
    box("casing", st.WIN[0][1] + .004, st.WIN[1][0] - .004, y - .002, y + .018, st.WIN[0][2], st.WIN[0][3] + .004, M["white"], .004, 3)
    for a, b in ((L, D[0] - .10), (D[1] + .10, Rr)): box("skirt", a, b, y, y + .016, 0, .13, M["white"], .004, 3)
    box("cornice", L, Rr, y, y + .05, 2.63, 2.70, M["white"], .012, 4)
    for x, s in ((L, 1), (Rr, -1)): box("side_skirt", min(x + s * .05, x + s * .066), max(x + s * .05, x + s * .066), .14, 4.7, 0, .13, M["white"], .004, 3); box("side_cornice", min(x + s * .05, x + s * .10), max(x + s * .05, x + s * .10), .14, 4.7, 2.63, 2.70, M["white"], .012, 4)
    box("mat", D[0] - .02, D[1] + .02, .24, .86, .0005, .012, M["mat"], .004, 2)
    # clock over the door
    cx, cz = (D[0] + D[1]) / 2, 2.43; q = k.lathe("clock_rim", [(.128, 0), (.150, 0), (.152, .018), (.142, .030), (.130, .026), (.128, .010)], n=96); q.rotation_euler = (-math.pi / 2, 0, 0); q.location = (cx, y, cz); q.data.materials.append(M["black"]); q = k.lathe("clock_face", [(0, .008), (.130, .008)], n=96); q.rotation_euler = (-math.pi / 2, 0, 0); q.location = (cx, y, cz); q.data.materials.append(M["clockface"])
    hand = lambda a, l, w, dy: tube("clock_hand", [(cx + math.sin(a) * .015, y + dy, cz - math.cos(a) * .015), (cx - math.sin(a) * l, y + dy, cz + math.cos(a) * l)], w, M["black"])
    hand(math.tau * 9.17 / 12, .062, .0032, .014); hand(math.tau * 10 / 60, .098, .0022, .018)
    for i in range(12): a = math.tau * i / 12; box("tick", cx - math.sin(a) * .112 - .003, cx - math.sin(a) * .112 + .003, y + .009, y + .011, cz + math.cos(a) * .112 - .007, cz + math.cos(a) * .112 + .007, M["black"], .0005, 1)
    # left wall: a framed print of the poster art, and a big plant; right of the windows another plant
    b = set(bpy.data.objects); box("print_frame", -.46, .46, 0, .025, -.36, .36, M["timber_x"], .005, 3); plane("print", 0, -.0015, 0, .80, .60, M["poster"]); grouped("print", b, (L + .078, 1.75, 1.62), math.pi / 2)
    st.model("potted_plant_04", (-2.95, .72, 0), 1.5, .9); st.model("potted_plant_04", (3.9, .62, 0), 1.25, 2.4)
    spot("print", L + .08, 1.75, 1.26, .06, .92, .72); spot("clock", cx, y, 2.28, .3, .06, .3)


def build(M, cup):
    n = sf.simple; M["tagframe"] = n("Tag wood", "#e4d2ac", .6); M["caseglass"] = k.mat_glass("Case glass", 0, .02); M["tag_pies"] = sf.printed("tag_pies", os.path.join(st.SIGNS, "tag_pies.png"), .8, True)
    for f in (cookie_stand, pie_fridge, bread_rack, street_wall): f(M)
    pastry_case(M, cup)
    import json; bpy.context.scene["spots"] = json.dumps(SPOTS); bpy.context.scene["protos"] = json.dumps({n: o.name for (n, v), o in sorted(_made.items(), reverse=True)} | {"muffin": cup[2].name})
