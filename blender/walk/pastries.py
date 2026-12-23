"""Pastries, cookies, pies, dessert cups and bread, sculpted like the cakes: torn, blistered, crumbly
and never twice the same. Metres, each on z = 0, front towards -y. `ITEMS` maps a name to a builder(seed)."""
import math
import bpy
import numpy as np
import surfaces as sf
import cakes as ck
from cakes import TAU, vec, noise, mesh, grid_faces, many, place, sweep, cream, ganache, scatter, _solid, _mats

LIGHT, GOLD, BROWN = "#ecc98d", "#c98336", "#7a3d14"


# ------------------------------------------------------------------ materials
def baked(name="Baked", pale=LIGHT, mid=GOLD, dark=BROWN, rough=.55, pores=.5, gloss=0.0):
    """Oven colour comes from the `bake` value painted on the mesh: high and thin parts brown first"""
    if name not in _mats:
        n = sf.Nodes(name); c = n.t.nodes.new("ShaderNodeTexCoord").outputs["Object"]; at = n.t.nodes.new("ShaderNodeAttribute"); at.attribute_name = "bake"
        v = n.math("ADD", at.outputs["Fac"], n.ramp(n.noise(c, 110, 6, .7), .3, .7, -.22, .22), True); cr = n.t.nodes.new("ShaderNodeValToRGB"); n.put(cr.inputs[0], v)
        e = cr.color_ramp.elements; e[0].position = .08; e[0].color = sf.srgb(pale); e[1].position = .95; e[1].color = sf.srgb(dark); m = cr.color_ramp.elements.new(.52); m.color = sf.srgb(mid)
        col = n.mix(n.math("MULTIPLY", n.edge_dirt(.004), .5), cr.outputs[0], sf.srgb(dark)); b = n.bump(n.noise(c, 520, 6, .7), pores, .0009); b = n.bump(n.noise(c, 170, 4), pores * .8, .0014, b)
        i = n.bsdf.inputs; i["Subsurface Weight"].default_value = .18; i["Subsurface Radius"].default_value = (1, .5, .25); i["Subsurface Scale"].default_value = .003; i["Coat Weight"].default_value = gloss; i["Coat Roughness"].default_value = .25
        _mats[name] = n.done(col, n.ramp(n.noise(c, 90, 4), .3, .7, rough - .12, rough + .15), b)
    return _mats[name]


def jam(key, color): return _solid(key, color, .10, .5, 200, .35, Coat_Weight=.7, Subsurface_Weight=.35, Subsurface_Scale=.004)
def glaze(): return _solid("Glaze", "#f7efe2", .16, .12, 160, .03, Coat_Weight=.4, Subsurface_Weight=.4, Subsurface_Scale=.003)
def paperwhite(): return _solid("Label card", "#f6f4ee", .6, .05, 300, .02)


def plastic(name="Clear plastic", smudge=.03):
    import bpy_kit as k
    if name not in _mats: _mats[name] = k.mat_glass(name, .04, smudge)
    return _mats[name]


def bag_mat():
    """Bread bag: thin film, mostly clear, crinkled so it catches the light"""
    if "Bag" not in _mats:
        import bpy_kit as k
        m = k.mat_glass("Bag", .10, .10); t = m.node_tree; c = t.nodes.new("ShaderNodeTexCoord"); no = t.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 38; no.inputs["Detail"].default_value = 5; no.inputs["Distortion"].default_value = 1.8; b = t.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = .8; b.inputs["Distance"].default_value = .006
        t.links.new(c.outputs["Object"], no.inputs["Vector"]); t.links.new(no.outputs[0], b.inputs["Height"])
        for n in t.nodes:
            if "Normal" in n.inputs and n != b and not n.inputs["Normal"].is_linked: t.links.new(b.outputs[0], n.inputs["Normal"])
        _mats["Bag"] = m
    return _mats["Bag"]


# ------------------------------------------------------------------ shapes
def paint(o, bake): a = o.data.attributes.new("bake", "FLOAT", "POINT"); a.data.foreach_set("value", np.clip(np.asarray(bake, np.float32).ravel(), 0, 1)); return o


def dough(name, hw, hd, h, mat, seed=0, lump=.10, freq=70, power=2.2, foot=.35, bake=(.15, .85), crack=0.0, nu=200, nv=110, z0=0.0, shape=None):
    """A risen lump: flat underneath, rounded over, pushed about by noise at two sizes"""
    a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; t = np.linspace(0, 1, nv)[None]; ca, sa = np.cos(a), np.sin(a); e = (np.abs(ca) ** power + np.abs(sa) ** power) ** (-1 / power)
    ph = np.clip((t - .22) / .78, 0, 1); rr = np.where(t < .22, (t / .22) ** .8 * (1 - foot * .35), (1 - foot * .35 * (1 - np.clip(ph * 5, 0, 1)) ** 2) * np.cos(ph * math.pi / 2) ** .62); zz = np.where(t < .22, 0, np.sin(ph * math.pi / 2) ** .85)
    P = vec(ca * e * rr * hw, sa * e * rr * hd, zz * h)
    if shape is not None: P = shape(P, a, rr, zz)
    n1 = noise(P * freq + seed * 13.7, seed, 3); n2 = noise(P * freq * 3.4 + seed, seed + 5, 2); k = np.clip(zz * 6, 0, 1); c = P * 0; c[..., 2] = h * .3; D = P - c; D /= np.linalg.norm(D, axis=-1)[..., None] + 1e-9
    d = (n1 * lump + n2 * lump * .3) * h; cr = 0
    if crack: w = noise(P * freq * .9 + 40, seed + 9, 2); cr = np.exp(-(w / .055) ** 2) * (zz > .25); d = d - cr * crack * h
    P = P + D * (d * k)[..., None]; P[..., 2] = np.maximum(P[..., 2], 0) + z0
    lo, hi = bake; b = lo + (hi - lo) * np.clip(.62 * zz + .45 * n1 + .15 + .35 * (zz < .02), 0, 1) - cr * .55
    return paint(mesh(name, P.reshape(-1, 3), grid_faces(nu, nv, True), mat), b)


def slab(name, hw, hd, h, mat, z0=0.0, seed=0, side=.0009, freq=(160, 160, 160), top=.0005, power=9, corner=.0012, bake=.4, nu=320, nz=26):
    """A cut piece: straight sides with broken crumb, slightly uneven top"""
    a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; ca, sa = np.cos(a), np.sin(a); e = (np.abs(ca) ** power + np.abs(sa) ** power) ** (-1 / power); rr = [(0, 0)] + [(1, z) for z in np.linspace(0, h - corner, nz)] + [(1 - corner / hw * (1 - math.cos(q)), h - corner + corner * math.sin(q)) for q in (.5, 1.0, 1.57)] + [(k, h) for k in np.linspace(.96, 0, 26)]
    r = np.array([q[0] for q in rr])[None]; z = np.array([q[1] for q in rr])[None]; P = vec(ca * e * r * hw, sa * e * r * hd, z * np.ones_like(ca)); s = noise(P * np.array(freq) + seed * 9.1, seed, 3); is_side = (r > .97) & (z < h - corner * .5)
    P[..., :2] *= (1 + np.where(is_side, s * side / hw * 1.6, 0))[..., None]; P[..., 2] += np.where(is_side, 0, noise(P * 90 + seed, seed + 3, 3) * top * (z > h * .9)) + z0
    return paint(mesh(name, P.reshape(-1, 3), grid_faces(nu, len(rr), True), mat), np.clip(bake + .35 * s, 0, 1))


def drizzle(pts_fn, n, r, mat, name="drizzle", seed=0, flat=1.0):
    t = np.linspace(0, 1, n); P = pts_fn(t); rad = r * (1 + .4 * noise(vec(t * 46, seed, 0), seed)) * np.minimum(1, np.minimum(t, 1 - t) * 40 + .3); return many(name, [sweep(P, rad, rag=0, sides=14)], mat)


def over(objs, x, y, r=.0):
    """Height of the tallest of `objs` at x, y: lets icing lie on what is under it"""
    V = np.concatenate([np.array([tuple(v.co) for v in o.data.vertices]) for o in objs]); q = np.stack([x, y], -1); out = np.zeros(len(q))
    for i, p in enumerate(q): d = np.hypot(V[:, 0] - p[0], V[:, 1] - p[1]); m = d < .0032; out[i] = V[m, 2].max() if m.any() else 0
    return np.convolve(np.pad(out, 3, "edge"), np.ones(7) / 7, "valid")


def sugar(objs, hw, hd, n, seed, mat=None, size=.0006):
    rnd = np.random.default_rng(seed); a = rnd.uniform(0, 6.283, n); r = np.sqrt(rnd.uniform(0, 1, n)); x, y = r * np.cos(a) * hw, r * np.sin(a) * hd; V = np.concatenate([np.array([tuple(v.co) for v in o.data.vertices]) for o in objs]); V = V[V[:, 2] > np.percentile(V[:, 2], 30)]
    i = rnd.integers(0, len(V), n); return scatter("dusting", V[i] + rnd.normal(0, .0003, (n, 3)), size, mat or _solid("Icing sugar", "#fbf8f1", .8), seed, 1, 1.5)


def group(name, before): return ck.group(name, before, 0)


# ------------------------------------------------------------------ the pastries
def cream_puff(seed=0):
    b = set(bpy.data.objects); m = baked("Choux", "#e9bd77", "#c47a2c", "#70360f", .5, .6, .15); dough("bottom", .036, .034, .026, m, seed, .20, 62, crack=.0)
    rnd = np.random.default_rng(seed); K = 10; many("cream", [place(ck.p_kiss(.0115, .016, seed + i, 7, 1.0, .45), (.021 * math.cos(TAU * i / K), .021 * math.sin(TAU * i / K), .0165), (rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), i)) for i in range(K)] + [place(ck.p_ball(.021, 24), (0, 0, .022), s=1.0)], cream("#fdf3dc"))
    lid = dough("lid", .035, .033, .031, m, seed + 40, .24, 58, crack=.16); lid.location = (rnd.uniform(-.003, .003), rnd.uniform(-.003, .003), .0295); lid.rotation_euler = (rnd.uniform(-.16, .16), rnd.uniform(-.16, .16), 0); bpy.context.view_layer.update()
    f = lambda t: vec(.031 * (t * 2 - 1), .024 * np.sin(t * TAU * 5.5) * np.sqrt(np.clip(1 - (t * 2 - 1) ** 2, .05, 1)), 0 * t)
    P = f(np.linspace(0, 1, 260)); z = over([lid], P[:, 0], P[:, 1]); q = drizzle(lambda t: vec(P[:, 0], P[:, 1], z + .0004), 260, .0011, ganache(), seed=seed); q.location = lid.location; q.rotation_euler = lid.rotation_euler
    if seed % 2: sugar([lid], .03, .03, 900, seed).location.z = .0297
    return group("cream_puff", b)


def napoleon(seed=0):
    b = set(bpy.data.objects); m = baked("Puff pastry", "#efca8a", "#cf8c3c", "#85461a", .5, .5, .1); z = 0; hw, hd = .046, .025
    for i in range(3):
        slab("flake", hw * (1 + .01 * (i % 2)), hd, .0088, m, z, seed + i * 5, .0030, (55, 55, 1150), .0016, 12, .0006, .45, 420, 34); z += .0085
        if i < 2: slab("custard", hw * .985, hd * .96, .0125, cream("#f8e6a9" if i == 0 else "#fdf4e2", .35), z, seed + i, .0011, (60, 60, 60), .0002, 9, .002, .3); z += .0120
    slab("fondant", hw * .995, hd * .985, .0030, glaze(), z - .0005, seed, .0009, (50, 50, 30), .0002, 10, .0014); z += .0027
    many("feather", [sweep(vec(np.linspace(-.043, .043, 90), (y + .0030 * np.sin(np.linspace(0, 1, 90) * TAU * 4.5 + (0 if j % 2 else 3.1))), z + .0001 + 0 * np.linspace(0, 1, 90)), np.full(90, .0008), rag=0, sides=8) for j, y in enumerate(np.linspace(-.019, .019, 6))], ganache())
    s = ck.strawberry("garnish", .020, seed + 3); s.location = (.026, .002, z + .0075); s.rotation_euler = (.4, -.25, .6 + seed); q = ck.p_kiss(.009, .012, seed, 7); many("rosette", [place(q, (.017, -.001, z - .0005))], cream("#fdf3ea")); return group("napoleon", b)


def eclair(seed=0):
    b = set(bpy.data.objects); m = baked("Choux", "#e9bd77", "#c47a2c", "#70360f", .5, .6, .15); lo = dough("lower", .062, .0205, .019, m, seed, .13, 60, 3.2, nu=300)
    n = 11; many("cream", [place(ck.p_kiss(.0105, .013, seed + i, 7, 1, .45), (-.050 + .010 * i, (.006 if i % 2 else -.006), .0125), (0, 0, i)) for i in range(n)], cream("#fbeec9")); hi = dough("upper", .062, .0205, .021, m, seed + 9, .12, 55, 3.2, nu=300, z0=.0225)
    a = np.linspace(0, TAU, 260, endpoint=False)[:, None]; t = np.linspace(0, 1, 60)[None]; e = (np.abs(np.cos(a)) ** 3.2 + np.abs(np.sin(a)) ** 3.2) ** (-1 / 3.2); lim = .86 + .10 * noise(vec(np.cos(a) * 2.2, np.sin(a) * 2.2, seed), seed, 2); r = t * lim; x, y = np.cos(a) * e * r * .060, np.sin(a) * e * r * .0195
    z = .0225 + .021 * np.sin(np.arccos(np.clip(r ** (1 / .62), 0, 1))) ** .85 + .0022 * np.clip((1 - t) * 14, 0, 1) ** .5; mesh("icing", vec(x, y, z).reshape(-1, 3), grid_faces(260, 60, True), ganache())
    if seed % 2: many("lines", [sweep(vec(np.linspace(-.05, .05, 160), .009 * np.sin(np.linspace(0, 1, 160) * TAU * 8), .0463 - 0.0025 * np.abs(np.sin(np.linspace(0, 1, 160) * TAU * 8)) - .004 * np.linspace(-1, 1, 160) ** 6), np.full(160, .0009), rag=0, sides=8)], cream("#fdf3ea", .3))
    return group("eclair", b)


def cannoli(seed=0):
    b = set(bpy.data.objects); nu, nv = 260, 180; u = np.linspace(-.35, TAU + .15, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; m = baked("Cannoli shell", "#e6b871", "#b8702a", "#6d3510", .45, .7, .1); bl = noise(vec(np.cos(u) * 2.2 + seed, np.sin(u) * 2.2, v * 5), seed, 2); r = .0150 + .0009 * (u / TAU) + .0016 * np.clip(bl, -.1, 1) + .0008 * noise(vec(u * 6, v * 24, seed), seed, 2)
    L = .052 * (1 - .10 * np.cos(u * 1.0)) + .0015 * noise(vec(u * 5, 0, seed), seed); P = vec(v * L, r * np.cos(u), .0168 + r * np.sin(u)); o = paint(mesh("shell", P.reshape(-1, 3), grid_faces(nu, nv), m), .45 + .7 * bl); o.modifiers.new("s", "SOLIDIFY").thickness = .0014
    many("filling", [place(ck.p_rosette(.0165, seed + (s > 0)), (s * .045, 0, .0168), (0, s * math.pi / 2, 0), .95) for s in (-1, 1)] + [place(ck.p_ball(.0135, 24), (s * .043, 0, .0168)) for s in (-1, 1)], cream("#fbf4e6")); rnd = np.random.default_rng(seed)
    pts = [(s * (.052 + rnd.uniform(-.002, .001)), .0115 * r * math.cos(q), .0168 + .0115 * r * math.sin(q)) for s in (-1, 1) for r, q in zip(np.sqrt(rnd.uniform(0, 1, 16)), rnd.uniform(0, 6.3, 16))]; scatter("chips", pts, .0021, ganache(), seed, 1.2, 1.5); sugar([o], 1, 1, 1400, seed); return group("cannoli", b)


def cinnamon_roll(seed=0):
    b = set(bpy.data.objects); nu, nv = 420, 190; a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; t = np.linspace(0, 1, nv)[None]; R, h = .046, .034; side = .30; turns = 3.6
    top = np.clip((t - side) / (1 - side), 0, 1); r = np.where(t < side, 1, 1 - top) * R; f = (r / R * turns - a / TAU + seed * .3) % 1; g = np.exp(-((np.minimum(f, 1 - f)) / .085) ** 2) * np.clip((R - r) / .003 + .3, 0, 1); z = np.where(t < side, h * .70 * t / side, h * (.70 + .30 * np.sin(np.clip(top * 1.5, 0, 1) * math.pi / 2)))
    r2 = r * (1 + .035 * np.cos(a - 1.1)) + np.where(t < side, .004 * np.sin(np.clip(t / side, 0, 1) * math.pi) , 0); P = vec(r2 * np.cos(a), r2 * np.sin(a), z); n1 = noise(P * 70 + seed * 5, seed, 3); P[..., 2] += (n1 * .0016 + .0030 * np.sin(f * math.pi) - g * .0085) * (t > side * .9); P[..., :2] *= (1 + n1 * .03)[..., None]
    o = paint(mesh("roll", P.reshape(-1, 3), grid_faces(nu, nv, True), baked("Sweet dough", "#f0d2a0", "#cf8f45", "#6b3212", .5, .4, .2)), np.clip(.30 + .5 * n1 + g * .9 + .25 * np.sin(f * math.pi) * (t > side), 0, 1))
    s = np.linspace(0, 1, 420); x = .037 * (s * 2 - 1); y = .034 * np.sin(s * TAU * 3.5) * np.sqrt(np.clip(1 - (s * 2 - 1) ** 2, .04, 1)); zz = over([o], x, y); many("glaze", [sweep(vec(x, y, zz + .0006), .0026 * (1 + .4 * noise(vec(s * 30, seed, 0), seed)), rag=0, sides=16)], glaze()); return group("cinnamon_roll", b)


def danish(seed=0, fruit=0):
    b = set(bpy.data.objects); nu, nv = 300, 130; a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; t = np.linspace(0, 1, nv)[None]; rim = np.exp(-((t - .74) / .17) ** 2); w = .047 * (1 + .06 * np.cos(a * 4)); r = np.sin(np.clip(t * 1.0, 0, 1) * math.pi / 2) ** 1.0; r = np.where(t < .86, t / .86, 1 + .02 * np.sin((t - .86) / .14 * math.pi)); e = (np.abs(np.cos(a)) ** 3.4 + np.abs(np.sin(a)) ** 3.4) ** (-1 / 3.4)
    z = .010 + .017 * rim * (1 + .18 * noise(vec(np.cos(a) * 3, np.sin(a) * 3, seed), seed, 2)); z = np.where(t > .86, z * (1 - ((t - .86) / .14) ** 1.6), z); P = vec(np.cos(a) * e * r * w, np.sin(a) * e * r * w, z); lay = noise(vec(np.cos(a) * 5, np.sin(a) * 5, z * 900 + r * 60), seed, 2); P[..., :2] *= (1 + .028 * lay * (t > .6))[..., None]; P[..., 2] = np.maximum(0, P[..., 2] + .0011 * lay * (t > .35) * (t < .95))
    paint(mesh("pastry", P.reshape(-1, 3), grid_faces(nu, nv, True), baked("Danish dough", "#efc987", "#c97f30", "#74390f", .42, .45, .35)), .35 + .45 * rim + .35 * lay)
    slab("cheese", .031, .031, .006, cream("#fdf1cf", .3), .0105, seed, .0012, (60, 60, 40), .0012, 3, .003); rnd = np.random.default_rng(seed)
    if fruit == 2:  # blueberries
        for i in range(8): q = 0 if i == 0 else TAU * i / 7; rr = 0 if i == 0 else .0165; B = ck.p_ball(.0068 * rnd.uniform(.88, 1.1), 40); V = B[0].copy(); top = V[:, 2] > .0056; V[top, 2] -= .0018; o = mesh("blueberry", V, B[1], _solid("Blueberry", "#2b3357", .42, .3, 500, .4, Coat_Weight=.15)); o.location = (rr * math.cos(q), rr * math.sin(q), .0205 + (.002 if i == 0 else 0)); o.rotation_euler = (rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), 0)
    else:
        for i in range(9): q = TAU * i / 8; rr = 0 if i == 8 else .0165; B = ck.p_ball(.0082 * rnd.uniform(.85, 1.1), 36); V = B[0] * (1 + .10 * noise(B[0] * 190, seed + i, 2))[:, None]; o = mesh("fruit", V, B[1], jam("Cherry", "#8f0b16") if fruit == 0 else jam("Apple", "#d99a3c")); o.location = (rr * math.cos(q), rr * math.sin(q), .0165)
    s = np.linspace(0, 1, 300); x = .037 * (s * 2 - 1); y = .034 * np.sin(s * TAU * 5) * np.sqrt(np.clip(1.05 - (s * 2 - 1) ** 2, 0, 1)); zz = np.maximum(over([o for o in bpy.data.objects if o not in b and o.name.startswith("pastry")], x, y), .021 * (np.hypot(x, y) < .024)); many("glaze", [sweep(vec(x, y, zz + .0004), .0013 * (1 + .4 * noise(vec(s * 40, seed, 0), seed)), rag=0, sides=12)], glaze()); return group("danish", b)


def cookie(kind=0, seed=0):
    b = set(bpy.data.objects); rnd = np.random.default_rng(seed * 7 + kind); R = .040 * rnd.uniform(.95, 1.06)
    if kind == 0:  # chocolate chip
        o = dough("cookie", R, R * rnd.uniform(.94, 1), .0135, baked("Cookie", "#e4b878", "#bd7c37", "#7c4417", .7, .8), seed, .20, 95, 2, .2, (.15, .7), .18); pts = [(r * math.cos(q), r * math.sin(q)) for r, q in zip(np.sqrt(rnd.uniform(0, 1, 15)) * R * .82, rnd.uniform(0, 6.3, 15))]
        for i, (x, y) in enumerate(pts): z = over([o], np.full(8, x), np.full(8, y))[4]; q = dough("chip", .0052 * rnd.uniform(.7, 1.15), .0046, .0062, ganache(), seed * 20 + i, .22, 260, 2.6, .1, nu=40, nv=26); q.location = (x, y, z - .0032); q.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, 6))
    elif kind == 1:  # oatmeal: a rubble of flakes
        o = dough("cookie", R, R, .0145, baked("Oat cookie", "#dcb47c", "#a8733c", "#6b3f1a", .8, 1.0), seed, .42, 150, 2, .2, (.1, .75), .0); V = np.array([tuple(v.co) for v in o.data.vertices]); V = V[V[:, 2] > .006]; F = []
        for i in rnd.integers(0, len(V), 150): B = ck.p_ball(.0030, 10); F.append(place((B[0] * (1.5, 1, .28), B[1]), V[i], (rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), rnd.uniform(0, 6)), rnd.uniform(.7, 1.2)))
        many("oats", F, _solid("Oats", "#e2c696", .75, .4, 700, .2)); scatter("raisins", V[rnd.integers(0, len(V), 11)], .0058, _solid("Raisin", "#2f1712", .45, .6, 600, .3), seed, 1.3, .6)
    elif kind == 2: o = dough("cookie", R, R, .0125, baked("Snickerdoodle", "#efcf98", "#cf9850", "#8a5120", .85, .6), seed, .10, 75, 2, .2, (.12, .55), .34); sugar([o], 1, 1, 1500, seed, _solid("Cinnamon sugar", "#b6733a", .6, 0, 300, .35), .0007)
    elif kind == 3:  # peanut butter, fork-pressed
        o = dough("cookie", R, R, .0135, baked("Peanut cookie", "#dfae68", "#b97f3a", "#7c4a1a", .75, .8), seed, .10, 85, 2, .2, (.15, .6), .06, shape=lambda P, a, rr, zz: P - vec(0, 0, 1) * (.0030 * np.clip(np.maximum(np.cos(P[..., 0] * 850), np.cos(P[..., 1] * 850)) - .2, 0, 1) * (zz > .55) * (np.hypot(P[..., 0], P[..., 1]) < R * .72))[..., None])
    else:  # thumbprint with raspberry
        o = dough("cookie", R * .82, R * .82, .017, baked("Shortbread", "#f3dcae", "#d9a862", "#a06a2c", .7, .5), seed, .11, 80, 2, .2, (.08, .5), .12, shape=lambda P, a, rr, zz: P - vec(0, 0, 1) * (.0085 * np.exp(-(np.hypot(P[..., 0], P[..., 1]) / .014) ** 4) * (zz > .3))[..., None]); q = dough("jam", .0145, .0145, .0062, jam("Raspberry", "#a10f2a"), seed + 3, .12, 200, 2, .1, nu=90, nv=50); q.location.z = .0075
    return group("cookie", b)


def square(kind=0, seed=0):
    b = set(bpy.data.objects); w = .026
    if kind == 0: slab("fudge", w, w, .024, _solid("Fudge", "#3b1d11", .42, .35, 260, .16, Subsurface_Weight=.05), 0, seed, .0011, (120, 120, 120), .0008, 12, .0016)
    elif kind == 1: slab("peanut", w, w, .017, baked("Buckeye", "#e2b26a", "#cd9549", "#a56f2c", .8, .9), 0, seed, .0016, (210, 210, 210), .0004, 12, .0008, .35); slab("chocolate", w * 1.004, w * 1.004, .0080, ganache(), .0166, seed + 2, .0008, (70, 70, 50), .0007, 12, .0022)
    else:
        o = slab("brownie", w, w, .022, ck.sponge("#3a1b0e", "#180904"), 0, seed, .0020, (230, 230, 230), .0010, 12, .0010); q = slab("skin", w * .995, w * .995, .0022, _solid("Brownie skin", "#5a3220", .35, .5, 180, .2, Coat_Weight=.2), .0212, seed + 4, .0016, (90, 90, 60), .0010, 12, .0006); rnd = np.random.default_rng(seed); scatter("nuts", [(rnd.uniform(-.02, .02), rnd.uniform(-.02, .02), .0238) for _ in range(9)], .0060, _solid("Walnut", "#b07c49", .6, .8, 300, .35), seed, 1.3, .8)
    return group("square", b)


# ------------------------------------------------------------------ pies in clear domes, dessert cups
def pie(kind=0, seed=0, dome=True):
    b = set(bpy.data.objects); R = .106; nu = 540; a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; m = baked("Pie crust", "#ecc88c", "#cb8a40", "#7e4318", .6, .6); n = 34; wv = np.cos(a * n); prof = [(.0, .002), (.72, .002), (.80, .006), (.90, .024), (.95, .031), (1.0, .034), (1.045, .0355), (1.07, .033), (1.075, .029), (1.05, .0265), (.985, .025), (.86, .000), (0, 0)]
    r = np.array([p[0] for p in prof]); z = np.array([p[1] for p in prof]); s = np.linspace(0, len(prof) - 1, 110); r, z = np.interp(s, range(len(r)), r)[None], np.interp(s, range(len(z)), z)[None]; k = np.clip((r - .93) / .1, 0, 1) * (z > .02)
    P = vec(np.cos(a) * r * R * (1 + .020 * wv * k), np.sin(a) * r * R * (1 + .020 * wv * k), z + .0034 * np.cos(a * n + .9) * k); q = noise(P * 90, seed, 3); P += (P * (.02 * q * k)[..., None]); paint(mesh("crust", P.reshape(-1, 3), grid_faces(nu, 110, True), m), .30 + .35 * k + .5 * q)
    tin = _solid("Foil tin", "#c9c9c9", .28, .9, 90, .1, metal=1.0); mesh("tin", (vec(np.cos(a) * np.array([[0, .885, .97, 1.03]]) * R, np.sin(a) * np.array([[0, .885, .97, 1.03]]) * R, np.array([[-.0008, -.0008, .0215, .0235]]) + 0 * a)).reshape(-1, 3), grid_faces(nu, 4, True), tin)
    t = np.linspace(0, .965, 150)[None]; X, Y = np.cos(a) * t * R, np.sin(a) * t * R; rr = np.hypot(X - .03, Y + .05); an = np.arctan2(Y + .05, X - .03); swirl = noise(vec(rr * 40, an * 2.2, seed), seed, 3); ledge = (rr * 46 + noise(vec(X, Y, 0) * 22, seed + 1, 2) * 1.6) % 1; rnd = np.random.default_rng(seed)
    if kind in (0, 1, 5):  # cream-topped: chocolate drizzle, toasted coconut, or key lime with rosettes
        dom = .030 + .009 * (1 - (t / .965) ** 4) + .0030 * swirl + .0022 * ledge ** 3; col = "#fdf9f0" if kind < 5 else "#e6e9a4"; f = mesh("cream", vec(X, Y, dom).reshape(-1, 3), grid_faces(nu, 150, True), cream(col, .4))
        if kind == 0:
            u = np.linspace(0, 1, 420); x = .082 * (u * 2 - 1); y = .070 * np.sin(u * TAU * 4.5); drizzle(lambda _: vec(x, y, over([f], x, y) + .0007), 420, .0022, ganache(), seed=seed)
            for i in range(9): q = TAU * i / 9 + .2; x0, y0 = .080 * math.cos(q), .080 * math.sin(q); c = mesh("cup", vec(np.array([[0, .0105, .0085, 0]]) * np.cos(a) * (1 + .06 * np.cos(a * 12)), np.array([[0, .0105, .0085, 0]]) * np.sin(a) * (1 + .06 * np.cos(a * 12)), np.array([[.0095, .0095, 0, 0]]) + 0 * a).reshape(-1, 3), grid_faces(nu, 4, True)[:, ::-1], ganache()); c.location = (x0, y0, .037); c.rotation_euler = (rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 0)
        elif kind == 1:
            n2 = 1100; q = rnd.uniform(0, 6.283, n2); r2 = np.sqrt(rnd.uniform(0, 1, n2)) * .094; z2 = .030 + .009 * (1 - (r2 / .102) ** 4) + .0032
            for w, c in (("Coconut pale", "#f6ead0"), ("Coconut toast", "#c98a45")): i = rnd.uniform(0, 1, n2) < (.6 if "pale" in w else .4); scatter(w, np.stack([r2 * np.cos(q), r2 * np.sin(q), z2], -1)[i], .0009, _solid(w, c, .7, .2, 500, .2), seed + len(w), 5.5, .45)
        else: many("rosettes", [place(ck.p_rosette(.0170, i), (.080 * math.cos(TAU * i / 10), .080 * math.sin(TAU * i / 10), .0335)) for i in range(10)], cream("#fdf9f0")); scatter("zest", [(.05 * r_ * math.cos(q_), .05 * r_ * math.sin(q_), .0418) for r_, q_ in zip(rnd.uniform(0, 1, 70), rnd.uniform(0, 6.3, 70))], .0008, _solid("Zest", "#7fa331", .5), seed, 4, .4)
    elif kind in (2, 3):  # crumb-topped: blueberry or apple
        mesh("fruit", vec(X, Y, .026 + .0030 * swirl).reshape(-1, 3), grid_faces(nu, 150, True), jam("Blueberry pie", "#2c1030") if kind == 2 else jam("Apple pie", "#b9762b")); lump = noise(vec(X, Y, 0) * 150, seed, 3); patch = noise(vec(X, Y, 3) * 42, seed + 4, 2); H = .024 + .010 * np.clip(patch * 1.5 + .62, 0, 1) ** .6 + .0045 * lump
        paint(mesh("streusel", vec(X, Y, H).reshape(-1, 3), grid_faces(nu, 150, True), baked("Streusel", "#e6bd7c", "#c08643", "#7a441b", .85, 1.0)), .35 + .55 * lump + .1 * patch); q = rnd.uniform(0, 6.3, 420); r2 = np.sqrt(rnd.uniform(0, 1, 420)) * .098
        for i in range(3): j = slice(i * 140, (i + 1) * 140); scatter("crumbs", np.stack([r2[j] * np.cos(q[j]), r2[j] * np.sin(q[j]), .0365 + rnd.uniform(-.002, .003, 140)], -1), .0044 + .0010 * i, _solid(f"Crumb{i}", ("#d9a862", "#c18b48", "#9c642c")[i], .85, .8, 500, .25), seed + i, 1.2, 1.5)
    else:  # cherry lattice
        mesh("gel", vec(X, Y, .0265 + .002 * swirl).reshape(-1, 3), grid_faces(nu, 150, True), jam("Cherry pie", "#7f0a14")); B = ck.p_ball(.0088, 26); C = []
        for i in range(95): q = i * 2.39996; r2 = .097 * math.sqrt((i + .5) / 95); C.append(place((B[0] * (1 + .08 * noise(B[0] * 180, i))[:, None], B[1]), (r2 * math.cos(q), r2 * math.sin(q), .0272 + rnd.uniform(-.001, .001)), (i, i, 0), rnd.uniform(.9, 1.1)))
        many("cherries", C, jam("Cherry pie", "#7f0a14"))
        for d in (0, 1):
            for i, y in enumerate(np.linspace(-.078, .078, 6)):
                L = math.sqrt(.100 ** 2 - y * y); u = np.linspace(-1, 1, 200)[:, None]; v = np.linspace(-1, 1, 18)[None]; weave = .0024 * np.sin(u * L / .0312 * math.pi + (i + d) * math.pi); zz = .0375 + weave + .0024 * np.sqrt(np.clip(1 - v ** 2, 0, 1)) - .0065 * np.abs(u) ** 9; x = u * L; yy = y + v * .0072 * (1 + .05 * noise(vec(u * 9, i, d), seed)); Q = vec(x, yy, zz) if d == 0 else vec(yy, x, zz); nn = noise(Q * 120, seed + i, 2); Q[..., 2] += nn * .0006; o = paint(mesh("lattice", Q.reshape(-1, 3), grid_faces(200, 18) if d == 0 else grid_faces(200, 18)[:, ::-1], m), .35 + .4 * nn + .25 * np.sqrt(np.clip(1 - v ** 2, 0, 1))); o.modifiers.new("s", "SOLIDIFY").thickness = .0024
    if dome:  # hinged clear container with ribs
        rib = np.cos(a * 52); pr = np.array([(1.12, .004), (1.19, .012), (1.225, .026), (1.25, .028), (1.25, .031), (1.20, .034), (1.15, .050), (1.05, .058), (.80, .0605), (.76, .058), (.72, .0605), (.0, .0615)]); s = np.linspace(0, 11, 80); r = np.interp(s, range(12), pr[:, 0])[None]; z = np.interp(s, range(12), pr[:, 1])[None]; w = np.clip(1 - np.abs(r - 1.19) / .09, 0, 1); V = vec(np.cos(a) * R * r * (1 + .013 * rib * w), np.sin(a) * R * r * (1 + .013 * rib * w), z + 0 * a); mesh("dome", V.reshape(-1, 3), grid_faces(nu, 80, True), plastic()); mesh("tray", vec(np.cos(a) * R * np.array([[0, 1.1, 1.12, 1.24, 1.26]]), np.sin(a) * R * np.array([[0, 1.1, 1.12, 1.24, 1.26]]), np.array([[-.0025, -.0025, .003, .0265, .0265]]) + 0 * a).reshape(-1, 3), grid_faces(nu, 5, True), _solid("Black tray", "#111113", .25, 0, 200, .05))
    return ck.group("pie", b, .003 if dome else .001)


def dessert_cup(kind=0, seed=0):
    b = set(bpy.data.objects); nu = 160; a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; H = .088; rad = lambda z: .0275 + .0125 * z / H; z = 0.003
    layers = ((("#4a2413", 0, .016), ("#fdf3dc", 1, .016), ("#6b4022", 1, .015), ("#fdf3dc", 1, .018)), (("#d9a862", 0, .013), ("#dfe4a0", 1, .026), ("#fdf9f0", 1, .024)), (("#edcf93", 0, .017), ("#a10f2a", 2, .009), ("#fdf3ea", 1, .015), ("#edcf93", 0, .013), ("#a10f2a", 2, .009)))[kind % 3]
    for i, (c, w, h) in enumerate(layers):
        s = np.linspace(0, 1, 26)[None]; m = ck.sponge(c, "#1f0d07" if c == "#4a2413" else "#b98743") if w == 0 else cream(c, .4) if w == 1 else jam("Raspberry", c); e0 = .0016 * noise(vec(np.cos(a) * 3, np.sin(a) * 3, i), seed, 2); e1 = .0016 * noise(vec(np.cos(a) * 3, np.sin(a) * 3, i + 1), seed, 2); zz = z + e0 * (1 - s) + (h + e1) * s; r = rad(zz) - .0010 - .0009 * (w == 0) * np.abs(noise(vec(np.cos(a) * 9, np.sin(a) * 9, zz * 260), seed + i, 2)); V = np.concatenate([vec(0 * a, 0 * a, z + 0 * a), vec(r * np.cos(a), r * np.sin(a), zz), vec(0 * a, 0 * a, z + h + 0 * a)], 1); mesh("layer", V.reshape(-1, 3), grid_faces(nu, 28, True), m); z += h
    many("swirl", [place(ck.p_rosette(.026, seed), (0, 0, z - .003), s=1.05), place(ck.p_kiss(.016, .022, seed, 7), (0, 0, z + .004))], cream("#fdf9f0"))
    if kind % 3 == 2: s = ck.strawberry("top", .020, seed); s.location = (.004, 0, z + .030); s.rotation_euler = (0, 1.1, seed)
    else: scatter("shavings", [(.017 * math.sqrt(i / 26) * math.cos(i * 2.4), .017 * math.sqrt(i / 26) * math.sin(i * 2.4), z + .017 - .012 * math.sqrt(i / 26)) for i in range(26)], .0016, ganache() if kind % 3 == 0 else _solid("Zest", "#7fa331", .5), seed, 3.2, 1.2)
    pr = np.array([(0, 0), (.0275, 0), (.0275 + .0125 * .97, H * .97), (.0402, H), (.0418, H + .0008), (.0418, H - .0012)]); mesh("cup", vec(np.cos(a) * pr[:, 0][None], np.sin(a) * pr[:, 0][None], pr[:, 1][None] + 0 * a).reshape(-1, 3), grid_faces(nu, 6, True), plastic())
    t = np.linspace(0, 1, 40)[None]; mesh("lid", vec(np.cos(a) * .0415 * np.cos(t * 1.45) ** .55, np.sin(a) * .0415 * np.cos(t * 1.45) ** .55, H + .040 * np.sin(t * 1.5)).reshape(-1, 3), grid_faces(nu, 40, True), plastic()); return group("dessert_cup", b)


def loaf(kind=0, seed=0, bag=True):
    """Tin loaf, long side front to back, in a tied bag"""
    b = set(bpy.data.objects); pal = (("Bread crust", "#e8bd78", "#bf7a32", "#7d3f14"), ("Rye crust", "#8a5a34", "#5f3518", "#33190a"), ("Wheat crust", "#c99250", "#9a5c26", "#5e3010"))[kind % 3]; m = baked(*pal, .5, .35, .12)
    def shape(P, a, rr, zz): Q = P.copy(); k = np.clip(zz - .50, 0, 1) * 2; Q[..., 0] *= 1 + .12 * np.sin(np.clip(zz, 0, 1) * math.pi) ** 2 + .07 * k * (1 - k); Q[..., 1] *= 1 + .03 * k; return Q
    o = dough("loaf", .054, .108, .118, m, seed, .035, 24, 5.5, .12, (.25, .95), 0, 260, 170, shape=shape); rnd = np.random.default_rng(seed)
    if kind == 2: sugar([o], 1, 1, 500, seed, _solid("Oats", "#e2c696", .75, .4, 700, .2), .0032)
    if bag:
        nu, nv = 260, 200; a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; v = np.linspace(0, 1, nv)[None]; y = -.150 + .262 * v; e = (np.abs(np.cos(a)) ** 4 + np.abs(np.sin(a)) ** 4) ** (-1 / 4); k = np.interp(v, [0, .06, .095, .115, .16, .24, .5, .93, .985, 1], [.34, .22, .085, .085, .42, .98, 1.0, .98, .80, .0]); wr = noise(vec(np.cos(a) * 2.6, np.sin(a) * 2.6, v * 7 + seed), seed, 3); pl = np.sin(a * 13 + wr * 5) * np.exp(-((v - .12) / .10) ** 2)
        x = np.cos(a) * e * .0625 * k * (1 + .035 * wr + .16 * pl); z = .062 + np.sin(a) * e * .0665 * k * (1 + .035 * wr + .16 * pl) - .035 * np.exp(-(v / .16) ** 2); z = np.maximum(z, .0006); mesh("bag", vec(x, y + .004 * wr, z).reshape(-1, 3), grid_faces(nu, nv, True), bag_mat()); t = np.linspace(0, TAU, 40)
        many("tie", [sweep(vec(.0075 * np.cos(t), np.full(40, -.1225), .0445 + .0075 * np.sin(t)), np.full(40, .0016), rag=0, sides=10)], _solid("Twist tie", "#c22a3c", .4))
    return group("loaf", b)


def pound(kind=0, seed=0):
    """Loaf cake in a ribbed clear box: 0 lemon blueberry, 1 cinnamon bread, 2 orange cranberry"""
    b = set(bpy.data.objects); m = baked(*(("Lemon loaf", "#f0cf86", "#c98a35", "#7f4518"), ("Cinnamon loaf", "#c48a4c", "#8a5020", "#4a260e"), ("Orange loaf", "#e6a95a", "#b36a22", "#6c3510"))[kind % 3], .6, .7, .1); rnd = np.random.default_rng(seed + kind)
    o = dough("cake", .047, .098, .062, m, seed, .09, 60, 5, .10, (.2, .85), .10, 260, 150, z0=.004, shape=lambda P, a, rr, zz: P * vec(1 + .10 * zz, 1 + .03 * zz, 1 + 0 * zz)); V = np.array([tuple(v.co) for v in o.data.vertices]); T = V[V[:, 2] > .054]
    if kind == 1: sugar([o], 1, 1, 2600, seed, _solid("Cinnamon sugar", "#b6733a", .6, 0, 300, .35), .0008)
    else:
        i = rnd.integers(0, len(T), 26); many("fruit", [place(ck.p_ball(.0052 * rnd.uniform(.7, 1.2), 14), T[j] - (0, 0, .002)) for j in i], jam("Blueberry pie", "#2c1030") if kind == 0 else jam("Cranberry", "#8d1020"))
        s = np.linspace(0, 1, 420); y = .084 * (s * 2 - 1); x = .036 * np.sin(s * TAU * 9); z = over([o], x, y); many("glaze", [sweep(vec(x, y, z + .0006), .0024 * (1 + .5 * noise(vec(s * 40, seed, 0), seed)), rag=0, sides=12)], glaze())
    nu = 520; a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; e = (np.abs(np.cos(a)) ** 7 + np.abs(np.sin(a)) ** 7) ** (-1 / 7); rib = np.cos(a * 70); pr = np.array([(0, .0), (.90, .0), (.93, .004), (1.0, .036), (1.10, .038), (1.10, .042), (1.0, .044), (.94, .084), (.88, .088), (.60, .088), (.57, .0855), (0, .0855)]); s = np.linspace(0, 11, 90); r = np.interp(s, range(12), pr[:, 0])[None]; z = np.interp(s, range(12), pr[:, 1])[None]; k = np.clip(1 - np.abs(r - .96) / .05, 0, 1) * .014 * rib
    mesh("clamshell", vec(np.cos(a) * e * .060 * r * (1 + k), np.sin(a) * e * .112 * r * (1 + k * .5), z + 0 * a).reshape(-1, 3), grid_faces(nu, 90, True), plastic()); return group("pound", b)


ITEMS = dict(cream_puff=cream_puff, napoleon=napoleon, eclair=eclair, cannoli=cannoli, cinnamon_roll=cinnamon_roll, danish=danish, danish_apple=lambda s=0: danish(s, 1), danish_blue=lambda s=0: danish(s, 2), **{f"cookie{k}": (lambda s=0, k=k: cookie(k, s)) for k in range(5)}, **{f"square{k}": (lambda s=0, k=k: square(k, s)) for k in range(3)}, **{f"pie{k}": (lambda s=0, k=k: pie(k, s)) for k in range(6)}, **{f"cup{k}": (lambda s=0, k=k: dessert_cup(k, s)) for k in range(3)}, **{f"pound{k}": (lambda s=0, k=k: pound(k, s)) for k in range(3)}, **{f"loaf{k}": (lambda s=0, k=k: loaf(k, s)) for k in range(3)})
