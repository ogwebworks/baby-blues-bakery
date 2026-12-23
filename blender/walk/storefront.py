"""The street side of the shop: board walls, door, windows, walkway, roof edge, table and stools.
Metres. The wall face is y = 0, the street is towards -y, x runs right, z up.
    python storefront.py <out.blend>"""
import math, os, random, sys
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "scripts")]
import surfaces as sf
import bpy_kit as k

SIGNS = os.path.join(sf.ASSETS, "signs")
R = random.Random(11)
PAINT = "#52bdd6"

# ---- openings, as (x0, x1, z0, z1)
DOOR = (-1.72, -0.80, 0.05, 2.10)
WIN = [(0.42, 1.52, 0.93, 2.06), (1.66, 2.76, 0.93, 2.06)]
LEFT, RIGHT, SOFFIT, EAVE = -6.6, 7.8, 2.72, -1.95


AZ, EL = math.radians(-34), math.radians(25)
SUN = Vector((math.sin(AZ) * math.cos(EL), -math.cos(AZ) * math.cos(EL), math.sin(EL)))


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.003, seg=2, warp=0.0):
    a, b, c = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(sx * a, sy * b, sz * c) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = k.new_object(me, name); k.add_bevel(o, bevel, seg)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    if warp:
        o.rotation_euler = (R.uniform(-warp, warp), R.uniform(-warp, warp) * .4, R.uniform(-warp, warp))
        o.location.y += R.uniform(-warp, warp) * .3
    o.data.materials.clear(); o.data.materials.append(mat)
    return o


def plane(name, cx, y, cz, w, h, mat, tilt=0.0):
    """An upright sheet facing the street, with its picture the right way round"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = c
    o = k.new_object(me, name); o.location = (cx, y, cz); o.rotation_euler = (tilt, 0, 0); me.materials.append(mat)
    return o


def tube(name, pts, r, mat, smooth=0, closed=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 5; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if smooth else "POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    sp.use_cyclic_u = closed
    if smooth: sp.order_u = smooth; sp.use_endpoint_u = True
    cu.resolution_u = 12
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); cu.materials.append(mat)
    return o


def bent(corners, rad, n=7):
    """Rounds the corners of a polyline, like bent steel tube"""
    v = [Vector(c) for c in corners]; out = [v[0]]
    for a, b, c in zip(v, v[1:], v[2:]):
        p, q = b + (a - b).normalized() * rad, b + (c - b).normalized() * rad
        out += [(p * (1 - t) + b * t) * (1 - t) + (b * (1 - t) + q * t) * t for t in (i / n for i in range(n + 1))]
    return [tuple(x) for x in out + [v[-1]]]


def street_sky(path):
    """The garden sky with its thatched hut and pool covered by the fence and trees from the other side"""
    import numpy as np; src = bpy.data.images.load(path); w, h = src.size; a = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1].copy(); q = w / 4096
    n, x0, s0, r0, r1 = int(850 * q), int(3470 * q), int(1020 * q), int(560 * q), int(1500 * q); cols = (x0 + np.arange(n)) % w; new = a[r0:r1, s0:s0 + n][:, ::-1].copy(); old = a[r0:r1][:, cols]
    k = int(50 * q); gain = old[:k, :, :3].mean((0, 1)) / new[:k, :, :3].mean((0, 1)); new[..., :3] *= gain; f = lambda i, m, e: np.clip(np.minimum(i, m - 1 - i) / e, 0, 1)
    m = f(np.arange(n), n, 36 * q)[None] * np.clip(np.arange(r1 - r0) / (90 * q), 0, 1)[:, None]; m = (m * m * (3 - 2 * m))[..., None]; a[r0:r1][:, cols] = 0; block = old * (1 - m) + new * m
    for i, c in enumerate(cols): a[r0:r1, c] = block[:, i]
    im = bpy.data.images.new("street_sky", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = src.colorspace_settings.name; im.pixels.foreach_set(a[::-1].ravel()); im.update(); im.file_format = "HDR"; im.pack(); return im


def model(folder, loc, scale=1.0, rot=0.0, pick=None):
    """Places a scanned model with its base on loc. `pick` keeps one variant out of a set."""
    before = set(bpy.data.objects)
    d = os.path.join(sf.POLY, folder)
    bpy.ops.import_scene.gltf(filepath=os.path.join(d, next(f for f in os.listdir(d) if f.endswith(".gltf"))))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    if pick is not None:
        keep = sorted(roots, key=lambda o: o.name)[pick]
        for o in [o for o in new if o is not keep and keep not in ([o.parent] if o.parent else [])]: bpy.data.objects.remove(o)
        roots = [keep]; keep.location = (0, 0, 0)
    bpy.context.view_layer.update()
    m = Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Scale(scale, 4)
    for o in roots: o.matrix_world = m @ o.matrix_world
    return roots


# ------------------------------------------------------------------ walls
def walls(M):
    paint, flat = M["paint"], M["trim"]
    holes = [(DOOR[0] - 0.146, DOOR[1] + 0.146, -1, DOOR[3] + 0.17)] + [(a - 0.1, b + 0.1, c - 0.1, d + 0.1) for a, b, c, d in WIN]
    x = LEFT
    while x < RIGHT:  # vertical boards of uneven width, each cut round the openings
        w = R.choice((0.088, 0.11, 0.135, 0.15)); x1 = min(x + w, RIGHT)
        for h in holes:  # finish a board exactly at each opening
            for e in h[:2]:
                if x + 0.02 < e < x1 + 0.03: x1 = e
        cuts = [(0.2, SOFFIT)]
        for a, b, c, d in holes:
            if x1 > a + 1e-6 and x < b - 1e-6:
                cuts = [p for z0, z1 in cuts for p in ((z0, min(z1, c)), (max(z0, d), z1)) if p[1] - p[0] > 0.02]
        for z0, z1 in cuts: box("board", x + 0.0025, x1 - 0.0025, 0, 0.022, z0, z1, paint, 0.0035, 2, 0.0016)
        x = x1
    # one sheet behind the joints so no light leaks, split round the openings
    ed = sorted({LEFT, RIGHT, *[v for h in holes for v in h[:2]]})
    for a, b in zip(ed, ed[1:]):
        spans = [(0, SOFFIT)]
        for h in holes:
            if a >= h[0] - 1e-6 and b <= h[1] + 1e-6: spans = [p for z0, z1 in spans for p in ((z0, min(z1, h[2])), (max(z0, h[3]), z1)) if p[1] - p[0] > 0.02]
        for z0, z1 in spans: box("sheathing", a, b, 0.022, 0.14, z0, z1, M["dark"], 0.0005, 1)
    for a, b in ((LEFT, DOOR[0] - 0.146), (DOOR[1] + 0.146, RIGHT)):
        box("skirting", a, b, -0.022, 0.0, 0.015, 0.215, M["trim_x"], 0.004, 3)
        box("frieze", a, b, -0.02, 0.0, SOFFIT - 0.13, SOFFIT, M["trim_x"], 0.004, 3)
    box("frieze_door", DOOR[0] - 0.146, DOOR[1] + 0.146, -0.02, 0.0, SOFFIT - 0.13, SOFFIT, M["trim_x"], 0.004)
    for x in (DOOR[0] - 0.5, DOOR[1] + 0.24): box("batten", x, x + 0.14, -0.02, 0, 0.215, SOFFIT - 0.13, flat, 0.004, 3)
    for x in [LEFT + 0.6 + i * 0.41 for i in range(36)]:  # nail heads along the skirting
        if DOOR[0] - 0.2 < x < DOOR[1] + 0.2 or x > RIGHT: continue
        for z in (0.06, 0.17):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0045, segments=10, ring_count=6, location=(x + R.uniform(-.02, .02), -0.0215, z)); o = bpy.context.active_object; o.scale.y = 0.35; o.data.materials.append(M["nail"])


def windows(M):
    a, b, c, d = WIN[0][0], WIN[1][1], WIN[0][2], WIN[0][3]
    t = 0.1
    box("win_head", a - t, b + t, -0.03, 0.02, d, d + t, M["trim_x"], 0.004, 3); box("win_apron", a - t, b + t, -0.03, 0.02, c - t, c, M["trim_x"], 0.004, 3)
    box("sill", a - t - 0.02, b + t + 0.02, -0.065, 0.02, c - 0.028, c + 0.006, M["trim_x"], 0.006, 3)
    for x0, x1 in ((a - t, a), (WIN[0][1], WIN[1][0]), (b, b + t)): box("win_stile", x0, x1, -0.0295, 0.02, c, d, M["trim"], 0.004, 3)
    for x0, x1, z0, z1 in WIN:
        for p in ((x0, x0 + 0.018, z0, z1), (x1 - 0.018, x1, z0, z1), (x0, x1, z0, z0 + 0.018), (x0, x1, z1 - 0.018, z1)): box("sash", p[0], p[1], 0.02, 0.06, p[2], p[3], M["bronze"], 0.002)
        g = box("window_glass", x0 + 0.01, x1 - 0.01, 0.036, 0.042, z0 + 0.01, z1 - 0.01, M["glass"], 0.0005, 1)
        g.rotation_euler = (0.0016, 0, R.uniform(-.002, .002))
        for q in ((x0, x0 + 0.02), (x1 - 0.02, x1)): box("reveal", q[0] - 0.002, q[1], 0.06, 0.16, z0, z1, M["white"], 0.002)
        box("inner_sill", x0 - 0.03, x1 + 0.03, 0.06, 0.52, z0 - 0.03, z0 + 0.004, M["white"], 0.005, 3)
    plane("poster", 0.97, 0.048, 1.56, 0.80, 0.60, M["poster"]); box("poster_back", .57, 1.37, .0484, .0490, 1.26, 1.86, M["paper"], .0001, 1)  # plain paper from inside
    for sx in (-1, 1):
        for sz in (-1, 1): box("tape", 0.97 + sx * .385 - .02, 0.97 + sx * .385 + .02, 0.0445, 0.0452, 1.56 + sz * .29 - .012, 1.56 + sz * .29 + .012, M["tape"], 0.0002, 1)
    # neon: glass tube lettering on a clear panel, hung by two wires
    font = bpy.data.fonts.load(os.path.join(sf.ASSETS, "Caveat-Bold.ttf"))
    for txt, size, x, z, m in (("Open", 0.40, 2.21, 1.56, M["neon_pink"]),):
        cu = bpy.data.curves.new("neon", "FONT"); cu.body = txt; cu.font = font; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.fill_mode = "NONE"; cu.bevel_depth = 0.0042; cu.bevel_resolution = 4; cu.resolution_u = 8
        o = bpy.data.objects.new("neon", cu); bpy.context.collection.objects.link(o); o.location = (x, 0.115, z); o.rotation_euler = (math.pi / 2, 0, 0); cu.materials.append(m)
    loop = [(2.21 + 0.40 * math.cos(t) * (1 - .05 * math.cos(4 * t)), 0.12, 1.55 + 0.235 * math.sin(t) * (1 - .05 * math.cos(4 * t))) for t in (i / 48 * math.tau for i in range(48))]
    tube("neon_ring", loop, 0.0045, M["neon_blue"], 4, True)
    for sx in (-.25, .25): tube("neon_wire", [(2.21 + sx, 0.12, 1.77), (2.21 + sx, 0.12, 2.06)], 0.0012, M["black"])
    # fairy lights stapled round the frame, sagging a little between staples
    pts = []; step = 0.085; per = [(a - .07, d + .07), (b + .07, d + .07), (b + .07, c - .07), (a - .07, c - .07), (a - .07, d + .07)]
    for (x0, z0), (x1, z1) in zip(per, per[1:]):
        n = max(2, round(math.hypot(x1 - x0, z1 - z0) / step))
        for i in range(n):
            f = i / n; pts.append((x0 + (x1 - x0) * f + R.uniform(-.004, .004), -0.036 - R.uniform(0, .004), z0 + (z1 - z0) * f + R.uniform(-.006, .004)))
    tube("fairy_wire", pts, 0.0016, M["wire"], 3, True)
    for i, p in enumerate(pts):
        q = k.lathe(f"bulb{i}", [(0, 0), (0.0032, 0.001), (0.0036, 0.006), (0.0024, 0.013), (0, 0.0165)], n=10); q.location = p
        q.rotation_euler = (math.radians(R.uniform(50, 130)), 0, R.uniform(-.8, .8)); q.data.materials.append(M["bulb"])


def shop_bell(M):
    """A brass bell on a sprung strap over the door; the top of the door knocks it on the way past"""
    x, y = DOOR[1] - .26, -.135; cu = tube("bell_spring", bent([(x, -.056, 2.235), (x, -.075, 2.30), (x, -.12, 2.325), (x, y, 2.30), (x, y, 2.235)], .03), .0035, M["brass"])
    for z in (2.185, 2.235): box("bell_plate", x - .014, x + .014, -.060, -.054, z - .022, z + .022, M["brass"], .002)
    g = bpy.data.objects.new("BELL", None); bpy.context.collection.objects.link(g); g.location = (x, y, 2.235)
    b = k.lathe("bell", [(0, -.012), (.009, -.013), (.017, -.020), (.0215, -.034), (.0235, -.055), (.029, -.070), (.037, -.080), (.0385, -.084), (.0365, -.085), (.027, -.072), (.0215, -.055), (.019, -.034), (.012, -.021), (0, -.018)], n=96); b.data.materials.append(M["brass"]); b.parent = g
    c = bpy.data.objects.new("CLAPPER", None); bpy.context.collection.objects.link(c); c.parent = g; c.location = (0, 0, -.02)
    for o in (tube("clap_rod", [(0, 0, 0), (0, 0, -.055)], .0016, M["steel"]), k.bead_mesh("clap", .0085, 1)): o.parent = c
    c.children[-1].location = (0, 0, -.060); bpy.data.objects["clap"].data.materials.append(M["steel"])
    q = tube("bell_loop", [(.006 * math.cos(a), 0, -.006 + .007 * math.sin(a)) for a in (i / 16 * math.tau for i in range(16))], .0017, M["brass"], 4, True); q.parent = g


def door(M):
    x0, x1, z0, z1 = DOOR; t = 0.15
    for a, b in ((x0 - t, x0 - .006), (x1 + .006, x1 + t)):
        box("jamb", a, b, -0.05, 0.12, 0.0, z1 + 0.012, M["timber"], 0.006, 3, 0.002)
        box("jamb_in", a + (.10 if a < x0 - .1 else 0), b - (0 if a < x0 - .1 else .10), -0.03, 0.14, 0.0, z1 + .01, M["timber"], 0.004)
    box("lintel", x0 - t - .015, x1 + t + .01, -0.054, 0.12, z1 + 0.012, z1 + t + .015, M["timber_x"], 0.006, 3, 0.002)
    box("threshold", x0 - .01, x1 + .01, -0.09, 0.13, 0.0, 0.035, M["timber_x"], 0.006, 3)
    box("saddle", x0, x1, -0.02, 0.10, 0.035, 0.05, M["steel"], 0.004, 3)
    parts = []; y0, y1 = 0.012, 0.056; gx0, gx1, gz0, gz1 = x0 + .19, x1 - .19, z0 + .27, z1 - .2
    for p in ((x0 + .004, gx0, z0, z1 - .004), (gx1, x1 - .004, z0, z1 - .004), (gx0, gx1, z0, gz0), (gx0, gx1, gz1, z1 - .004)): parts.append(box("door_leaf", p[0], p[1], y0, y1, p[2], p[3], M["door"], 0.0012, 2))
    for i, (g, y) in enumerate(((.034, .0), (.018, -.009))):  # stepped moulding round the glass
        for p in ((gx0 - g, gx0 + .012, gz0 - g, gz1 + g), (gx1 - .012, gx1 + g, gz0 - g, gz1 + g), (gx0 + .012, gx1 - .012, gz0 - g, gz0 + .012), (gx0 + .012, gx1 - .012, gz1 - .012, gz1 + g)):
            parts.append(box("door_mould", p[0], p[1], y - .002, y + .02, p[2], p[3], M["door"], 0.004, 4))
    parts.append(box("door_glass", gx0, gx1, .02, .025, gz0, gz1, M["glass"], .0004, 1))
    n = 58
    for i in range(n):  # blinds between the panes, open, a few slats out of line
        z = gz0 + .02 + (gz1 - gz0 - .05) * i / n
        s = box("slat", gx0 + .008, gx1 - .008, .0335, .0465, z, z + .0007, M["white"], .0002, 1); s.rotation_euler = (math.radians(24 + R.uniform(-3, 3)), R.uniform(-.0015, .0015), 0); parts.append(s)
    parts.append(plane("comein", (gx0 + gx1) / 2, .0185, gz1 - .33, .36, .195, M["comein"])); parts.append(plane("pull", x1 - .095, .0105, 1.28, .105, .0525, M["pull"]))
    hx = x1 - .075  # lever, rose and deadbolt
    for z, r in ((1.0, .031), (1.145, .029)):
        q = k.lathe("rose", [(0, 0), (r, 0), (r, .004), (r * .86, .011), (r * .4, .013), (0, .013)], n=48); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (hx, y0, z); q.data.materials.append(M["steel"]); parts.append(q)
    lever = bpy.data.objects.new("LEVER", None); bpy.context.collection.objects.link(lever); lever.location = (hx, y0, 1.0); parts.append(lever)
    for s in (1, -1):
        yy = y0 if s > 0 else y1; q = tube("lever", bent([(0, yy - y0, 0), (0, yy - y0 - .052 * s, 0), (-.115, yy - y0 - .056 * s, -.004)], .014), .0085, M["steel"]); q.parent = lever
    q = k.lathe("key", [(0, 0), (.0125, 0), (.0125, .004), (0, .005)], n=32); q.rotation_euler = (math.pi / 2, 0, 0); q.location = (hx, y0 - .013, 1.145); q.data.materials.append(M["brass"]); parts.append(q)
    for z in (.32, 1.08, 1.84): tube("hinge", [(x0 + .002, .004, z - .045), (x0 + .002, .004, z + .045)], .0065, M["steel"])
    pivot = bpy.data.objects.new("DOOR_PIVOT", None); bpy.context.collection.objects.link(pivot); pivot.location = (x0, .012, 0)
    bpy.context.view_layer.update()
    for p in parts: p.parent = pivot; p.matrix_parent_inverse = pivot.matrix_world.inverted()


# ------------------------------------------------------------------ roof, ground, props
def overhang(M):
    box("soffit", LEFT, RIGHT, EAVE + .02, .02, SOFFIT, SOFFIT + .02, M["soffit"], .002)
    for x in (-2.35, .08, 2.5, 4.9): box("soffit_batten", x, x + .045, EAVE + .03, -.02, SOFFIT - .008, SOFFIT + .003, M["soffit"], .002)
    box("fascia", LEFT, RIGHT, EAVE - .02, EAVE + .02, SOFFIT - .035, SOFFIT + .1, M["white"], .004, 3)
    box("drip", LEFT, RIGHT, EAVE - .055, EAVE - .015, SOFFIT + .055, SOFFIT + .2, M["bronze"], .008, 3)
    tube("conduit", [(LEFT, -.30, SOFFIT - .016), (RIGHT, -.30, SOFFIT - .016)], .0115, M["soffit"])
    for i in range(11): box("strap", LEFT + .5 + i * 1.23, LEFT + .53 + i * 1.23, -.335, -.265, SOFFIT - .032, SOFFIT - .001, M["soffit"], .004)
    ang = math.radians(20); w, h = .305, .145  # shingles, laid one by one
    for row in range(26):
        x = LEFT - R.random() * w; y = EAVE - .075 + row * h * math.cos(ang); z = SOFFIT + .205 + row * h * math.sin(ang)
        while x < RIGHT:
            ww = w * R.uniform(.55, 1.05); s = box("shingle", x + .003, x + ww - .003, y, y + .2, z, z + R.uniform(.006, .012), M["shingle"], .0025, 1)
            s.rotation_euler = (ang + R.uniform(-.012, .012) - .03, R.uniform(-.004, .004), 0); x += ww
    for x in (-3.0, 3.35):  # caged porch lamps
        q = k.lathe("lamp_base", [(0, 0), (.062, 0), (.058, .03), (.04, .045), (0, .045)], n=40); q.rotation_euler = (math.pi, 0, 0); q.location = (x, -.95, SOFFIT); q.data.materials.append(M["bronze"])
        q = k.lathe("lamp_glass", [(0, -.17), (.03, -.165), (.047, -.13), (.05, -.07), (.044, -.045)], n=40); q.location = (x, -.95, SOFFIT); q.data.materials.append(M["lampglass"])
        l = bpy.data.lights.new("porch", "POINT"); l.energy = 9; l.color = (1, .78, .52); l.shadow_soft_size = .05; o = bpy.data.objects.new("porch", l); o.location = (x, -.95, SOFFIT - .24); bpy.context.collection.objects.link(o)


def ground(M):
    x = LEFT - 3; i = 0
    while x < RIGHT + 3:
        w = 1.52; box("slab", x + .004, x + w - .004, EAVE - .02, .02, -.12, R.uniform(-.004, .003), M["walk"], .009, 3, .0012); x += w; i += 1
    box("joint_fill", LEFT - 3, RIGHT + 3, EAVE + .04, .1, -.2, -.014, M["dirt"], .001, 1)
    me = bpy.data.meshes.new("lot"); nx, ny = 90, 60; V = []
    from mathutils import noise
    for j in range(ny + 1):
        for i in range(nx + 1):
            xx = -13 + 28 * i / nx; yy = EAVE - .02 - 11 * j / ny
            V.append((xx, yy, -.055 + noise.noise(Vector((xx * .5, yy * .5, 0))) * .018 - .012 * min(1, j / 6)))
    me.from_pydata(V, [], [(j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1) for j in range(ny) for i in range(nx)])
    o = k.new_object(me, "lot"); me.materials.append(M["lot"]); [setattr(f, "use_smooth", True) for f in me.polygons]
    for i in range(1500):  # loose chippings along the edge of the walk
        x = R.uniform(-4, 6); y = EAVE - .03 - abs(R.gauss(0, .16)); r = R.uniform(.002, .008)
        bpy_ico(r, (x, y, -.052 + r * .4), M["chip"])
    bpy.ops.object.select_all(action="DESELECT")


_ico = []
def bpy_ico(r, loc, mat):
    if not _ico:
        for s in range(5):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); o = bpy.context.active_object
            for v in o.data.vertices: v.co *= R.uniform(.7, 1.1)
            _ico.append(o.data); bpy.data.objects.remove(o)
    o = bpy.data.objects.new("chip", R.choice(_ico)); bpy.context.collection.objects.link(o); o.location = loc; o.scale = (r, r * R.uniform(.6, 1.2), r * R.uniform(.4, .8)); o.rotation_euler = (R.random() * 6, R.random() * 6, R.random() * 6)
    if not o.data.materials: o.data.materials.append(mat)


def stool(M, x, y, rot):
    g = bpy.data.objects.new("stool", None); bpy.context.collection.objects.link(g); P = []
    s = k.lathe("seat", [(0, .585), (.12, .585), (.148, .59), (.158, .604), (.156, .62), (.142, .632), (.08, .636), (0, .634)], n=72, jitter=.0006); s.data.materials.append(M["vinyl"]); P.append(s)
    P.append(tube("seat_band", [(.155 * math.cos(a), .155 * math.sin(a), .598) for a in (i / 40 * math.tau for i in range(40))], .004, M["black"], 4, True))
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(tube("leg", bent([(sx * .09, sy * .095, .588), (sx * .105, sy * .105, .52), (-sx * .175 if 0 else sx * .185, sy * .15, .012)], .05), .0095, M["black"])); 
        for z, f in ((.2, .162), (.37, .13)): P.append(tube("rung", [(sx * (.185 - .08 * z / .52), -f + .012, z), (sx * (.185 - .08 * z / .52), f - .012, z)], .006, M["black"]))
    for sy in (-1, 1): P.append(tube("rung", [(-.165, sy * .135, .14), (.165, sy * .135, .14)], .006, M["black"]))
    for sx in (-1, 1):
        for sy in (-1, 1): q = k.lathe("foot", [(0, 0), (.0135, 0), (.0135, .028), (.0105, .034), (0, .034)], n=20); q.location = (sx * .186, sy * .1505, 0); q.data.materials.append(M["rubber"]); P.append(q)
    for p in P: p.parent = g
    g.location = (x, y, 0); g.rotation_euler = (0, 0, rot)


def table(M, x, y, rot):
    g = bpy.data.objects.new("table", None); bpy.context.collection.objects.link(g); P = []
    t = k.prism_from_points(k.rounded_rect_points(.78, .5, .055, 96), .026, "table_top"); k.add_bevel(t, .008, 4); t.location.z = .70; t.data.materials.append(M["tabletop"]); P.append(t)
    for sy in (-1, 1):
        for sx in (-1, 1): P.append(tube("tleg", bent([(sx * .30, sy * (.17 if sx > 0 else .145), .698), (sx * .25, sy * (.17 if sx > 0 else .145), .66), (-sx * .31, sy * (.17 if sx > 0 else .145), .012)], .03), .0095, M["black"]))
    for sx, f in ((1, .17), (-1, .145)):
        P.append(tube("tbar", [(-sx * .305, -f, .02), (-sx * .305, f, .02)], .0095, M["black"])); P.append(tube("tbar", [(sx * .30, -f, .694), (sx * .30, f, .694)], .0085, M["black"]))
    for sy in (-1, 1): P.append(tube("rivet", [(0.0, sy * .135, .36), (0.0, sy * .182, .36)], .006, M["steel"]))
    for p in P: p.parent = g
    g.location = (x, y, 0); g.rotation_euler = (0, 0, rot)


def props(M):
    table(M, 1.42, -.72, math.radians(6)); stool(M, .62, -.70, .3); stool(M, 2.22, -.78, -.5)
    # a coffee and a cream puff left on the table
    cup = k.lathe("mug", [(0, .002), (.028, 0), (.034, .006), (.039, .05), (.041, .088), (.0385, .088), (.036, .05), (.031, .012), (0, .010)], n=64); cup.location = (1.30, -.78, .726); cup.data.materials.append(M["china"])
    q = k.lathe("coffee", [(0, .078), (.0375, .078)], n=48); q.location = cup.location; q.data.materials.append(M["coffee"])
    tube("mug_handle", [(1.30 - .037, -.78, .726 + .072), (1.30 - .062, -.782, .726 + .07), (1.30 - .066, -.782, .726 + .042), (1.30 - .036, -.78, .726 + .022)], .0045, M["china"], 4)
    q = k.lathe("saucer", [(0, .003), (.03, .0), (.05, .004), (.078, .013), (.079, .0155), (.05, .008), (0, .0065)], n=72); q.location = (1.55, -.70, .726); q.data.materials.append(M["china"])
    for r in model("croissant", (1.55, -.70, .734), 1.0, .5): pass
    chalkboard(M, -2.75, -1.0, math.radians(14))
    model("potted_plant_04", (-.47, -.27, 0), 1.0, .4); model("potted_plant_02", (3.18, -.42, 0), 1.0, 2.0)
    model("security_camera_01", (-.35, -.05, SOFFIT - .1), 1.0, math.pi)
    b = box("order_card", -.36, -.13, -.0235, -.0205, 1.30, 1.64, M["white"], .001); plane("order_print", -.245, -.0242, 1.47, .222, .325, M["order"])
    # weeds in the joints, along the wall and at the edge of the walk
    n = 9; before = set(bpy.data.objects); model("grass_medium_01", (0, 0, 0)); kinds = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    spots = [(R.uniform(LEFT, RIGHT), EAVE - .05 - abs(R.gauss(0, .05)), -.05, R.uniform(.25, .7)) for _ in range(150)]
    spots += [(R.choice([LEFT - 3 + 1.52 * i for i in range(14)]) + R.uniform(-.008, .008), R.uniform(EAVE, -.1), -.012, R.uniform(.10, .3)) for _ in range(46)]
    spots += [(x, -.03, -.012, R.uniform(.12, .35)) for x in (R.uniform(LEFT, RIGHT) for _ in range(40)) if not DOOR[0] - .3 < x < DOOR[1] + .3]
    for x, y, z, sc in spots:
        a = R.choice(kinds); o = bpy.data.objects.new("weed", a.data); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (sc,) * 3; o.rotation_euler = (0, 0, R.random() * 6.3)
    for o in kinds: o.hide_render = True
    tree_shade(M)


def chalkboard(M, x, y, rot, scale=.82):
    before = set(bpy.data.objects); roots = model("standing_chalkboard_01", (x, y, 0), scale, rot)
    bpy.context.view_layer.update()
    mesh = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    dg = bpy.context.evaluated_depsgraph_get(); front = Matrix.Rotation(rot, 3, "Z") @ Vector((0, -1, 0)); side = Matrix.Rotation(rot, 3, "Z") @ Vector((1, 0, 0)); top = max((o.matrix_world @ Vector(c)).z for o in mesh for c in o.bound_box)
    hit = lambda u, z: bpy.context.scene.ray_cast(dg, Vector((x, y, z)) + side * u + front * 1.2, -front)[1]
    a, b, c = hit(-.12, top * .4), hit(.12, top * .4), hit(0, top * .72)  # lie the lettering on the slate, whatever its lean
    rx = (b - a).normalized(); up = (c - (a + b) / 2).normalized(); nn = rx.cross(up)
    h = top * .63; o = plane("chalk", 0, 0, 0, h * 900 / 1400, h, M["chalk"])
    o.matrix_world = Matrix.Translation((a + b) / 2 + up * (top * .115) + nn * .002) @ Matrix((rx, -nn, up)).transposed().to_4x4()


def tree_shade(M):
    """Leaves of a tree across the street, out of shot: only its broken shadow reaches the wall."""
    V, F = [], []
    for cx, cz, rr, cnt in ((-3.4, 2.1, 1.5, 900), (-1.9, 3.0, 1.1, 420), (5.6, 2.2, 1.3, 620), (4.6, 3.1, .9, 260)):
        for _ in range(cnt):
            p = Vector((R.gauss(0, .45), R.gauss(0, .45), R.gauss(0, .38))) * rr + Vector((cx, 0, cz)) + SUN * 9
            a, b = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(), Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized()
            i = len(V); V += [p - a * .09, p + b * .035, p + a * .09, p - b * .035]; F.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new("shade"); me.from_pydata([tuple(v) for v in V], [], F); o = k.new_object(me, "shade"); me.materials.append(M["leaf"])
    o.visible_camera = False; o.visible_glossy = False


def copy_tree(o, loc, rot=0.0, s=1.0):
    """Another of the same cake, sharing its mesh"""
    def dup(q, parent):
        n = q.copy(); bpy.context.collection.objects.link(n); n.parent = parent
        for c in q.children: dup(c, n)
        return n
    n = dup(o, None); n.location = loc; n.rotation_euler = (0, 0, rot); n.scale = (s,) * 3
    return n


def cakestand(M, x, y, z, r=.15, h=.11):
    st = k.lathe("cakestand", [(0, 0), (.070, 0), (.073, .005), (.066, .012), (.034, .020), (.017, .038), (.0145, h * .55), (.018, h * .72), (.036, h - .022), (r * .75, h - .012), (r - .004, h - .010), (r, h - .004), (r - .002, h + .001), (r - .010, h - .003), (0, h - .003)], n=144)
    st.location = (x, y, z); st.data.materials.append(M["china"]); return z + h - .003


def interior(M):
    """The shop: checkered floor, pale blue walls, the cake counter facing the door, boards and bread behind."""
    import cakes
    L, Rr, back = -3.4, 4.6, 4.7
    box("in_floor", L, Rr, .14, back, -.05, .0, M["check"], .001, 1); box("in_back", L, Rr, back, back + .1, 0, 2.75, M["bluewall"], .001, 1); box("in_ceil", L, Rr, .14, back, 2.70, 2.75, M["white"], .001, 1)
    for x in (L, Rr): box("in_side", x - .05, x + .05, .14, back + .1, 0, 2.75, M["bluewall"], .001, 1)
    box("in_skirt", L, Rr, back - .018, back, 0, .13, M["white"], .004, 3); box("in_cornice", L, Rr, back - .05, back, 2.63, 2.70, M["white"], .012, 4); box("in_rail", L, Rr, back - .025, back, 1.02, 1.07, M["white"], .006, 3)
    x = L
    while x < Rr: box("in_bead", x + .002, x + .088, back - .010, back, .13, 1.02, M["cream"], .004, 2); x += .09
    # cake counter: beadboard front, stainless top with a folded edge
    c0, c1, y0, y1 = -2.45, 1.75, 2.75, 3.42; box("counter", c0 + .03, c1 - .03, y0 + .035, y1, .10, .86, M["cream"], .003, 1); box("kick", c0 + .06, c1 - .06, y0 + .09, y1, 0, .10, M["black"], .002, 1)
    x = c0 + .03
    while x < c1 - .05: w = min(.092, c1 - .03 - x); box("counter_board", x + .0015, x + w - .0015, y0 + .022, y0 + .036, .20, .80, M["counter"], .004, 2); x += .092
    for z0, z1 in ((.10, .20), (.80, .862)): box("counter_rail", c0 + .02, c1 - .02, y0 + .012, y0 + .036, z0, z1, M["counter_x"], .004, 3)
    for x in (c0 + .02, (c0 + c1) / 2 - .05, c1 - .12): box("counter_stile", x, x + .10, y0 + .010, y0 + .036, .20, .80, M["counter"], .004, 3)
    top = .902; box("counter_top", c0, c1, y0 - .015, y1 + .01, .862, top, M["brushed"], .006, 4)
    made = {n: f() for n, f in cakes.CAKES.items()}
    for g in made.values(): g.location = (0, 0, -30)
    def put(n, x, y, z, stand=None, rot=0.0, s=1.0):
        if stand: z = cakestand(M, x, y, z, *stand)
        copy_tree(made[n], (x, y, z), rot + ((-math.pi / 2 - .3) if n == "drip_slice" else 0), s)
    put("ruffled_chocolate", -2.05, 3.05, top, (.145, .10)); put("rose_tiers", -1.55, 3.10, top, None, .10); put("drip_slice", -1.08, 3.02, top, (.145, .13)); put("berry_heart", -.62, 3.00, top + .0, None, -.05)
    put("teal_garden", -.18, 3.07, top, (.15, .14), .1); put("moon", .30, 3.0, top); cup = [cakes.cupcake(i, i) for i in range(3)]
    for g in cup: g.location = (0, 0, -30)
    for px, kinds in ((.77, (0, 1)),):  # sheet pans lined with paper
        box("pan", px - .22, px + .22, 2.86, 3.24, top, top + .003, M["brushed"], .001); [box("pan_rim", a, b, c, d, top, top + .022, M["brushed"], .002) for a, b, c, d in ((px - .22, px + .22, 2.857, 2.861), (px - .22, px + .22, 3.239, 3.243), (px - .223, px - .219, 2.857, 3.243), (px + .219, px + .223, 2.857, 3.243))]
        box("paper", px - .205, px + .205, 2.872, 3.228, top + .003, top + .0036, M["paper"], .0001, 1, .004)
        for i in range(4):
            for j in range(4): copy_tree(cup[kinds[(i // 2) % 2]], (px - .155 + i * .103 + R.uniform(-.006, .006), 2.905 + j * .092 + R.uniform(-.005, .005), top + .0036), R.uniform(0, 6), R.uniform(.96, 1.04))
    # window display
    sill = WIN[0][2] + .004
    for n, x, rot in (("moon", .64, .2), ("teal_garden", 1.24, 0), ("berry_heart", 1.98, 0), ("ruffled_chocolate", 2.50, 0)): put(n, x, .30, sill, (.13, .075), rot, .92)
    # back wall: shutters, menu boards, shelf of boxes, bread rack
    def shutter(x0, x1, z0, z1):
        for a, b, c, d in ((x0, x0 + .05, z0, z1), (x1 - .05, x1, z0, z1), (x0 + .05, x1 - .05, z0 + .001, z0 + .06), (x0 + .05, x1 - .05, z1 - .06, z1 - .001), (x0 + .05, x1 - .05, (z0 + z1) / 2 - .025, (z0 + z1) / 2 + .025)): box("shutter", a, b, back - .045, back - .012, c, d, M["shutter"], .004, 2)
        z = z0 + .075
        while z < z1 - .07:
            if abs(z - (z0 + z1) / 2) > .035: q = box("louvre", x0 + .048, x1 - .048, back - .046, back - .012, z, z + .006, M["shutter_x"], .002, 2); q.rotation_euler = (math.radians(38), 0, 0)
            z += .032
    for x in (-2.75, -1.15, .45): shutter(x - .42, x - .01, 1.22, 2.35); shutter(x + .01, x + .42, 1.22, 2.35)
    for x, art in ((-1.95, "chalk"), (-.35, "chalk_cakes"), (1.32, "chalk_pies")):
        w, h = .56, .87; box("board_frame", x - w / 2 - .045, x + w / 2 + .045, back - .05, back, 1.78 - h / 2 - .045, 1.78 + h / 2 + .045, M["timber"], .006); box("board_slate", x - w / 2, x + w / 2, back - .055, back - .02, 1.78 - h / 2, 1.78 + h / 2, M["slate"], .002); plane("board_chalk", x, back - .0565, 1.78, w * .96, h * .96, M[art])
    import fixtures; fixtures.build(M, cup)
    for x in (-1.75, -.35, 1.05):  # pendants over the counter
        tube("flex", [(x, 3.05, 2.70), (x, 3.05, 2.12)], .003, M["black"]); q = k.lathe("shade", [(.012, .13), (.03, .125), (.055, .10), (.125, .02), (.135, 0), (.130, 0), (.120, .02), (.05, .096), (.012, .12)], n=96); q.location = (x, 3.05, 2.0); q.data.materials.append(M["shade"])
        q = k.lathe("lampbulb", [(0, -.012), (.018, -.006), (.028, .018), (.022, .045), (.012, .07), (0, .07)], n=32); q.location = (x, 3.05, 2.02); q.data.materials.append(M["pendant"])
        l = bpy.data.lights.new("pend", "SPOT"); l.energy = 34; l.spot_size = math.radians(125); l.spot_blend = .8; l.shadow_soft_size = .05; l.color = (1, .80, .58); o = bpy.data.objects.new("pend", l); o.location = (x, 3.05, 1.995); bpy.context.collection.objects.link(o)
    for i, (x, y, e) in enumerate(((-2.0, 1.4, 42), (.9, 1.4, 42), (3.2, 2.6, 34), (-.4, 4.1, 26))):
        l = bpy.data.lights.new(f"in{i}", "AREA"); l.energy = e; l.shape = "RECTANGLE"; l.size, l.size_y = 1.1, .5; l.color = (1, .88, .74); o = bpy.data.objects.new(l.name, l); o.location = (x, y, 2.68); o.visible_camera = False; o.visible_glossy = False; bpy.context.collection.objects.link(o)


def light():
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND")
    e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = street_sky(os.path.join(sf.POLY, "suburban_garden", "suburban_garden_4k.hdr"))
    m = t.nodes.new("ShaderNodeMapping"); c = t.nodes.new("ShaderNodeTexCoord"); m.inputs["Rotation"].default_value = (0, 0, math.radians(float(os.environ.get("SKY", 200))))
    t.links.new(c.outputs["Generated"], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0])
    # clip the photographed sun: the lamp below is the sun, with a clean soft edge
    mn = t.nodes.new("ShaderNodeVectorMath"); mn.operation = "MINIMUM"; mn.inputs[1].default_value = (6, 6, 6); t.links.new(e.outputs[0], mn.inputs[0]); t.links.new(mn.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.7
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 6.0; l.angle = math.radians(.6); l.color = (1, .86, .68); o = bpy.data.objects.new("sun", l); bpy.context.collection.objects.link(o)
    o.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()


def materials():
    n = sf.simple; M = {}
    M["paint"] = sf.painted_wood("Paint boards", PAINT); M["trim"] = sf.painted_wood("Paint trim", PAINT, .4); M["trim_x"] = sf.painted_wood("Paint trim across", PAINT, .4, along="x")
    M["timber"] = sf.raw_timber("Cedar"); M["timber_x"] = sf.raw_timber("Cedar across", "x")
    M["walk"] = sf.sidewalk(); M["lot"] = sf.scanned("Lot", "asphalt_02", .42, "#cfc9bf", .8, 1.0, .008, 1.7, per_piece=False); M["chip"] = n("Chippings", "#8e887d", .9); M["dirt"] = n("Joint dirt", "#2f2a22", 1)
    M["shingle"] = sf.scanned("Shingle", "gravel_concrete_03", 1.6, "#a08a78", .6, 1, .003, 1.6)
    M["soffit"] = sf.scanned("Soffit paint", "painted_plaster_wall", .5, "#d9d3c6", .8, .25, .001, 1.35, per_piece=False)
    M["door"] = n("Door paint", "#e9e4da", .32); M["white"] = n("White paint", "#e6e2d8", .45); M["bronze"] = n("Bronze trim", "#2a2320", .42, .3); M["dark"] = n("Sheathing", "#0f1c20", 1)
    M["nail"] = n("Painted nail", "#2a7f96", .5); M["steel"] = n("Brushed nickel", "#c3c0ba", .26, 1); M["brass"] = n("Brass", "#b08a48", .3, 1); M["black"] = n("Powder coat", "#141416", .38); M["rubber"] = n("Rubber", "#0c0c0c", .8)
    M["vinyl"] = n("Vinyl seat", "#111113", .36); M["tabletop"] = n("Table top", "#17171a", .5); M["wire"] = n("Clear wire", "#d8d8cf", .3); M["tape"] = n("Tape", "#d9d4c4", .3); M["china"] = n("China", "#f1ede4", .12, Coat_Weight=.5); M["coffee"] = n("Coffee", "#2a140a", .05)
    M["glass"] = k.mat_glass("Shop glass", 0.0, .035); M["bulb"] = sf.emitter("Fairy bulb", "#ffd9a0", 9); M["neon_pink"] = sf.emitter("Neon pink", "#ff5a86", 7); M["neon_blue"] = sf.emitter("Neon blue", "#59c8ff", 4.5); M["lampglass"] = sf.emitter("Porch lamp", "#ffe0b0", 3)
    M["bluewall"] = n("Pale blue wall", "#b9cfe6", .7); M["cream"] = n("Case back", "#efe2c8", .5)
    M["leaf"] = n("Leaf", "#48602c", .6)
    M["crust"] = n("Crust", "#8f5f35", .5)
    M["counter"] = sf.painted_wood("Counter boards", "#dfe7ea", .3, .4, .5); M["counter_x"] = sf.painted_wood("Counter rails", "#dfe7ea", .3, .4, .5, "x"); M["brushed"] = sf.brushed_steel(); M["paper"] = n("Baking paper", "#f3eee2", .6); M["slate"] = n("Slate", "#1c1e1d", .85)
    M["shutter"] = sf.raw_timber("Pine shutter", "z", "#c79a62"); M["shutter_x"] = sf.raw_timber("Pine louvre", "x", "#c79a62"); M["shade"] = n("Enamel shade", "#f0ece2", .2, Coat_Weight=.5); M["pendant"] = sf.emitter("Pendant bulb", "#ffd7a0", 14)
    M["wire_white"] = n("Coated wire", "#e9e8e2", .35); M["acrylic"] = k.mat_glass("Acrylic", .01, .015); M["caselight"] = sf.emitter("Case light", "#ffd9a6", 3.2); M["coollight"] = sf.emitter("Fridge light", "#f2f6ff", 3); M["mat"] = n("Door mat", "#3a2f27", .95); M["clockface"] = n("Clock face", "#f7f3e8", .4)
    M["check"] = k.mat_checker_floor("Checker")
    for s, r in (("poster", .3), ("comein", .4), ("pull", .4), ("order", .35)): M[s] = sf.printed(s, os.path.join(SIGNS, s + ".png"), r)
    M["chalk"] = sf.printed("chalk", os.path.join(SIGNS, "chalk.png"), .95, True)
    for s in ("chalk_cakes", "chalk_pies"): M[s] = sf.printed(s, os.path.join(SIGNS, s + ".png"), .95, True)
    return M


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = materials()
    for f in (walls, windows, door, shop_bell, overhang, ground, props, interior): f(M); print(f.__name__, len(bpy.data.objects), flush=True)
    light()
    s = bpy.context.scene; c = bpy.data.cameras.new("street"); c.lens = 30; o = bpy.data.objects.new("street", c); bpy.context.collection.objects.link(o); s.camera = o
    o.location = (-.1, -7.9, 1.55); o.rotation_euler = (Vector((.25, 0, 1.62)) - o.location).to_track_quat("-Z", "Y").to_euler()
    s.render.engine = "CYCLES"; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = 0


if __name__ == "__main__":
    build(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[-1])); print("SAVED")
