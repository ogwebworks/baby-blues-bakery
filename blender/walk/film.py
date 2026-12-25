"""The moving pieces below the walk: a cake that puts itself together, pastries that turn, words made of food,
the cake going into its box, and dollops for the colour choices.
    python film.py <out folder> cake  <size> <samples> [first last step]
    python film.py <out folder> box   <size> <samples> [first last step]
    python film.py <out folder> turn  <size> <samples> [name ...]
    python film.py <out folder> words <width> <samples> [name ...]
    python film.py <out folder> dollop <size> <samples>
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, Euler, Matrix
import cakes as ck, designer as dz, pastries as ps
from cakes import vec, noise, place, mesh, cream, _solid, grid_faces, TAU


def closed_shell(r=.0075, seed=0):
    """The kit's piped shell with its blunt end closed: here the shells lift off the cake and show it"""
    t = np.linspace(0, 1, 52); prof = r * np.interp(t, [0, .012, .035, .12, .35, .7, 1], [.02, .3, .55, .85, 1, .5, .06]); P = vec(t * r * 3.1, 0, r * (.55 + .5 * np.sin(np.clip(t * 1.4, 0, 1) * math.pi)) * (1 - .4 * t)); return ck.sweep(P, prof, 7, .42, 0, .1, seed, 56)


ck.p_shell = closed_shell
if hasattr(dz, "p_shell"): dz.p_shell = closed_shell

CAKE, BOX, TURN = 96, 48, 12  # frames
ICING, BORDER, PETAL, SPONGE, JAM = "#f9c6d3", "#fdf8ef", "#f48aae", ("#f6e0ab", "#e6bf78"), "#b01436"  # what the designer opens with
clamp = lambda x: min(1.0, max(0.0, x))
def ease(x): x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10)
def out(x): return 1 - (1 - clamp(x)) ** 3
def span(u, a, b): return clamp((u - a) / (b - a))
def mix(a, b, k): return a + (b - a) * k


def tree(o): return [o] + [q for c in o.children for q in tree(c)]


def keep(objs):
    want = {q for o in objs for q in tree(o)}
    for o in list(bpy.data.objects):
        if o not in want: bpy.data.objects.remove(o, do_unlink=True)


class Cloud:
    """Many small pieces in one mesh, each flying on its own"""
    def __init__(self, o, parts):
        self.o = o; self.V = np.concatenate([p[0] for p in parts]).astype(np.float32); self.n = [len(p[0]) for p in parts]; self.id = np.repeat(np.arange(len(parts)), self.n); self.c = np.array([p[0].mean(0) for p in parts], np.float32); self.a = np.arctan2(self.c[:, 1], self.c[:, 0])
    def set(self, off, turn=None, size=None):
        d = self.V - self.c[self.id]
        if size is not None: d = d * np.maximum(size, 1e-4)[self.id][:, None]
        if turn is not None:  # tumble about the piece's own x, then z
            c, s = np.cos(turn)[self.id], np.sin(turn)[self.id]; y, z = d[:, 1] * c - d[:, 2] * s, d[:, 1] * s + d[:, 2] * c; d = np.stack([d[:, 0] * c - y * s, d[:, 0] * s + y * c, z], -1)
        me = self.o.data; me.vertices.foreach_set("co", (d + self.c[self.id] + np.asarray(off, np.float32)[self.id]).astype(np.float32).ravel()); me.update()


def disc(name, R, h, mat, seed, wob, z=0.0, soft=.003):
    """A round of sponge or a spread of filling, with a crumbly or runny edge"""
    n = 420; a = np.linspace(0, TAU, n, endpoint=False)[:, None]; prof = [(k, 0.0) for k in np.linspace(0, 1, 12)[:-1]] + [(1 - soft / R * (1 - math.sin(t)), h * .5 - (h * .5) * math.cos(t)) for t in np.linspace(0, math.pi, 30)] + [(k, h) for k in np.linspace(1, 0, 90)[1:]]; P = np.array(prof)[None]
    r = P[..., 0] * R; edge = wob * noise(vec(np.cos(a) * 7, np.sin(a) * 7, P[..., 1] * 90), seed, 4) * np.clip((P[..., 0] - .8) / .2, 0, 1); r = r + edge; x, y = r * np.cos(a), r * np.sin(a); zz = P[..., 1] + wob * .35 * noise(vec(x * 160, y * 160, seed), seed + 3, 3) * (P[..., 1] > h * .6)
    o = mesh(name, vec(x, y, zz + z).reshape(-1, 3), grid_faces(n, P.shape[1], True), mat); return o


def settings(size, samples, wide=None):
    s = bpy.context.scene; r = s.render; r.resolution_x = wide or size; r.resolution_y = size; r.image_settings.color_depth = "8"; r.use_persistent_data = True; c = s.cycles; c.samples = samples; c.adaptive_threshold = .04; c.max_bounces = 5; c.use_fast_gi = False; c.denoising_prefilter = "FAST"; c.denoising_quality = "FAST"
    if os.environ.get("WALK_THREADS"): r.threads_mode = "FIXED"; r.threads = int(os.environ["WALK_THREADS"])
    return s


def shoot(path):
    os.makedirs(os.path.dirname(path), exist_ok=True); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); print("MADE", os.path.basename(path), flush=True)


def aim(cam, at, el, d, side=0.0): at = Vector(at); cam.location = at + Vector((math.sin(side) * math.cos(el), -math.cos(side) * math.cos(el), math.sin(el))) * d; cam.rotation_euler = (at - cam.location).to_track_quat("-Z", "Y").to_euler()


def finished():
    """The cake the designer opens with, as loose parts: {name: object or Cloud}"""
    bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); rec = {}; real = ck.many
    def many(name, parts, mat): o = real(name, parts, mat); rec[o.name] = parts; return o
    dz.many = many
    try: P, info = dz.build("round1")
    finally: dz.many = real
    use = P["stand"] + P["smooth"] + P["b_shell"] + P["d_rosettes"] + P["d_rosettes_fixed"]; keep(use)
    for o, c in [(q, ICING) for q in P["smooth"]] + [(q, BORDER) for q in P["b_shell"]] + [(q, PETAL) for q in P["d_rosettes"]]: o.data.materials.clear(); o.data.materials.append(cream(c))
    q = dict(coat=P["smooth"][0], stand=P["stand"], shells=Cloud(P["b_shell"][0], rec[P["b_shell"][0].name]), petals=Cloud(P["d_rosettes"][0], rec[P["d_rosettes"][0].name]), leaves=Cloud(P["d_rosettes_fixed"][0], rec[P["d_rosettes_fixed"][0].name]))
    sp = ck.sponge(*SPONGE); jm = _solid("Strawberry filling", JAM, .16, .22, 90, .3, Coat_Weight=.6, Subsurface_Weight=.3, Subsurface_Scale=.004); z = .0036; q["layers"] = []
    for i in range(5): h = .028 if i % 2 == 0 else .0055; o = disc(f"layer{i}", .0985 if i % 2 == 0 else .0965, h, sp if i % 2 == 0 else jm, 5 + i, .0022 if i % 2 == 0 else .0052); o["home"] = z; z += h; q["layers"].append(o)
    return q, info


def cake_film(folder, size, samples, first=0, last=CAKE - 1, step=1):
    q, info = finished(); dz.studio("round1", info, size, samples); s = settings(size, samples); cam = s.camera; root = bpy.data.objects.new("turntable", None); s.collection.objects.link(root)
    for o in [q["coat"], q["shells"].o, q["petals"].o, q["leaves"].o, *q["layers"]]: o.parent = root
    end_at, end_d = info["at"][2], (Vector(info["cam"]) - Vector(info["at"])).length; up = [.030, .074, .092, .136, .154]; sh, pe, le = q["shells"], q["petals"], q["leaves"]; low = sh.c[:, 2] < .05; order = lambda c, k=1.0: ((c.a - ck.FRONT) % TAU) / TAU * k
    rnd = np.random.default_rng(2)
    for f in range(first, last + 1, step):
        p = f"{folder}/cake/{f:03d}.png"
        if os.path.exists(p): continue
        u = f / (CAKE - 1); root.rotation_euler = (0, 0, -math.radians(250) * (1 - (1 - (1 - u) ** 1.6) ** 1.15)); k = ease(span(u, .42, .97)); g = ease(span(u, 0, .22)); bob = lambda i, a=.004: a * math.sin(u * 9 + i * 1.7) * (1 - ease(span(u, .38, .5)))
        aim(cam, (0, 0, mix(.128, end_at, k)), math.radians(mix(11, 27, k)), mix(end_d * 1.68, end_d, k))
        for i, o in enumerate(q["layers"]):
            come = out(span(u, .00 + i * .022, .15 + i * .022)); down = ease(span(u, .40 + i * .040, .52 + i * .040)); side = (1 if i % 2 else -1) * (1 - come); base = Matrix.Rotation(-root.rotation_euler[2], 3, "Z") @ Vector((side * .62, -.05 * side, .10 * (1 - come)))
            o.location = (base[0], base[1], mix(up[i] + bob(i), o["home"], down) + base[2]); o.rotation_euler = (side * 1.0, side * .8, side * 2 + (1 - down) * .5 * (i - 2))
        come = out(span(u, .10, .26)); down = ease(span(u, .60, .75)); q["coat"].location = (0, 0, mix(.180 + bob(6), .0034, down) - .0034 + .42 * (1 - come)); q["coat"].rotation_euler = (.9 * (1 - come), .3 * (1 - come), 0)
        def fly(c, a, b, each, hover, wide, seed, come_at, spin=1.0):  # hover in a ring, then go to their places one after another
            n = len(c.c); d = order(c) * (b - a - each); t = np.array([ease((u - a - x) / each) for x in d]); h = np.array([out(span(u, come_at + x * .10, come_at + .12 + x * .10)) for x in order(c)]); R = np.random.default_rng(seed); z = hover + np.array([bob(i * .37 + seed, .0035) for i in range(n)]) + R.uniform(-.010, .010, n); out_r = (1 - t) * (wide + R.uniform(-.008, .008, n)) + (1 - h) * .5
            lift = np.sin(t * math.pi) * .018; off = np.stack([np.cos(c.a) * out_r, np.sin(c.a) * out_r, (1 - t) * z + lift + (1 - h) * R.uniform(-.1, .2, n)], -1); c.set(off, (1 - t) * (u * 7 + R.uniform(0, 6, n)) * spin, h * (.9 + .1 * t)); c.o.hide_render = bool(h.max() < .01)
        fly_low, fly_top = .70, .80
        n = len(sh.c); keepset = sh.set  # the foot border and the rim border go on at different times
        both = {}
        for name, m, a, b, hover, wide, at in (("low", low, .70, .86, .055, .028, .10), ("top", ~low, .78, .92, .062, .000, .14)):
            d = order(sh) * (b - a - .06); t = np.array([ease((u - a - x) / .06) for x in d]); h = np.array([out(span(u, at + x * .10, at + .12 + x * .10)) for x in order(sh)]); R = np.random.default_rng(7); out_r = (1 - t) * (wide + R.uniform(-.006, .006, n)) + (1 - h) * .5; z = (.186 if name == "top" else .150) + R.uniform(-.006, .006, n) + bob(9, .003)
            both[name] = (np.stack([np.cos(sh.a) * out_r, np.sin(sh.a) * out_r, (1 - t) * z + np.sin(t * math.pi) * .012], -1), (1 - t) * (u * 6 + R.uniform(0, 6, n)) * .7, h)
        w = low[:, None]; sh.set(np.where(w, both["low"][0], both["top"][0]), np.where(low, both["low"][1], both["top"][1]), np.where(low, both["low"][2], both["top"][2])); sh.o.hide_render = bool(max(both["low"][2].max(), both["top"][2].max()) < .01)
        fly(pe, .82, .965, .075, .196, .006, 3, .12, .35); fly(le, .86, .985, .06, .190, .030, 5, .16, .8)
        shoot(p)


# ------------------------------------------------------------------ pastries that turn as they float past
def one(name):
    """One thing from the shop, unwrapped, as its list of root objects"""
    b = set(bpy.data.objects); rnd = 3
    if name == "strawberry": ck.strawberry("straw", .034, 2)
    elif name == "cupcakes": ck.cupcake(0, 1)
    elif name == "muffin": MUFFIN()
    elif name == "croissant": ps_croissant()
    elif name == "square": ps.square(1, 1)
    elif name.startswith("loaf"): ps.loaf(int(name[-1]), 1, bag=False)
    elif name.startswith("pie"): ps.pie(int(name[-1]), 1, dome=False)
    elif name in ck.CAKES: ck.CAKES[name]()
    else: ps.ITEMS[name](1)
    for o in [o for o in bpy.data.objects if o not in b and o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("Clear plastic")]: bpy.data.objects.remove(o, do_unlink=True)  # out of its wrapper
    new = [o for o in bpy.data.objects if o not in b]; return [o for o in new if o.parent not in new]


def MUFFIN(): return ck.cupcake(2, 0)


def ps_croissant():
    folder = os.path.join(os.environ["WALK_ASSETS"], "polyhaven", "croissant"); f = next(os.path.join(d, n) for d, _, N in os.walk(folder) for n in N if n.endswith((".gltf", ".blend")))
    if f.endswith(".gltf"): bpy.ops.import_scene.gltf(filepath=f)
    else:
        with bpy.data.libraries.load(f) as (a, b): b.objects = a.objects
        for o in b.objects: bpy.context.scene.collection.objects.link(o)


def lights(size, samples, wide=None):
    s = bpy.context.scene; dz.studio("round1", dict(top=.10, tiers=[[.105, .105, 0]]), size, samples); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == "MESH" and o.is_shadow_catcher]; return settings(size, samples, wide)


def bounds(objs):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in {q for r in objs for q in tree(r)}:
        if o.type == "MESH": me = o.evaluated_get(dg).data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); M = np.array(o.matrix_world); P.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    P = np.concatenate(P); return P.min(0), P.max(0), P


def turn_film(folder, size, samples, names):
    for name in names:
        if os.path.exists(f"{folder}/turn/{name}_{TURN - 1:02d}.png"): continue
        bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); roots = one(name); lo, hi, P = bounds(roots); mid = (lo + hi) / 2; rad = float(np.linalg.norm(P - mid, axis=1).max()); g = bpy.data.objects.new("spin", None); bpy.context.scene.collection.objects.link(g)
        k = .10 / rad  # everything is brought to one size so the light falls the same way
        for o in roots: o.parent = g; o.matrix_parent_inverse = Matrix.Translation(-Vector(mid))
        g.scale = (k, k, k); s = lights(size, samples); s.camera.data.lens = 85; aim(s.camera, (0, 0, 0), math.radians(8), .10 * 2.06 * 85 / 36)
        for f in ([int(os.environ["ONLY"])] if "ONLY" in os.environ else range(TURN)): u = f / (TURN - 1); g.rotation_euler = (Matrix.Rotation(math.radians(mix(8, 46, math.sin(u * math.pi) ** 1.0 * .55 + u * .45)), 3, "X") @ Matrix.Rotation(math.radians(mix(-62, 58, u)), 3, "Z")).to_euler(); shoot(f"{folder}/turn/{name}_{f:02d}.png")


# ------------------------------------------------------------------ words made of what they name
def word(text, font, size=.095, depth=.010, fat=.0082):
    cu = bpy.data.curves.new(text, "FONT"); cu.body = text; cu.font = bpy.data.fonts.load(font); cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = depth; cu.bevel_depth = fat; cu.bevel_resolution = 8; cu.offset = -fat * 1.06; cu.space_character = 1.06; o = bpy.data.objects.new(text, cu); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .00095; m = o.modifiers.new("s", "SMOOTH"); m.iterations = 14; m.factor = .5; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); N = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", N); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); q = bpy.data.objects.new(text, me); bpy.context.scene.collection.objects.link(q); return q, V.reshape(-1, 3), N.reshape(-1, 3)


def bits(name, P, N, size, mat, seed, shape):
    """Rounded sprinkles or oats lying on a surface: shape is length, width, thickness"""
    rnd = np.random.default_rng(seed); b = ck.p_ball(1, 14); q = np.sign(b[0]) * np.abs(b[0]) ** .8 * shape * size; parts = []
    for p, n in zip(P, N):
        t = np.cross(n, rnd.normal(size=3)); t /= np.linalg.norm(t); w = np.cross(n, t); parts.append((q * rnd.uniform(.85, 1.15) @ np.stack([t, w, n]) + p + n * size * shape[2] * .45, b[1]))
    return ck.many(name, parts, mat)


def words_film(folder, wide, samples, names):
    font = os.environ["WORD_FONT"]
    for name in names:
        if os.path.exists(f"{folder}/words/{name}.png"): continue
        bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); o, V, N = word(name, font); rnd = np.random.default_rng(4); me = o.data; amp, fr = dict(Cakes=(.0009, 60), Pastries=(.0016, 55), Cookies=(.0022, 80), Pies=(.0004, 40), Bread=(.0020, 46))[name]
        me.vertices.foreach_set("co", (V + N * (amp * noise(V * fr, 3, 4) + (.0009 * noise(V * vec(30, 260, 60)[None], 8, 3) if name == "Cakes" else 0))[:, None]).astype(np.float32).ravel()); me.update(); front = np.where((N[:, 2] > .72))[0]; upper = np.where((N[:, 2] > .3))[0]
        def on(n, pool, gap, lift=0.0):
            got = []
            for i in rnd.permutation(pool):
                if len(got) >= n: break
                p = V[i]
                if all(np.linalg.norm(p - V[j]) > gap for j in got): got.append(i)
            return got
        bake = np.clip(.36 + .34 * N[:, 1] + .30 * noise(V * 34, 5, 3) + .16 * (1 - N[:, 2]), 0, 1)
        if name == "Cakes":
            me.materials.append(cream("#f27ba4"))
            for sd, c in enumerate(("#ffffff", "#f7c531", "#3bb3c4", "#7ac05a", "#c81f49")): G = on(46, upper, .003); bits("sprinkle", V[G], N[G], .00095, _solid("Sprinkle " + c, c, .3), sd, np.array([3.9, 1, 1]))
        elif name == "Pastries":
            me.materials.append(ps.baked("Puff pastry", "#efca8a", "#cf8c3c", "#85461a", .42, .4, .35)); ps.paint(o, bake)
            from mathutils.bvhtree import BVHTree
            t = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); L = float(V[:, 0].max()); Q, runs = [], []
            for x in np.linspace(-L, L, 5200):
                y = .040 * math.sin(x * 175); h = t.ray_cast(Vector((x + .006 * math.sin(x * 60), y, .1)), Vector((0, 0, -1)))
                if h[0] is None or h[1].z < .35: (len(Q) > 24 and runs.append(Q)); Q = []
                else: Q.append(tuple(h[0] + h[1] * .0006))
            for i, r in enumerate(runs + ([Q] if len(Q) > 24 else [])): n = len(r); e = np.linspace(0, 1, n); ck.many("icing", [ck.sweep(np.array(r), .0023 * (1 + .25 * noise(vec(e * n / 40, i, 0), i)) * np.minimum(1, np.minimum(e, 1 - e) * n / 9 + .25), rag=0, sides=16)], ps.glaze())
        elif name == "Cookies":
            me.materials.append(ps.baked("Cookie dough", "#e6bb79", "#c98a44", "#8a4e20", .72, .8)); ps.paint(o, bake * .8); G = on(60, front, .0105); P = []
            for j, i in enumerate(G): r = rnd.uniform(.0030, .0052); b = ck.p_ball(1, 22); q = b[0] * (r, r * rnd.uniform(.7, 1), r * .8); q = q * (1 + .22 * noise(b[0] * 1.6, j, 2)[:, None]); P.append(place((q, b[1]), V[i] - N[i] * r * .15, (rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), rnd.uniform(0, 6))))
            ck.many("chips", P, _solid("Chocolate chip", "#341a0f", .26, .1, 300, .15, Coat_Weight=.25))
        elif name == "Pies":  # nothing but cherries and blueberries
            me.materials.append(_solid("Juice", "#4a0714", .2, .1, 60, .3)); V = V - N * .0022; me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.update(); gap, box, G = .0043, {}, []
            for i in rnd.permutation(np.where(N[:, 2] > -.3)[0]):  # evenly packed, found through a grid
                p = V[i]; k = tuple((p // gap).astype(int)); near = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for q in box.get((k[0] + a, k[1] + b, k[2] + c), ())]
                if all(((p - q) ** 2).sum() > gap * gap for q in near): box.setdefault(k, []).append(p); G.append(i)
            b = ck.p_ball(1, 18); size = lambda r, i: place((b[0] * r * rnd.uniform(.86, 1.12) * (1, 1, .95), b[1]), V[i] + N[i] * .0008); cut = int(len(G) * .66)
            ck.many("cherries", [size(.0029, i) for i in G[:cut]], _solid("Cherry", "#c2142f", .1, .05, 70, .3, Coat_Weight=.7, Subsurface_Weight=.2, Subsurface_Scale=.004)); ck.many("blueberries", [size(.0026, i) for i in G[cut:]], _solid("Blueberry", "#2b3a78", .42, .2, 120, .5, Coat_Weight=.12))
        else:
            me.materials.append(ps.baked("Crust", "#e9b768", "#b8732b", "#69340f", .55, .5, .1)); ps.paint(o, np.clip(bake * 1.15, 0, 1)); G = on(300, upper, .0034); bits("oats", V[G], N[G], .0024, _solid("Oat", "#ecd9b0", .7, .2, 500, .12), 4, np.array([1, .66, .22]))
        o.data.update(); root = bpy.data.objects.new("w", None); bpy.context.scene.collection.objects.link(root)
        for q in list(bpy.data.objects):
            if q.type == "MESH" and q.parent is None: q.parent = root
        lo, hi = V.min(0), V.max(0); root.location = -Vector((lo + hi) / 2); hold = bpy.data.objects.new("h", None); bpy.context.scene.collection.objects.link(hold); root.parent = hold; hold.rotation_euler = (math.radians(90 - 12), 0, 0); w, h = (hi - lo)[:2]; tall = int(wide * (h * 1.16 + .02) / (w * 1.07)); s = lights(tall, samples, wide); s.camera.data.lens = 90
        k = w / .34
        for l in ("key", "fill", "rim"): L = bpy.data.objects[l]; L.location *= max(1, k * .8); L.data.energy *= max(1, k * .8) ** 2
        aim(s.camera, (0, 0, 0), math.radians(6), w * 1.07 * 90 / 36 + .02); shoot(f"{folder}/words/{name}.png")


# ------------------------------------------------------------------ the cake goes in its box
def card(name, W, H, mat, inner, t=.0016):
    """A sheet of card in its own x-y plane, hinged along the bottom edge"""
    n = 14; V, F = [], []
    for z in (0, t): V += [(x, y, z) for x in np.linspace(-W / 2, W / 2, n) for y in np.linspace(0, H, n)]
    G = grid_faces(n, n); F = np.concatenate([G[:, ::-1], G + n * n]); rim = [i * n for i in range(n)] + [(n - 1) * n + j for j in range(1, n)] + [i * n + n - 1 for i in range(n - 2, -1, -1)] + [j for j in range(n - 2, 0, -1)]; m = len(rim)
    F = np.concatenate([F, np.array([(rim[i], rim[(i + 1) % m], rim[(i + 1) % m] + n * n, rim[i] + n * n) for i in range(m)])]); idx = np.r_[np.zeros(len(G), int), np.ones(len(G), int), np.zeros(m, int)]; o = mesh(name, V, F, [mat, inner], False, idx); b = o.modifiers.new("b", "BEVEL"); b.width = .0005; b.segments = 2; b.limit_method = "ANGLE"; return o


class Ribbon:
    """A band that grows along a path"""
    def __init__(self, name, pts, across, w, mat, n=160):
        P = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; self.P = P; self.s = s; self.L = s[-1]; self.n = n; self.w = w; self.c = np.asarray(across, float); self.o = mesh(name, np.zeros((n * 5, 3)), grid_faces(n, 5), mat); m = self.o.modifiers.new("s", "SOLIDIFY"); m.thickness = .0007; self.grow(0)
    def grow(self, k):
        d = np.linspace(0, self.L * max(k, .0001), self.n); C = np.stack([np.interp(d, self.s, self.P[:, i]) for i in range(3)], -1); a = np.linspace(-.5, .5, 5); V = C[:, None] + self.c[None, None] * (a * self.w)[None, :, None]; me = self.o.data; me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.update(); self.o.hide_render = k < .004


def bow(mat, w=.022):
    """Two loops, two tails and a knot"""
    g = bpy.data.objects.new("bow", None); bpy.context.scene.collection.objects.link(g); t = np.linspace(0, 1, 90); a = np.linspace(-.5, .5, 9); made = []
    def strip(C, wide, tilt): T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; A = np.cross(T, tilt); A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9; V = C[:, None] + A[:, None] * (a[None] * wide[:, None])[..., None] + np.cross(T, A)[:, None] * (.0016 * np.cos(a * 9)[None] * np.ones((len(C), 1)))[..., None]; o = mesh("loop", V.reshape(-1, 3), grid_faces(len(C), 9), mat); o.modifiers.new("s", "SOLIDIFY").thickness = .0007; o.parent = g; made.append(o)
    for sgn in (-1, 1):
        th = t * TAU; x = sgn * .052 * (1 - np.cos(th)) / 2 * (1 + .1 * np.sin(th)); z = .024 * np.sin(th) * (.4 + .6 * (1 - np.cos(th)) / 2) + .020 * (1 - np.cos(th)) / 2 + .004; strip(vec(x, x * .32 * sgn, z), w * (.45 + .55 * np.sin(t * math.pi) ** .6), np.array([.0, .15, 1.0]))
        strip(vec(sgn * .060 * t, -.055 * t - .004 * np.sin(t * 5), .0065 + .008 * np.sin(t * math.pi) - .004 * t), w * (.45 + .40 * t), np.array([0, 0, 1.0]))
    q = ck.p_ball(1, 40); k = mesh("knot", q[0] * (.010, .0115, .0075) * (1 + .06 * np.sin(q[0][:, :1] * 9)) + (0, 0, .008), q[1], mat); k.parent = g; return g


def box_film(folder, size, samples, first=0, last=BOX - 1, step=1):
    q, info = finished(); dz.studio("round1", info, size, samples); s = settings(size, samples); cam = s.camera; floor = next(o for o in bpy.data.objects if o.type == "MESH" and o.is_shadow_catcher); floor.location.z = 0
    for o in q["stand"]:
        for c in tree(o):
            if not c.name.startswith("cake_board"): c.hide_render = True
    cake = bpy.data.objects.new("cake", None); s.collection.objects.link(cake)
    for o in [q["coat"], q["shells"].o, q["petals"].o, q["leaves"].o, *q["layers"], *[c for r in q["stand"] for c in tree(r) if c.name.startswith("cake_board")]]: o.parent = cake
    for o in q["layers"]: o.location = (0, 0, o["home"])
    W, H, t = .262, .150, .0016; white, inner = _solid("White card", "#fbfaf6", .55, .06, 500, .02), _solid("Card inside", "#f3ece0", .7, .08, 400, .03); rib = _solid("Ribbon", "#d8284f", .30, .05, 900, .05, Coat_Weight=.2, Sheen_Weight=.5)
    bottom = card("floor", W, W, white, inner); bottom.location = (0, -W / 2, 0)
    def wall(name, H, yaw, at): h = bpy.data.objects.new(name + "_hinge", None); s.collection.objects.link(h); h.location = at; h.rotation_euler = (0, 0, yaw); o = card(name, W, H, white, inner); o.parent = h; return h, o
    front, fo = wall("front", H, 0, (0, -W / 2, 0)); left, lo = wall("left", H, -math.pi / 2, (-W / 2, 0, 0)); right, ro = wall("right", H, math.pi / 2, (W / 2, 0, 0)); back, bo = wall("back", H, math.pi, (0, W / 2, 0)); lid, li = wall("lid", W + .001, math.pi, (0, W / 2, H + .0008)); tuck, tu = wall("tuck", .045, 0, (0, W + .001, 0)); tuck.parent = lid
    e = .0012; xx = W / 2 + t + e; top = H + t * 2 + e
    bands = [Ribbon("r1", [(-xx, 0, .001), (-xx, 0, top), (0, 0, top)], (0, 1, 0), .026, rib), Ribbon("r2", [(xx, 0, .001), (xx, 0, top), (0, 0, top)], (0, 1, 0), .026, rib), Ribbon("r3", [(0, -xx, .001), (0, -xx, top), (0, 0, top + .0005)], (1, 0, 0), .026, rib), Ribbon("r4", [(0, xx, .001), (0, xx, top), (0, 0, top + .0005)], (1, 0, 0), .026, rib)]
    knot = bow(rib, .026); knot.location = (0, 0, top); up = math.pi / 2
    for f in range(first, last + 1, step):
        p = f"{folder}/box/{f:03d}.png"
        if os.path.exists(p): continue
        u = f / (BOX - 1); d = ease(span(u, .02, .36)); cake.location = (0, 0, mix(.215, .0025, d)); cake.rotation_euler = (0, 0, (1 - d) * -1.2); sh = ease(span(u, .34, .52)); front.rotation_euler = (mix(math.radians(173), up, sh), 0, 0)
        for h, y in ((left, -math.pi / 2), (right, math.pi / 2), (back, math.pi)): h.rotation_euler = (Matrix.Rotation(y, 3, "Z") @ Matrix.Rotation(up + (.10 * (1 - ease(span(u, .38, .54))) if h is not back else 0) * -1, 3, "X")).to_euler()
        cl = ease(span(u, .46, .70)); lid.rotation_euler = (Matrix.Rotation(math.pi, 3, "Z") @ Matrix.Rotation(mix(math.radians(108), 0, cl), 3, "X")).to_euler(); tuck.rotation_euler = (mix(math.radians(-25), math.radians(-91), ease(span(u, .52, .70))), 0, 0)
        for i, b in enumerate(bands): b.grow(ease(span(u, .70 + (i // 2) * .05, .84 + (i // 2) * .05)))
        k = out(span(u, .88, 1)); knot.scale = (max(k, .001),) * 3; knot.rotation_euler = (0, 0, (1 - k) * 1.4 + .25); knot.hide_render = k < .01; [setattr(c, "hide_render", k < .01) for c in tree(knot)]
        aim(cam, (0, 0, mix(.160, .078, ease(span(u, .5, .85)))), math.radians(mix(24, 25, ease(u))), mix(1.56, 1.02, ease(span(u, .5, .94))), math.radians(mix(-34, 30, u))); shoot(p)


def dollop(folder, size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); g = bpy.data.objects.new("g", None); bpy.context.scene.collection.objects.link(g); o = ck.many("kiss", [ck.p_kiss(.0150, .021, 3, 8, 1.7, .44)], cream("#fbfaf7")); o.parent = g; g.scale = (6, 6, 6); lo, hi, P = bounds([g]); s = lights(size, samples); r = float(np.linalg.norm(P[:, :2], axis=1).max()); aim(s.camera, (0, 0, (hi[2]) * .32), math.radians(62), r * 2.12 * 70 / 36); shoot(f"{folder}/dollop.png")


if __name__ == "__main__":
    a = sys.argv[1:]; folder = os.path.abspath(a[0]); kind, size, samples, rest = a[1], int(a[2]), int(a[3]), a[4:]
    if kind == "cake": cake_film(folder, size, samples, *map(int, rest))
    if kind == "turn": turn_film(folder, size, samples, rest)
    if kind == "box": box_film(folder, size, samples, *map(int, rest))
    if kind == "dollop": dollop(folder, size, samples)
    if kind == "words": words_film(folder, size, samples, rest or ["Cakes", "Pastries", "Cookies", "Pies", "Bread"])
    print("FILM FINISHED", kind, flush=True)
