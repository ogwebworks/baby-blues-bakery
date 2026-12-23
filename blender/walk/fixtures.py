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


def spot(name, x, y, z, w, d, h):
    """Something found in two places is stored as name, name#2 ..."""
    q, i = name, 2
    while q in SPOTS: q = f"{name}#{i}"; i += 1
    SPOTS[q] = [round(v, 3) for v in (x, y, z + h / 2, w / 2, d / 2, h / 2)]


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


def white(M, name, x, y, z, w=.115, lean=-.42, rot=0.0):
    """Printed white card propped against a tray"""
    key = "white_" + name
    if key not in M: M[key] = sf.printed(key, os.path.join(st.SIGNS, key + ".png"), .55)
    h = w * 300 / 640; g0 = set(bpy.data.objects); box("card", -w / 2, w / 2, .0004, .0014, -h / 2, h / 2, M["white"], .0002, 1); plane("card_print", 0, 0, 0, w, h, M[key]); g = grouped(key, g0, (x, y, z + h / 2 * math.cos(lean)), rot); g.rotation_euler = (lean, R.uniform(-.03, .03), rot + R.uniform(-.05, .05))


def fill(names, x, y, z, w, d, nx, ny, rot=0.0, jig=.004, kinds=3):
    for i in range(nx):
        for j in range(ny): n = names[(i + j * 2) % len(names)]; put(n, (i * 2 + j) % kinds, x - w / 2 + w * (i + .5) / nx + R.uniform(-jig, jig), y - d / 2 + d * (j + .5) / ny + R.uniform(-jig, jig), z, rot + R.uniform(-.10, .10), R.uniform(.97, 1.04))


def lamp(name, x, y, z, w, e, color, tilt=0.0):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = w, .05; l.energy = e; l.color = color; o = bpy.data.objects.new(name, l); o.location = (x, y, z); o.rotation_euler = (math.radians(tilt), 0, 0); o.visible_camera = o.visible_glossy = False; bpy.context.collection.objects.link(o)


def sheet(name, pts, x0, x1, mat, t=.006):
    """Glass or metal bent along a side profile [(y, z)...]"""
    me = bpy.data.meshes.new(name); n = len(pts); me.from_pydata([(x, y, z) for x in (x0, x1) for y, z in pts], [], [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]); o = k.new_object(me, name); me.materials.append(mat); [setattr(p, "use_smooth", True) for p in me.polygons]; o.modifiers.new("s", "SOLIDIFY").thickness = t; return o


F = 3.10                       # front of the line of cases
A0, A1, S1, B1 = -2.30, -.45, .75, 2.45   # lit case, steel counter, curved case


def back_doors(M, x0, x1, y, z0, z1):
    """Black sliding doors with dark glass on the staff side"""
    box("case_back", x0, x1, y - .012, y, z0, z1, M["case_dark"], .002, 1); w = (x1 - x0) / 2
    for i in (0, 1):
        a, b = x0 + w * i, x0 + w * (i + 1)
        for q in ((a, a + .035, z0, z1), (b - .035, b, z0, z1), (a, b, z0, z0 + .03), (a, b, z1 - .03, z1)): box("door_frame", q[0], q[1], y - .024, y - .010, q[2], q[3], M["black"], .002)


def lit_case(M, made, cup):
    """The black case with flat glass: warm light, pastries on the wire shelf, decorated cakes on trays below"""
    x0, x1, y0, y1, top = A0, A1, F, F + .76, 1.22; B = M["casepaint"]
    box("case_base", x0, x1, y0 + .015, y1, .02, .36, B, .006, 3)
    for z0, z1 in ((.05, .16), (.175, .30)): box("case_kick", x0 + .05, x1 - .05, y0 + .004, y0 + .02, z0, z1, B, .004, 2)
    for a in ((x0, x0 + .035, .36, top - .045), (x1 - .035, x1, .36, top - .045), (x0 + .035, x1 - .035, .335, .372), (x0 + .035, x1 - .035, top - .10, top - .045)): box("case_frame", a[0], a[1], y0 - .004, y0 + .035, a[2], a[3], B, .004, 3)
    for x, s in ((x0, 1), (x1, -1)): box("case_side", min(x, x + s * .03), max(x, x + s * .03), y0 + .035, y1, .36, top - .045, B, .003); box("case_lining", min(x + s * .03, x + s * .036), max(x + s * .03, x + s * .036), y0 + .036, y1 - .03, .37, top - .05, M["cream"], .001, 1)
    box("case_top", x0 - .012, x1 + .012, y0 - .018, y1 + .012, top - .045, top, M["brushed"], .006, 4); box("case_deck", x0 + .03, x1 - .03, y0 + .03, y1 - .02, .36, .374, M["deck"], .001); back_doors(M, x0 + .036, x1 - .036, y1 - .004, .374, top - .05)
    sheet("case_glass", [(y0 + .012, .37), (y0 + .012, top - .098)], x0 + .034, x1 - .034, M["caseglass"]); box("light_shelf", x0 + .06, x1 - .06, y0 + .16, y0 + .30, top - .105, top - .095, M["cream"], .003); box("case_strip", x0 + .08, x1 - .08, y0 + .19, y0 + .205, top - .118, top - .106, M["caselight"], .002)
    zs, yf, yb = .800, y0 + .20, y1 - .05; rod_shelf(M, x0 + .04, x1 - .04, yf, yb, zs, .024); box("shelf_lip", x0 + .04, x1 - .04, yf - .006, yf + .004, zs - .022, zs + .002, M["cream"], .003); box("case_strip", x0 + .08, x1 - .08, yf + .012, yf + .024, zs - .026, zs - .014, M["caselight"], .002)
    warm = (1, .78, .50); lamp("case", (x0 + x1) / 2, y0 + .20, top - .125, 1.6, 4.4, warm, 14); lamp("case", (x0 + x1) / 2, yf + .02, zs - .03, 1.6, 2.8, (1, .86, .66), -8)
    # wire shelf: five small sheet pans with printed cards
    W = (x1 - x0 - .10) / 5; yc = yf + .235
    for i, n in enumerate(("cream_puff", "napoleon", "eclair", "cupcakes", "muffin")):
        x = x0 + .05 + W * (i + .5); z = pan(M, x, yc, zs + .003, W - .022, .42)
        if n in ("cupcakes", "muffin"):
            for a in range(3):
                for b in range(4): copy(cup[2] if n == "muffin" else cup[(a + b) % 2], (x - .098 + a * .098 + R.uniform(-.003, .003), yc - .150 + b * .098 + R.uniform(-.003, .003), z), R.uniform(0, 6), R.uniform(.92, .97))
        else: nx, ny, rot = dict(cream_puff=(3, 4, 0), napoleon=(3, 3, math.pi / 2), eclair=(5, 2, math.pi / 2))[n]; fill([n], x, yc, z, W - .05, .39, nx, ny, rot)
        white(M, n, x, yf + .006, zs + .004, .15); spot(n, x, yc, zs, W - .02, .42, .11)
    # below: the decorated cakes, two to a tray
    W = (x1 - x0 - .10) / 3; order = (("rose_tiers", "berry_heart"), ("drip_slice", "moon"), ("teal_garden", "ruffled_chocolate")); size = dict(rose_tiers=(.27, .30), drip_slice=(.24, .19), berry_heart=(.25, .10), teal_garden=(.24, .15), moon=(.28, .10), ruffled_chocolate=(.24, .11))
    for i, pair in enumerate(order):
        x = x0 + .05 + W * (i + .5); z = pan(M, x, y0 + .30, .375, W - .03, .46)
        for s, n, y in zip((-1, 1), pair, (y0 + .36, y0 + .235)):
            cx = x + s * .143; zz = z
            if n in ("ruffled_chocolate", "moon", "berry_heart"): zz = st.cakestand(M, cx, y, z, .13, .075)
            copy(made[n], (cx, y, zz), (-math.pi / 2 - .3) if n == "drip_slice" else 0, .90); w, h = size[n]; spot(n, cx, y, z, w, w, h * .92 + zz - z)
    white(M, "cakes", (x0 + x1) / 2 + .01, y0 + .052, .376, .15)


def acrylic(M, x, y, z0, plan, w=.60, d=.38, h=.50, chalk=False):
    """Clear countertop case: hinged back, three sloping trays lined with paper"""
    A = M["acrylic"]; t = .005; T = len(plan); gap = (h - .06) / T
    for a in ((x - w / 2, x - w / 2 + t, y - d / 2, y + d / 2, z0, z0 + h), (x + w / 2 - t, x + w / 2, y - d / 2, y + d / 2, z0, z0 + h), (x - w / 2 + t, x + w / 2 - t, y + d / 2 - t, y + d / 2, z0, z0 + h), (x - w / 2 + t, x + w / 2 - t, y - d / 2, y - d / 2 + t, z0, z0 + h), (x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0 + h, z0 + h + t)): box("acrylic", *a, A, .0008, 1)
    for s in (-1, 1): [box("hinge", x + s * (w / 2 - .035) - .012, x + s * (w / 2 - .035) + .012, y + d / 2, y + d / 2 + .004, z0 + q, z0 + q + .035, M["brushed"], .001) for q in (.07, h - .10)]
    tube("handle", bent([(x - .05, y + d / 2, z0 + .10), (x - .05, y + d / 2 + .03, z0 + .10), (x + .05, y + d / 2 + .03, z0 + .10), (x + .05, y + d / 2, z0 + .10)], .01), .004, M["brushed"])
    for r, names in enumerate(plan):
        g0 = set(bpy.data.objects); slope = .10; W = (w - .05) / len(names)
        box("tray", -w / 2 + .012, w / 2 - .012, -d / 2 + .02, d / 2 - .02, 0, .004, A, .002, 2, .02); box("tray_lip", -w / 2 + .012, w / 2 - .012, -d / 2 + .016, -d / 2 + .022, 0, .018, A, .002, 2); box("paper", -w / 2 + .02, w / 2 - .02, -d / 2 + .028, d / 2 - .03, .0044, .0050, M["paper"], .0001, 1, .006)
        for i, n in enumerate(names):
            cx = -w / 2 + .025 + W * (i + .5)
            if n == "croissant":
                for a in range(3):
                    for b in range(2):
                        for q in st.model("croissant", (cx - .175 + a * .175, -.045 + b * .12, .006), .80 + R.uniform(-.04, .04), .4 + R.uniform(-.25, .25)): pass
            elif n == "cinnamon_roll": fill([n], cx, .02, .0052, W - .02, d - .10, max(1, round(W / .105)), 2, 0)
            elif n == "danish": fill(["danish", "danish_apple", "danish_blue"], cx, .02, .0052, W - .02, d - .10, max(1, round(W / .118)), 2, 0)
            elif n == "square": fill(["square0", "square1", "square2"], cx, .02, .0052, W - .03, d - .11, max(2, round(W / .066)), 4, 0)
            else:
                m = max(2, int((W - .01) / .088))
                for a in range(m):
                    for b in range(3):
                        for e in range(R.choice((2, 3, 3))): put(n, (a + b + e) % 3, cx - (m - 1) * .044 + a * .088 + R.uniform(-.004, .004), -.075 + b * .088 + R.uniform(-.004, .004), .006 + e * .0145, R.uniform(0, 6), .96)
            zf = z0 + .02 + r * gap; spot(n, x + cx, y, zf, W, d - .04, min(gap, .12))
            if chalk:
                for q in ((-.17, .17) if W > .4 else (0,)): tag(M, n, cx + q, -d / 2 + .034, .005, .105, -.16)
            else: white(M, n, cx, -d / 2 + .012, .004, .115, -.20)
        g = grouped("tray_set", g0, (x, y, z0 + .034 + r * gap), 0); g.rotation_euler = (slope, 0, 0)


def steel_counter(M):
    """Where you order: steel top on a dark front, with the clear pastry case at one end"""
    x0, x1, y0, y1, top = A1, S1, F, F + .76, .930; box("counter", x0 + .002, x1 - .002, y0 + .03, y1, .10, top - .04, M["casepaint"], .004, 2); box("kick", x0, x1, y0 + .09, y1, 0, .10, M["rubber"], .002); box("counter_top", x0 + .013, x1 - .002, y0 - .01, y1 + .01, top - .04, top, M["brushed"], .006, 4)
    for i in range(3): w = (x1 - x0) / 3; box("counter_panel", x0 + w * i + .025, x0 + w * (i + 1) - .025, y0 + .018, y0 + .032, .17, top - .09, M["casepaint"], .004, 3)
    acrylic(M, x0 + .36, y0 + .33, top, (("croissant",), ("danish",), ("cinnamon_roll",)), .64, .40, .52, True)


def ivy(M, x0, x1, y, z):
    """Ivy trailing along the front edge of a case"""
    n = int((x1 - x0) / .02); P = [(x0 + (x1 - x0) * i / n, y + .010 * math.sin(i * .5), z + .010 * math.sin(i * .37) - .010) for i in range(n + 1)]; tube("ivy_stem", P, .0016, M["ivy_stem"], 1); pts = []
    for ang, r in ((-90, .30), (-60, .62), (-38, .55), (-8, .86), (18, .58), (48, .66), (68, .60), (90, 1.0), (112, .60), (132, .66), (162, .58), (188, .86), (218, .55), (240, .62)): a = math.radians(ang); pts.append((r * math.cos(a), r * math.sin(a) + .3))
    for i, p in enumerate(P):
        if i % 2 and R.random() < .35: continue
        s = R.uniform(.017, .034); me = bpy.data.meshes.new("ivy"); V = [(0, .3 * s, .10 * s)] + [(q[0] * s, q[1] * s, -.16 * s * (q[0] ** 2 + (q[1] - .3) ** 2)) for q in pts]; m = len(pts); me.from_pydata(V, [], [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)]); o = k.new_object(me, "ivy"); me.materials.append(M["ivy"][i % 3]); o.modifiers.new("s", "SOLIDIFY").thickness = .0004
        o.location = (p[0] + R.uniform(-.012, .012), p[1] - .004 - R.uniform(0, .010), p[2] - R.uniform(0, .012)); o.rotation_euler = (math.radians(R.uniform(62, 112)), R.uniform(-.4, .4), math.pi + R.uniform(-1.0, 1.0)) if R.random() < .8 else (R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(0, 6))
        if o.rotation_euler[0] > 1: o.rotation_euler[1] += math.pi if R.random() < .75 else 0


def deli_case(M):
    """The black case with the curved front: bagged and boxed breads, with lace, pies and ivy on top"""
    x0, x1, y0, y1, top = S1 + .01, B1, F, F + .80, 1.22; B = M["casepaint"]; box("deli_base", x0, x1, y0 + .03, y1, .06, .40, B, .010, 4); box("deli_kick", x0 + .03, x1 - .03, y0 + .09, y1 - .03, 0, .06, M["rubber"], .003); box("deli_bumper", x0, x1, y0 - .002, y0 + .036, .36, .425, M["black"], .010, 4); box("deli_deck", x0 + .02, x1 - .02, y0 + .036, y1 - .02, .40, .412, M["brushed"], .002)
    arc = [(y0 + .012, .42), (y0 + .012, .74)] + [(y0 + .012 + .26 * (1 - math.cos(a)), .74 + .37 * math.sin(a)) for a in [math.pi / 2 * i / 16 for i in range(1, 17)]]; sheet("deli_glass", arc, x0 + .022, x1 - .022, M["caseglass"])
    for x in (x0 + .010, x1 - .010):  # end panels follow the curve
        prof = [(y0 + .004, .40)] + [(p[0] - .008, p[1] + .008) for p in arc] + [(y1, 1.118), (y1, .40)]; me = bpy.data.meshes.new("deli_end"); n = len(prof); me.from_pydata([(x + s * .010, y, z) for s in (-1, 1) for y, z in prof], [], [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); o = k.new_object(me, "deli_end"); me.materials.append(B)
    box("deli_top", x0, x1, y0 + .215, y1, 1.112, top, B, .012, 5); box("deli_edge", x0 - .004, x1 + .004, y0 + .206, y0 + .222, 1.16, 1.20, M["white"], .003); back_doors(M, x0 + .02, x1 - .02, y1 - .004, .412, 1.112)
    for i in range(int((x1 - x0 - .06) / .016)): x = x0 + .03 + i * .016; box("grille", x, x + .008, y0 + .235, y0 + .31, 1.086, 1.112, M["wire_white"], .001, 1)
    box("deli_strip", x0 + .05, x1 - .05, y0 + .33, y0 + .35, 1.098, 1.110, M["coollight"], .002); lamp("deli", (x0 + x1) / 2, y0 + .33, 1.092, 1.5, 4.2, (1, .93, .84), 8); lamp("deli", (x0 + x1) / 2, y0 + .30, .735, 1.5, 2.2, (1, .93, .84), -6)
    zs = .765; box("deli_shelf", x0 + .03, x1 - .03, y0 + .27, y1 - .03, zs - .012, zs, M["brushed"], .003); box("deli_shelf_lip", x0 + .03, x1 - .03, y0 + .262, y0 + .272, zs - .022, zs + .004, M["brushed"], .002)
    W = (x1 - x0 - .10) / 9
    for i in range(9):
        x = x0 + .05 + W * (i + .5); n = ("pound1", "pound1", "pound1", "loaf0", "loaf0", "loaf0", "loaf2", "loaf2", "loaf2")[i]; put(n, i % 3, x, y0 + .27 + (.12 if n[0] == "p" else .16), zs + .001, R.uniform(-.06, .06), 1.0 if n[0] == "p" else .92)
        if i % 3 == 1: white(M, n, x, y0 + .268, zs + .004, .15); spot(n, x, y0 + .43, zs, W * 3, .30, .17)
    for i in range(3):  # little wire racks on legs
        a, b = x0 + .06 + i * (x1 - x0 - .12) / 3 + .01, x0 + .06 + (i + 1) * (x1 - x0 - .12) / 3 - .01; z = .515; rod_shelf(M, a, b, y0 + .13, y0 + .46, z, .024); [tube("leg", bent([(x, y, z - .004), (x, y - .006, .416), (x, y + .03, .416)], .008), .003, M["wire_white"]) for x in (a + .01, b - .01) for y in (y0 + .14, y0 + .43)]
        n = ("pound0", "pound2", "pound0")[i]; m = 3
        for j in range(m): put(n, j, a + (b - a) * (j + .5) / m, y0 + .285, z + .002, R.uniform(-.07, .07))
        white(M, n, (a + b) / 2, y0 + .125, z + .003, .15); spot(n, (a + b) / 2, y0 + .285, z, b - a, .28, .10)
    # on top: lace, two boxed pies, fudge and bars, a welcome board, ivy
    me = bpy.data.meshes.new("lace"); me.from_pydata([(x0 + .04, y0 + .245, top + .0012), (x1 - .04, y0 + .245, top + .0012), (x1 - .04, y0 + .66, top + .0012), (x0 + .04, y0 + .66, top + .0012)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; k.new_object(me, "lace"); me.materials.append(M["lace"])
    for i, (n, x) in enumerate((("pie2", x0 + .23), ("pie3", x0 + .56))): put(n, 0, x, y0 + .45, top + .005, R.uniform(-.4, .4), 1); white(M, n, x, y0 + .335, top + .066, .10, -1.35); spot(n, x, y0 + .45, top, .30, .30, .08)
    acrylic(M, x1 - .30, y0 + .47, top + .002, (("square",), ("square",)), .44, .34, .30); ivy(M, x0 + .03, x1 - .03, y0 + .212, top - .002)
    b = set(bpy.data.objects); box("welcome_frame", -.125, .125, 0, .012, 0, .235, M["shutter"], .004, 3); plane("welcome", 0, -.0008, .1175, .215, .1966, M["welcome"]); box("welcome_foot", -.05, .05, .0, .07, 0, .006, M["shutter"], .002); g = grouped("welcome", b, (x0 + .92, y0 + .52, top + .003), 0); g.rotation_euler = (-.14, 0, .05); spot("welcome", x0 + .92, y0 + .52, top, .25, .06, .24)


def pie_fridge(M):
    """Glass-door fridge at the end of the line, facing the shop: boxed pies, dessert cups and cannoli"""
    b = set(bpy.data.objects); W, D, H = .84, .72, 1.98; Bk = M["black"]; f = -D / 2
    for a in ((-W / 2, -W / 2 + .045, f + .05, D / 2, .12, H), (W / 2 - .045, W / 2, f + .05, D / 2, .12, H), (-W / 2, W / 2, D / 2 - .04, D / 2, .12, H), (-W / 2, W / 2, f + .05, D / 2, H - .14, H), (-W / 2, W / 2, f + .05, D / 2, .10, .24)): box("fridge_body", *a, Bk, .008, 3)
    for a in ((-W / 2 + .046, -W / 2 + .050, f + .06, D / 2 - .04, .24, H - .14), (W / 2 - .050, W / 2 - .046, f + .06, D / 2 - .04, .24, H - .14), (-W / 2 + .046, W / 2 - .046, D / 2 - .046, D / 2 - .041, .24, H - .14)): box("fridge_liner", *a, M["fridge_grey"], .001)
    box("fridge_floor", -W / 2 + .046, W / 2 - .046, f + .06, D / 2 - .04, .24, .247, M["brushed"], .001)
    for x in (-W / 2 + .054, W / 2 - .060): [box("shelf_rail", x, x + .006, y, y + .018, .26, H - .16, M["brushed"], .001) for y in (f + .12, D / 2 - .10)]
    for a in ((-W / 2, -W / 2 + .055, .12, H - .10), (W / 2 - .055, W / 2, .12, H - .10), (-W / 2 + .055, W / 2 - .055, .12, .185), (-W / 2 + .055, W / 2 - .055, H - .165, H - .10)): box("fridge_door", a[0], a[1], f, f + .045, a[2], a[3], Bk, .006, 3)
    for a in ((-W / 2 + .052, -W / 2 + .058, .18, H - .16), (W / 2 - .058, W / 2 - .052, .18, H - .16), (-W / 2 + .058, W / 2 - .058, .182, .188), (-W / 2 + .058, W / 2 - .058, H - .168, H - .162)): box("door_trim", a[0], a[1], f - .001, f + .02, a[2], a[3], M["brushed"], .001)
    box("fridge_glass", -W / 2 + .055, W / 2 - .055, f + .016, f + .022, .185, H - .165, M["caseglass"], .0005, 1); tube("fridge_handle", bent([(-W / 2 + .028, f, 1.32), (-W / 2 + .028, f - .045, 1.32), (-W / 2 + .028, f - .045, .88), (-W / 2 + .028, f, .88)], .02), .009, M["brushed"])
    for s in (-1, 1):
        box("fridge_led", s * (W / 2 - .062) - .005, s * (W / 2 - .062) + .005, f + .058, f + .070, .28, H - .20, M["coollight"], .003); l = bpy.data.lights.new("fridge", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = .05, 1.4; l.energy = 7; l.color = (.95, .97, 1); o = bpy.data.objects.new("fridge", l); o.location = (s * (W / 2 - .07), f + .09, 1.0); o.rotation_euler = (math.pi / 2, 0, s * .9); o.visible_camera = o.visible_glossy = False; bpy.context.collection.objects.link(o)
    local = {}
    for i, z in enumerate((.30, .60, .90, 1.20, 1.48)):
        rod_shelf(M, -W / 2 + .058, W / 2 - .058, f + .09, D / 2 - .06, z)
        if i < 3:
            for s in (-1, 1):
                n = f"pie{i * 2 + (s > 0)}"
                for v, (yy, lift) in enumerate(((-.115, 0), (.165, 0), (-.115, .068))): put(n, v % 2, s * .172, yy, z + .003 + lift, R.uniform(-.4, .4), .97)
                white(M, n, s * .172, -.225, z + .118, .10, -1.30); local[n] = (s * .172, -.02, z, .33, .48, .16)
        elif i == 3:
            for c in range(7):
                for r in range(4): put(f"cup{min(c // 2, 2) if c < 6 else 2}", r % 3, -.294 + c * .098, -.20 + r * .105, z + .003, R.uniform(0, 6))
            for c in range(3): local[f"cup{c}"] = (-.245 + c * .196 + (.049 if c == 2 else 0), -.04, z, .196 + (.098 if c == 2 else 0), .44, .14)
        else:
            for s in (-1, 1): zz = pan(M, s * .172, -.03, z + .003, .31, .42); fill(["cannoli"], s * .172, -.03, zz, .28, .38, 2, 5, 0); white(M, "cannoli", s * .172, -.247, z + .004, .13)
            local["cannoli"] = (0, -.03, z, .66, .44, .10)
    for c in (-1, 1): [tube("fridge_foot", [(c * .34, y, 0), (c * .34, y, .13)], .018, M["rubber"]) for y in (-.24, .24)]
    gx, gy = 2.90, F + D / 2 - .02; grouped("fridge", b, (gx, gy, 0), 0)
    for n, (x, y, z, w, d, h) in local.items(): spot(n, gx + x, gy + y, z, w, d, h)


def bread_shelf(M):
    """Dark wood and black metal shelf against the left wall: bagged loaves, cake boxes, a tin sign"""
    b = set(bpy.data.objects); W, D = 1.0, .36; x0, x1 = -W / 2, W / 2; loc = {}
    for x in (x0 + .012, x1 - .012):
        for y in (-D / 2 + .012, D / 2 - .012): box("rack_post", x - .012, x + .012, y - .012, y + .012, 0, 1.90, M["black"], .002)
        for z in (.10, 1.888): box("rack_side", x - .010, x + .010, -D / 2 + .02, D / 2 - .02, z - .010, z + .010, M["black"], .002)
    for z in (.12, .52, .92, 1.32, 1.70): box("rack", x0 + .002, x1 - .002, -D / 2 + .026, D / 2 - .026, z, z + .022, M["walnut"], .003, 2); [box("rack_rail", x0 + .02, x1 - .02, y - .008, y + .008, z - .018, z, M["black"], .002) for y in (-D / 2 + .012, D / 2 - .012)]
    for z in (.942, 1.342):
        for i in range(6): n = f"loaf{(i // 2 + (z < 1)) % 3}"; put(n, i % 2, x0 + .105 + i * .158, .0, z + .001, R.uniform(-.08, .08), .98)
        for i in range(3): n = f"loaf{(i + (z < 1)) % 3}"; white(M, n, x0 + .184 + i * .316, -D / 2 + .035, z + .001, .14); loc.setdefault(n, []).append((x0 + .184 + i * .316, z))
    for i, (x, y, r) in enumerate(((-.27, 0, .06), (.02, .0, -.05), (.30, .01, .03), (-.12, .0, .1), (.17, .0, -.1))): g0 = set(bpy.data.objects); box("cakebox", -.13, .13, -.13, .13, 0, .10, M["paper"], .002, 2, .02); grouped("cakebox", g0, (x, y, .543 + (i > 2) * .101), r)
    box("waxbox", -.35, -.10, -.10, .10, .143, .24, M["redbox"], .002); box("love", -.30, .30, -D / 2 - .004, -D / 2 - .001, 1.60, 1.86, M["white"], .001); plane("love_print", 0, -D / 2 - .0046, 1.73, .596, .26, M["love"])
    gx, gy = st.ROOM[0] + .05 + D / 2 + .01, 2.28; grouped("bread_shelf", b, (gx, gy, 0), math.pi / 2)
    for n, L in loc.items(): [spot(n, gx, gy + x, z, .32, .30, .19) for x, z in L]


def street_wall(M):
    """Inside face of the front wall: painted lining, casings, clock, mat, framed print, broom"""
    L, Rr, back = st.ROOM; y = .16; D = st.DOOR; holes = [(D[0] - .02, D[1] + .02, -1, D[3] + .02)] + [(a - .02, b + .02, c - .02, d + .02) for a, b, c, d in st.WIN]; ed = sorted({L, Rr, *[v for h in holes for v in h[:2]]})
    for a, b in zip(ed, ed[1:]):
        spans = [(0, 2.70)]
        for h in holes:
            if a >= h[0] - 1e-6 and b <= h[1] + 1e-6: spans = [p for z0, z1 in spans for p in ((z0, min(z1, h[2])), (max(z0, h[3]), z1)) if p[1] - p[0] > .02]
        for z0, z1 in spans: box("lining", a, b, .14, y, z0, z1, M["bluewall"], .0004, 1)
    for x0, x1, z0, z1 in ((D[0], D[1], .0, D[3]), (st.WIN[0][0], st.WIN[1][1], st.WIN[0][2], st.WIN[0][3])):
        for a in ((x0 - .10, x0 - .005, z0 - (.09 if z0 else 0), z1 + .095), (x1 + .005, x1 + .10, z0 - (.09 if z0 else 0), z1 + .095), (x0 - .005, x1 + .005, z1 + .004, z1 + .095)): box("casing", a[0], a[1], y - .002, y + .018, a[2], a[3], M["white"], .004, 3)
    box("casing", st.WIN[0][1] + .004, st.WIN[1][0] - .004, y - .002, y + .018, st.WIN[0][2], st.WIN[0][3] + .004, M["white"], .004, 3)
    for a, b in ((L, D[0] - .10), (D[1] + .10, Rr)): box("skirt", a, b, y, y + .016, 0, .13, M["skirt"], .004, 3)
    box("cornice", L, Rr, y, y + .05, 2.63, 2.70, M["white"], .012, 4)
    for x, s in ((L, 1), (Rr, -1)): box("side_skirt", min(x + s * .05, x + s * .066), max(x + s * .05, x + s * .066), .14, back, 0, .13, M["skirt"], .004, 3); box("side_cornice", min(x + s * .05, x + s * .10), max(x + s * .05, x + s * .10), .14, back, 2.63, 2.70, M["white"], .012, 4)
    box("mat", D[0] - .02, D[1] + .02, .24, .86, .0005, .012, M["mat"], .004, 2)
    # clock over the door
    cx, cz = (D[0] + D[1]) / 2, 2.43; q = k.lathe("clock_rim", [(.128, 0), (.150, 0), (.152, .018), (.142, .030), (.130, .026), (.128, .010)], n=96); q.rotation_euler = (-math.pi / 2, 0, 0); q.location = (cx, y, cz); q.data.materials.append(M["black"]); q = k.lathe("clock_face", [(0, .008), (.130, .008)], n=96); q.rotation_euler = (-math.pi / 2, 0, 0); q.location = (cx, y, cz); q.data.materials.append(M["clockface"])
    hand = lambda a, l, w, dy: tube("clock_hand", [(cx + math.sin(a) * .015, y + dy, cz - math.cos(a) * .015), (cx - math.sin(a) * l, y + dy, cz + math.cos(a) * l)], w, M["black"])
    hand(math.tau * 9.17 / 12, .062, .0032, .014); hand(math.tau * 10 / 60, .098, .0022, .018)
    for i in range(12): a = math.tau * i / 12; box("tick", cx - math.sin(a) * .112 - .003, cx - math.sin(a) * .112 + .003, y + .009, y + .011, cz + math.cos(a) * .112 - .007, cz + math.cos(a) * .112 + .007, M["black"], .0005, 1)
    # left wall: a framed print of the poster art, and a big plant; right of the windows another plant
    b = set(bpy.data.objects); box("print_frame", -.46, .46, 0, .025, -.36, .36, M["timber_x"], .005, 3); plane("print", 0, -.0015, 0, .80, .60, M["poster"]); grouped("print", b, (Rr - .078, 1.75, 1.62), -math.pi / 2)
    st.model("potted_plant_04", (-2.95, .72, 0), 1.5, .9); st.model("potted_plant_04", (2.95, .55, 0), 1.25, 2.4); st.model("potted_plant_02", (2.40, .32, st.WIN[1][2] + .004), .62, 1.0)
    spot("print", Rr - .08, 1.75, 1.26, .06, .92, .72); spot("clock", cx, y, 2.28, .3, .06, .3)


def build(M, made, cup):
    import json; n = sf.simple; M["tagframe"] = n("Tag wood", "#e4d2ac", .6); M["caseglass"] = k.mat_glass("Case glass", 0, .012); M["casepaint"] = n("Case paint", "#26282b", .34); M["case_dark"] = n("Case glass back", "#15181b", .12); M["deck"] = n("Dark deck", "#3c3f42", .22, .4); M["fridge_grey"] = n("Fridge lining", "#7f878d", .45); M["redbox"] = n("Wax paper box", "#c23a2c", .5); M["walnut"] = sf.raw_timber("Walnut shelf", "x", "#7a4a2a")
    M["ivy_stem"] = n("Ivy stem", "#6f8f3a", .5); M["ivy"] = [n(f"Ivy {i}", c, .38, Subsurface_Weight=.2) for i, c in enumerate(("#3f7a35", "#5a9445", "#2f6330"))]; p = lambda name, a=False, r=.8: sf.printed(name, os.path.join(st.SIGNS, name + ".png"), r, a); M["lace"] = p("lace", True); M["love"] = p("love", False, .35); M["welcome"] = p("welcome")
    lit_case(M, made, cup); steel_counter(M); deli_case(M); acrylic(M, A0 + .40, F + .40, 1.222, (("cookie3",), ("cookie2", "cookie1"), ("cookie4", "cookie0"))); pie_fridge(M); bread_shelf(M); street_wall(M)
    for x, r in ((A0 + 1.02, .1), (A0 + 1.23, -.15)): put("loaf2" if r > 0 else "loaf1", 0, x, F + .40, 1.222, r, .98)
    for i in range(2): box("cakebox", A0 + 1.42, A0 + 1.70, F + .26, F + .54, 1.222 + i * .101, 1.321 + i * .101, M["paper"], .002, 2, .02)
    s = bpy.context.scene; s["spots"] = json.dumps(SPOTS); s["protos"] = json.dumps({n: o.name for (n, v), o in sorted(_made.items(), reverse=True)} | {"muffin": cup[2].name, "cupcake0": cup[0].name, "cupcake1": cup[1].name} | {n: o.name for n, o in made.items()})
