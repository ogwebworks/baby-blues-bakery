"""Cake designer parts: every piece of a cake rendered on its own, in white, so the page can colour and stack them.
    python designer.py <out folder> <size> <samples> [shape ...]
For each shape: stage (stand and floor shadow), body (smooth, rustic), and for every extra its own picture
plus a grey one of the shadow it throws on the icing.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import cakes as ck, storefront as st
from cakes import vec, noise, place, many, mesh, cream, _solid, grid_faces, TAU, FRONT

WHITE = "#fbfaf7"


def square(n=900):
    t = np.linspace(0, TAU, n, endpoint=False); p = 7.0; c, s = np.cos(t), np.sin(t); r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); q = np.stack([r * c, r * s], -1) * .90; a = .42
    return q @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])


def slab(n=900):
    t = np.linspace(0, TAU, n * 4, endpoint=False); p = 9.0; c, s = np.cos(t), np.sin(t); r = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); q = np.stack([r * c, r * s * .70], -1); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[q, q[:1]], axis=0), axis=1))]; u = np.linspace(0, d[-1], n, endpoint=False); q = np.r_[q, q[:1]]; q = np.stack([np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])], -1); a = .16
    return q @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])


SHAPES = dict(round1=(ck.circle, ((.105, .105),)), round2=(ck.circle, ((.118, .100), (.076, .088))), round3=(ck.circle, ((.122, .092), (.090, .086), (.059, .080))), heart=(ck.heart, ((.112, .082),)), square=(square, ((.108, .098),)), sheet=(slab, ((.150, .066),)))


def along(o, inset, step):
    """Even steps round an outline: point, outward direction, travel direction"""
    nn = ck.outward(o); c = np.r_[o, o[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; n = int(round(s[-1] / step)); out = []
    for i in range(n): k = int(np.searchsorted(s, s[-1] * i / n)) % len(o); p = o[k] - nn[k] * inset; out.append((p, math.atan2(nn[k][1], nn[k][0])))
    return out


def group(name, fn):
    b = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in b]


def drip_mesh(o, H, mat, seed=3):
    n = len(o); nn = ck.outward(o); rnd = np.random.default_rng(seed); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[o, o[:1]], axis=0), axis=1))]; tot = s[-1]; s = s[:-1]; L = .007 + .002 * noise(vec(o[:, 0] * 50, o[:, 1] * 50, 0), 3, 2); at = 0
    while at < tot - .012: d = np.abs((s - at + tot / 2) % tot - tot / 2); L = np.maximum(L, rnd.uniform(.016, min(.055, H * .6)) * np.exp(-(d / rnd.uniform(.0040, .0050)) ** 4)); at += rnd.uniform(.016, .026)
    top = np.linspace(0, 1, 70); dn = np.linspace(0, 1, 60)[1:]; V = np.zeros((n, 129, 3)); rim = o - nn * .004; P = rim[:, None] * top[None, :, None]; V[:, :70, :2] = P; V[:, :70, 2] = H + .0026 + .0004 * noise(vec(P[..., 0], P[..., 1], 0) * 40, 2)
    d = dn[None] * (L[:, None] + .006); corner = np.clip(d / .006, 0, 1) * math.pi / 2; body = np.clip(d - .006, 0, 1); left = np.clip(L[:, None] - body, 0, 1); th = .0028 * np.clip(left / .0016, 0, 1) ** .5 + .0014 * np.exp(-((left - .004) / .004) ** 2) * (L[:, None] > .013)
    off = np.sin(corner) * .004 + th * np.sin(corner); V[:, 70:, :2] = rim[:, None] + nn[:, None] * off[..., None]; V[:, 70:, 2] = H - .004 + .0066 * np.cos(corner) - body; return mesh("drip", V.reshape(-1, 3), grid_faces(n, 129, True), mat)


def build(shape):
    """Everything that can go on one shape, as named lists of objects"""
    fn, tiers = SHAPES[shape]; unit = fn(); W = cream(WHITE); P = {}; R0 = tiers[0][0]; lift = .0034; z = lift; levels = []
    for R, H in tiers: levels.append((unit * R, R, H, z)); z += H
    top = z; oT, RT, HT, zT = levels[-1]
    P["stand"] = group("stand", lambda: ck.base(R0 + .016, None, unit[::3]) if shape == "sheet" else (st.cakestand(dict(china=ck._solid("China", "#f6f3ec", .12, 0, 200, .01, Coat_Weight=.5)), 0, 0, -.092, R0 + .032, .092), ck.base(R0 + .012, None, unit[:: max(1, len(unit) // 300)] if shape in ("heart", "square") else None)))
    P["smooth"] = group("smooth", lambda: [ck.iced(f"s{i}", unit, R, H, W, 11 + i * 7, .78, z0) for i, (o, R, H, z0) in enumerate(levels)])
    P["rustic"] = group("rustic", lambda: [ck.iced(f"r{i}", unit, R, H, W, 31 + i * 7, 2.3, z0) for i, (o, R, H, z0) in enumerate(levels)])
    def shells():
        K = [ck.p_shell(.0074, i) for i in range(9)]; q = []
        for i, (o, R, H, z0) in enumerate(levels):
            for zz, ins in ((z0, -.0045),) + (((z0 + H - .0005, .0065),) if i == len(levels) - 1 else ()): q += [place(K[j % 9], (*p, zz), (0, 0, a + math.pi / 2)) for j, (p, a) in enumerate(along(o, ins, .0150))]
        many("shells", q, W)
    def beads():
        q = []
        for i, (o, R, H, z0) in enumerate(levels):
            for zz, ins, r in ((z0 + .0042, -.0036, .0050),) + (((z0 + H + .0036, .0055, .0046),) if i == len(levels) - 1 else ()): b = ck.p_ball(r, 26); q += [place(b, (*p, zz)) for p, a in along(o, ins, r * 2.02)]
        many("beads", q, W)
    def ruffle():
        K = [ck.p_rosette(.0112, i) for i in range(9)]; q = []
        for i, (o, R, H, z0) in enumerate(levels):
            q += [place(K[j % 9], (p[0], p[1], z0 + .011), (0, math.pi / 2, a)) for j, (p, a) in enumerate(along(o, -.0004, .0212))]
            if i == len(levels) - 1: q += [place(K[(j + 3) % 9], (*p, z0 + H), (0, 0, j)) for j, (p, a) in enumerate(along(o, .0125, .0222))]
        many("ruffle", q, W)
    P["b_shell"], P["b_bead"], P["b_rosette"] = group("a", shells), group("b", beads), group("c", ruffle)
    P["drip"] = group("drip", lambda: drip_mesh(oT, HT, _solid("Drip white", "#f7f5f0", .13, .05, 300, .02, Coat_Weight=.5, Subsurface_Weight=.05, Subsurface_Scale=.002))); [setattr(o, "location", (0, 0, zT)) for o in P["drip"]]
    P["drip_gloss"] = []  # same shape, black: only its shine
    # toppings sit round the back and sides, so writing stays clear in front
    rnd = np.random.default_rng(4); ring = [(p, a) for p, a in along(oT, .024, .0042) if abs((a - FRONT + math.pi) % TAU - math.pi) > 1.0]
    if shape == "heart": ring = [(p, a) for p, a in along(oT, .026, .0042) if p[1] > -.030]
    leaf = ck.leafgreen(); side = []  # a fall of flowers down the right front of stacked cakes
    if len(levels) > 1:
        for i in range(len(levels) - 1):
            o, R, H, z0 = levels[i]; r2 = levels[i + 1][1]
            side += [(.52 + .30 * k - .10 * i, (R + r2) / 2 + .002, z0 + H, 1, k) for k in range(3)] + [(.62 + .16 * k - .10 * i, R, z0 + H * (.74 - .26 * k), 0, k) for k in range(2 if i else 3)]
    def spread(step): k = max(1, int(round(step / .0042))); return ring[k // 2:: k]
    def flowerbed(kind):
        a, l, c = [], [], []
        for i, (p, an) in enumerate(spread(dict(rosettes=.031, roses=.041, flowers=.0195)[kind])):
            rot = (rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), rnd.uniform(0, 6)); at = (*p, top)
            if kind == "rosettes": a.append(place(ck.p_rosette(.0185 * rnd.uniform(.9, 1.08), i), at, (rot[0] * .5, rot[1] * .5, rot[2])))
            elif kind == "roses": a += [place(q, at, (rot[0], rot[1], rot[2])) for q in ck.p_rose(.0188 * rnd.uniform(.9, 1.1), i)]
            else: j = (p[0] * rnd.uniform(.86, 1.05), p[1] * rnd.uniform(.86, 1.05), top + .002); a += [place(q, j, (rot[0] * 1.8, rot[1] * 1.8, rot[2])) for q in ck.p_flower(.0145, i)]; b = ck.p_ball(.0021, 12); c.append((b[0] + np.array(j) + (0, 0, .0034), b[1]))
            if kind != "flowers" or i % 2: l += [place(ck.p_leaf(.023, i + k), (p[0] + .008 * math.cos(an + k), p[1] + .008 * math.sin(an + k), top + .0005), (0, .10, an + k * 1.1 + rnd.uniform(-.3, .3))) for k in ((-1, 1) if kind == "roses" else (rnd.choice((-1, 1)),))]
        for da, r, zz, flat, k in side:
            aa = FRONT + da; at = (r * math.cos(aa), r * math.sin(aa), zz); rot = (0, .25, aa) if flat else (0, 1.25, aa); i = 40 + k + int(zz * 900)
            if kind == "rosettes": a.append(place(ck.p_rosette(.019, i), at, (0, 0 if flat else math.pi / 2, aa)))
            elif kind == "roses": a += [place(q, at, rot) for q in ck.p_rose(.0195, i)]
            else:
                for m in (-.10, .06): b2 = ((r + .0012) * math.cos(aa + m), (r + .0012) * math.sin(aa + m), zz + m * .07); a += [place(q, b2, (0, 0 if flat else math.pi / 2, aa + m)) for q in ck.p_flower(.0145, i)]; b = ck.p_ball(.0021, 12); c.append((b[0] + np.array(b2) + ((0, 0, .0034) if flat else (.0044 * math.cos(aa), .0044 * math.sin(aa), 0)), b[1]))
            l += [place(ck.p_leaf(.023, i + m), (r * math.cos(aa + m * .12), r * math.sin(aa + m * .12), zz - .004), (0, .2 if flat else .9, aa + m * 1.2)) for m in (-1, 1)]
        many("petals", a, W); P["d_" + kind + "_fixed"] = group("l", lambda: (many("leaves", l, leaf), c and many("centres", c, ck.gold())))
    for kind in ("rosettes", "roses", "flowers"):
        g = group(kind, lambda: flowerbed(kind)); fx = P["d_" + kind + "_fixed"]; P["d_" + kind] = [o for o in g if o not in fx]
    def berries():
        for i, (p, an) in enumerate(spread(.030)):
            if i % 3 == 2: many("kiss", [place(ck.p_kiss(.0125, .021, i, 8, 1.6, .42), (*p, top), (0, 0, i))], cream("#fffaf2")); continue
            g = ck.strawberry(f"b{i}", .034, i, dip=i % 3 == 0); g.location = (*p, top + .0130); g.rotation_euler = (.4 * i, -.28, an + 2.4 + rnd.uniform(-.4, .4))
        for da, r, zz, flat, k in side:
            if flat: aa = FRONT + da; g = ck.strawberry(f"s{k}", .030, 30 + k, dip=k == 1); g.location = (r * math.cos(aa), r * math.sin(aa), zz + .012); g.rotation_euler = (k, -.2, aa + .5)
    P["d_berries_fixed"] = group("berries", berries); P["d_berries"] = []
    def confetti():
        for c, sd in zip(("#e8447a", "#f7c531", "#3bb3c4", "#7ac05a", "#f58a3c", "#ffffff"), range(6)):
            q = []; r2 = np.random.default_rng(60 + sd)
            for _ in range(46): k = r2.integers(len(oT)); f = 1 - .34 * r2.uniform(0, 1) ** 1.3; q.append((oT[k][0] * f * .97, oT[k][1] * f * .97, top + .0012))
            for o, R, H, z0 in levels:
                nn = ck.outward(o)
                for _ in range(34): k = r2.integers(len(o)); q.append((*(o[k] + nn[k] * .0008), z0 + .004 + H * .55 * r2.uniform(0, 1) ** 1.7))
            ck.scatter("confetti", q, .0015, _solid("Sprinkle " + c, c, .3), sd, 3.6, .9)
    P["d_sprinkles_fixed"] = group("confetti", confetti); P["d_sprinkles"] = []
    def candles():
        for i in range(5):
            x = (i - 2) * RT * .22; y = RT * (.36 - .05 * abs(i - 2)) - (.012 if shape == "heart" else 0); t = np.linspace(0, 1, 60); a = t * 0; many("candle", [ck.sweep(vec(a + x, a + y, top - .004 + .062 * t), np.interp(t, [0, .97, 1], [.0028, .0028, .0015]), 0, 0, 0, .02, i, 28)], _solid(f"Wax{i % 2}", ("#f8f4ea", "#f3b7c6")[i % 2], .35, .02, 200, .02, Subsurface_Weight=.4, Subsurface_Scale=.004))
            u = np.linspace(0, 1, 40); many("flame", [ck.sweep(vec(u * 0 + x, u * 0 + y, top + .061 + .017 * u), .0033 * np.sin(np.clip(u * .96 + .04, 0, 1) * math.pi) ** .8 * (1.25 - .7 * u) + .0001, 0, 0, 0, 0, i, 24)], st.sf.emitter("Flame", "#ffc56a", 5))
    P["candles_fixed"] = group("candles", candles); P["candles"] = []; return P, dict(top=round(top, 4), R=RT, tiers=[[round(R, 4), round(H, 4), round(z0, 4)] for _, R, H, z0 in levels])


def cups():
    """Seven cupcakes on the stand: paper cases, crumb, two ways of piping and the things that go on top"""
    W = cream(WHITE); P = {}; at = [(0, 0)] + [(.079 * math.cos(FRONT + TAU * i / 6), .079 * math.sin(FRONT + TAU * i / 6)) for i in range(6)]; n = 200; a = np.linspace(0, TAU, n, endpoint=False)[:, None]
    P["stand"] = group("stand", lambda: st.cakestand(dict(china=_solid("China", "#f6f3ec", .12, 0, 200, .01, Coat_Weight=.5)), 0, 0, -.092, .132, .092))
    def each(fn): return [place(q, (x, y, .001), (0, 0, i * 1.9), 1) for i, (x, y) in enumerate(at) for q in fn(i)]
    def case(i): z = np.linspace(0, .036, 26)[None]; k = z / .036; r = (.0245 + .0095 * k) * (1 + .034 * np.abs(((a * 40 / TAU) % 1) * 2 - 1) - .017) + .0006 * noise(vec(np.cos(a) * 3, np.sin(a) * 3, k * 2), i); return [(vec(r * np.cos(a), r * np.sin(a), z + .0008 * np.cos(a * 40) * (k > .98)).reshape(-1, 3), grid_faces(n, 26, True))]
    def crumb(i): t = np.linspace(0, 1, 40)[None]; rr = .0338 * np.cos(t * math.pi / 2) ** .7; q = vec(rr * np.cos(a), rr * np.sin(a), .033 + .013 * np.sin(t * math.pi / 2)); q = q * (1 + .035 * noise(q * 300, i, 3)[..., None]); return [(q.reshape(-1, 3), grid_faces(n, 40, True))]
    def swirl(i): s = np.linspace(0, 1, 330); aa = s * TAU * 3.3 + i; rad = .0205 * (1 - s) ** .85 + .0004; return [ck.sweep(vec(rad * np.cos(aa), rad * np.sin(aa), .043 + .030 * s ** 1.05), .0092 * np.interp(s, [0, .03, .5, .93, 1], [.35, 1, .88, .42, .04]), 7, .46, s * 8, .1, i, 64)]
    def rose(i): V, F = ck.p_rosette(.0305, i); return [(V.reshape(-1, 3) * (1, 1, 1.1) + (0, 0, .039), F)]
    P["liner"] = group("liner", lambda: many("liner", each(case), _solid("Paper case", "#f8f6f1", .7, .1, 300, .04))); P["crumb"] = group("crumb", lambda: many("crumb", each(crumb), ck.sponge("#f6f0e6", "#cfc4b2")))
    P["f_swirl"] = group("s", lambda: many("swirl", each(swirl), W)); P["f_rose"] = group("r", lambda: many("rose", each(rose), W))
    for style in ("swirl", "rose"):
        rnd = np.random.default_rng(3); hi = lambda u: (.026 * (1 - u) + .003, .047 + .027 * u) if style == "swirl" else (.026 * (1 - u) ** .8 + .002, .055 + .012 * u); tip = .083 if style == "swirl" else .072
        def bits(col, m, size, long, sd):
            q = []
            for x, y in at:
                for u, v in rnd.uniform(0, 1, (m, 2)): r, z = hi(u); q.append((x + r * math.cos(v * TAU), y + r * math.sin(v * TAU), z))
            ck.scatter("bits", q, size, _solid("Bits " + col, col, .3), sd, long, 1.2)
        P["t_sprinkles_" + style] = group("t", lambda: [bits(c, 14, .0012, 3.6, k) for k, c in enumerate(("#e8447a", "#f7c531", "#3bb3c4", "#7ac05a", "#ffffff"))])
        P["t_crumbs_" + style] = group("t", lambda: bits("#3a2115", 70, .0019, 1.3, 9))
        def tops():
            for i, (x, y) in enumerate(at): g = ck.strawberry(f"cb{i}", .023, i); g.location = (x + .002, y, tip); g.rotation_euler = (0, math.pi / 2 + .35, i * 1.3)
        P["t_berry_" + style] = group("t", tops)
        def pearl(): b = ck.p_ball(.0021, 14); many("pearl", [(b[0] + (x + hi(u)[0] * math.cos(v * TAU), y + hi(u)[0] * math.sin(v * TAU), hi(u)[1] + .001), b[1]) for x, y in at for u, v in rnd.uniform(0, 1, (22, 2))], ck.silver())
        P["t_pearls_" + style] = group("t", pearl)
    return P, dict(top=.082, R=.11, tiers=[[.112, .082, 0]])


def wedge():
    """One cut slice standing on a plate. Icing, sponge and filling are rendered one at a time, white against black."""
    R, H, arc = .092, .100, .62; P = {}; z0 = .0034; M = [_solid(f"Slice {k}", WHITE, .6) for k in range(3)]; parts = []
    a = np.linspace(-arc / 2, arc / 2, 220)[:, None]; z = np.linspace(0, H - .004, 120)[None]; ed = lambda p: noise(p, 4, 3) * .0011
    q = vec(R * np.cos(a), R * np.sin(a), z); q[..., :2] *= (1 + ed(q * 40) / R)[..., None]; parts.append((q, grid_faces(220, 120), 0))
    t = np.linspace(0, 1, 150)[None]; q = vec(R * t * np.cos(a), R * t * np.sin(a), H - .004 * np.clip((t * R - R + .004) / .004, 0, 1) ** 2); q[..., 2] += ed(q * 34 + 5); parts.append((q, grid_faces(220, 150), 0))
    for sgn in (-1, 1):
        an = sgn * arc / 2; r = np.linspace(0, R, 260)[:, None]; zz = np.linspace(.0002, H, 320)[None]; w = zz + .0014 * noise(vec(r * 60, zz * 0, sgn), 8, 2); pos = (w % .0315) / .0315; L = np.where(pos > .80, 2, 1) * np.ones((260, 320), int); L[np.broadcast_to(w > H - .0065, L.shape)] = 0; L[np.broadcast_to(r > R - .0055 + .0008 * noise(vec(0 * zz, zz * 90, sgn), 3), L.shape)] = 0
        p3 = vec(r * np.ones_like(zz), zz * np.ones_like(r), sgn * 3.0); d = np.where(L == 1, .0022 * np.clip(noise(p3 * 420, 1, 2), 0, 1) - .0008 * noise(p3 * 120, 2, 2), -.0006 - .0005 * noise(p3 * 90, 5, 2)); d = d * np.clip((R - r) / .002, 0, 1); nn = np.array([-math.sin(an), math.cos(an), 0]) * sgn
        parts.append((vec(r * math.cos(an) * np.ones_like(zz), r * math.sin(an) * np.ones_like(zz), zz * np.ones_like(r)) - nn * d[..., None], grid_faces(260, 320), L[:-1, :-1].ravel()))
    def body():
        for i, (q, F, m) in enumerate(parts): o = mesh(f"w{i}", q.reshape(-1, 3), F, M, True, m if not np.isscalar(m) else np.full(len(F), m)); o.location = (-.052 * math.cos(.75), -.052 * math.sin(.75), .0045); o.rotation_euler = (0, 0, .75)
    P["slice"] = group("slice", body)
    def plate(): t = np.linspace(0, 1, 60)[None]; b = np.linspace(0, TAU, 240, endpoint=False)[:, None]; r = .098 * t; q = vec(r * np.cos(b), r * np.sin(b), .012 * np.clip((t - .62) / .38, 0, 1) ** 1.4 + .001); o = mesh("plate", q.reshape(-1, 3), grid_faces(240, 60, True), _solid("China", "#f6f3ec", .12, 0, 200, .01, Coat_Weight=.5)); o.modifiers.new("s", "SOLIDIFY").thickness = .003
    P["stand"] = group("plate", plate); return P, dict(top=.104, R=.092, tiers=[[.075, .104, 0]], mats=[m.name for m in M])


def tone(mat, white):
    m = _solid("Tone " + str(white), WHITE if white else "#000000", .75, .12 if white else 0, 240, .05, Specular_IOR_Level=.25 if white else 0.0); return m


def studio(shape, info, size, samples):
    s = bpy.context.scene; h = info["top"]; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.93, .96, 1, 1); b.inputs[1].default_value = .34
    for n, loc, e, sz, c in (("key", (-1.0, -.42, .80), 13.5, .42, (1, .965, .92)), ("fill", (1.0, -.55, .45), 3.0, .9, (.93, .97, 1)), ("rim", (.45, .95, .85), 9, .5, (1, .98, .95))):
        l = bpy.data.lights.new(n, "AREA"); l.energy = e; l.size = sz; l.color = c; o = bpy.data.objects.new(n, l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, h * .5)) - o.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("c"); cam.lens = 70; cam.sensor_width = 36; o = bpy.data.objects.new("c", cam); s.collection.objects.link(o); s.camera = o
    R0 = info["tiers"][0][0]; span = max((R0 + .034) * 2.0, (h + .092 + .10) * 1.0); d = span * 70 / 36 * 1.10; at = Vector((0, 0, (h + .058 - .092) / 2)); el = math.radians(27 if len(info["tiers"]) == 1 else 19); o.location = at + Vector((0, -math.cos(el), math.sin(el))) * d; o.rotation_euler = (at - o.location).to_track_quat("-Z", "Y").to_euler()
    info["cam"] = [round(x, 5) for x in o.location]; info["at"] = [round(x, 5) for x in at]; info["k"] = 18 / 70
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0 if shape in ('slice', 'sheet') else -.092)); f = bpy.context.object; f.is_shadow_catcher = True
    r = s.render; r.engine = "CYCLES"; r.film_transparent = True; r.resolution_x = r.resolution_y = size; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.image_settings.color_depth = "16"; r.use_persistent_data = True
    s.view_settings.view_transform = "Standard"; s.view_settings.exposure = float(os.environ.get("EXPO", -.16)); c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 6; return f


def main():
    out, size, samples = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); shapes = sys.argv[4:] or [*SHAPES, 'cups', 'slice']; info = {}
    for shape in shapes:
        bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); P, I = dict(cups=cups, slice=wedge).get(shape, lambda: build(shape))(); mats = I.pop('mats', None); floor = studio(shape, I, size, samples); os.makedirs(f"{out}/{shape}", exist_ok=True); json.dump(I, open(f"{out}/{shape}/info.json", "w")); s = bpy.context.scene
        def shot(name, show, hold=(), unseen=(), catch=False):
            p = f"{out}/{shape}/{name}.png"; s.render.resolution_percentage = 50 if name.endswith('_shadow') or name == 'base_half' else 100
            if os.path.exists(p): return
            for k, L in P.items():
                for o in L:
                    for q in [o, *o.children_recursive]: on = k in show or k in hold or k in unseen; q.hide_render = not on; q.is_holdout = k in hold; q.visible_camera = k not in unseen
            floor.hide_render = False; floor.visible_camera = catch; bpy.data.lights['rim'].energy = 1 if shape == 'sheet' and name == 'stage' else 9; s.render.filepath = p; bpy.ops.render.render(write_still=True); print("PART", shape, name, flush=True)
        if shape == "cups":
            F = ["f_swirl"]; shot("stage", ["stand"], ["liner", "crumb", *F], catch=True); shot("liner", ["liner"], ["crumb", *F], ["stand"]); shot("crumb", ["crumb"], ["liner", *F], ["stand"])
            for k in ("swirl", "rose"):
                shot("f_" + k, ["f_" + k], ["liner", "crumb"], ["stand"])
                for t in ("sprinkles", "crumbs", "berry", "pearls"): shot(f"t_{t}_{k}", [f"t_{t}_{k}"], ["f_" + k, "liner"], ["stand"])
            continue
        if shape == "slice":
            shot("stage", ["stand"], ["slice"], catch=True)
            for k, name in enumerate(("icing", "sponge", "filling")):
                for o in P["slice"]:
                    for j in range(3): o.material_slots[j].material = tone(None, j == k)
                shot(name, ["slice"], unseen=["stand"])
            continue
        shot("stage", ["stand"], ["smooth"], catch=True); shot("base_half", ["smooth"], unseen=["stand"]); shot("smooth", ["smooth"], unseen=["stand"]); shot("rustic", ["rustic"], unseen=["stand"])
        for k in P:
            if k in ("stand", "smooth", "rustic", "drip_gloss") or k.endswith("_fixed"): continue
            fx = [k + "_fixed"] if P.get(k + "_fixed") else []
            if P[k]: shot(k, [k], ["smooth", *fx], ["stand"])
            if fx: shot(fx[0], fx, ["smooth"] + ([k] if P[k] else []), ["stand"])
            shot(k + "_shadow", ["smooth"], unseen=["stand", k, *fx])
        for o in P["drip"]: o.data.materials.clear(); o.data.materials.append(_solid("Drip black", "#000000", .13, .05, 300, 0, Coat_Weight=.5))
        shot("drip_gloss", ["drip"], ["smooth"], ["stand"])
    print("PARTS FINISHED", flush=True)


if __name__ == "__main__": main()
