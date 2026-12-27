"""Decorated cakes sculpted point by point: knife marks, torn piping ridges, sugar, wet fruit, crumb.
Metres; every cake sits on z = 0. `CAKES` maps a name to its builder, which returns one parent."""
import math
import bpy
import numpy as np
import surfaces as sf

TAU = math.tau
FINE = False  # for large, close pictures (hero.py): icing smoothed with a scraper, finer cuts, softer petals. The cakes in the shop keep their rougher knife marks


# ------------------------------------------------------------------ noise and mesh basics
def _hash(i, j, k, seed):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 974634777) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(p, seed=0, octaves=1):
    """Smooth value noise, about -1..1, for an array of points (..., 3)"""
    out, amp, tot = 0.0, 1.0, 0.0
    p = np.asarray(p, float)
    for o in range(octaves):
        q = p * 2 ** o + o * 17.3; f = np.floor(q); t = q - f; t = t * t * t * (t * (t * 6 - 15) + 10)
        i, j, k = (f[..., a].astype(np.int64) for a in range(3)); v = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
                    v = v + w * _hash(i + a, j + b, k + c, seed + o)
        out = out + amp * (v * 2 - 1); tot += amp; amp *= .5
    return out / tot


def soft(p, seed=0, octaves=1):
    """Like `noise`, but built from slopes instead of values, so nothing in it lines up with a grid"""
    out, amp, tot = 0.0, 1.0, 0.0; p = np.asarray(p, float)
    for o in range(octaves):
        q = p * 1.9 ** o + o * 31.7; f = np.floor(q); t = q - f; w = t * t * t * (t * (t * 6 - 15) + 10); i, j, k = (f[..., a].astype(np.int64) for a in range(3)); v = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    h = _hash(i + a, j + b, k + c, seed + o) * TAU; z = _hash(i + a, j + b, k + c, seed + o + 57) * 2 - 1; m = np.sqrt(np.clip(1 - z * z, 0, 1)); g = (t[..., 0] - a) * m * np.cos(h) + (t[..., 1] - b) * m * np.sin(h) + (t[..., 2] - c) * z
                    v = v + g * (w[..., 0] if a else 1 - w[..., 0]) * (w[..., 1] if b else 1 - w[..., 1]) * (w[..., 2] if c else 1 - w[..., 2])
        out = out + amp * v * 1.7; tot += amp; amp *= .5
    return out / tot


def vec(x, y, z): return np.stack(np.broadcast_arrays(x, y, z), -1).astype(float)


def mesh(name, V, F, mat, smooth=True, idx=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); n = F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, n, dtype=np.int32))
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
    if idx is not None: me.polygons.foreach_set("material_index", np.asarray(idx, np.int32))
    me.update(calc_edges=True); me.validate()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o


def grid_faces(nu, nv, wrap=False, base=0):
    u = np.arange(nu if wrap else nu - 1); v = np.arange(nv - 1); U, W = np.meshgrid(u, v, indexing="ij"); U2 = (U + 1) % nu
    return (np.stack([U * nv + W, U2 * nv + W, U2 * nv + W + 1, U * nv + W + 1], -1).reshape(-1, 4) + base).astype(np.int32)


def many(name, parts, mat):
    """Joins (V, F) pieces into one mesh"""
    V, F, b = [], [], 0
    for v, f in parts: V.append(v); F.append(f + b); b += len(v)
    return mesh(name, np.concatenate(V), np.concatenate(F), mat)


def place(part, loc, rot=(0, 0, 0), s=1.0):
    from mathutils import Euler
    m = np.array(Euler(rot).to_matrix()); return (part[0] * s @ m.T + np.asarray(loc), part[1])


def sweep(path, rad, star=0, depth=.4, twist=0.0, rag=.06, seed=0, sides=72, sharp=.8):
    """Icing squeezed through a star tip along a path. Ridges are sharp and torn, grooves are round."""
    P = np.asarray(path, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    N = np.zeros_like(P); a = np.array([0, 0, 1.0]) if abs(T[0][2]) < .8 else np.array([1.0, 0, 0]); N[0] = a - T[0] * a.dot(T[0]); N[0] /= np.linalg.norm(N[0])
    for i in range(1, n): v = N[i - 1] - T[i] * N[i - 1].dot(T[i]); N[i] = v / (np.linalg.norm(v) + 1e-12)
    B = np.cross(T, N); th = np.linspace(0, TAU, sides, endpoint=False)[:, None]; tw = np.broadcast_to(twist, (n,))[None]
    r = np.ones((sides, n))
    if star: r = 1 - depth * np.abs(np.sin(th * star / 2)) ** sharp * np.ones((1, n))
    s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1)])[None] * 900
    tear = noise(vec(np.cos(th) * 3, np.sin(th) * 3, s), seed, 2)
    r = (r + rag * tear * (r ** 2)) * np.asarray(rad)[None]; a = th + tw
    V = P[None] + r[..., None] * (np.cos(a)[..., None] * N[None] + np.sin(a)[..., None] * B[None])
    return V.reshape(-1, 3), grid_faces(sides, n, True)


# ------------------------------------------------------------------ materials
_mats = {}
def cream(color, rough=.46, sss=.35, grain=1.0, comb=False):
    """`comb`: the faint level lines a scraper leaves on the side of a cake"""
    comb = comb and FINE; key = ("cream", color, rough, sss, comb)
    if key not in _mats:
        n = sf.Nodes("Buttercream " + color); c = n.t.nodes.new("ShaderNodeTexCoord").outputs["Object"]
        hs = n.t.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = sf.srgb(color)
        n.put(hs.inputs["Value"], n.ramp(n.noise(c, 45, 5), .3, .7, .93, 1.04)); n.put(hs.inputs["Saturation"], n.ramp(n.noise(c, 23, 3), .3, .7, .94, 1.08))
        deep = n.t.nodes.new("ShaderNodeHueSaturation"); n.put(deep.inputs["Color"], hs.outputs[0]); deep.inputs["Saturation"].default_value = 1.35; deep.inputs["Value"].default_value = .72
        col = hs.outputs[0] if comb else n.mix(n.math("MULTIPLY", n.edge_dirt(.006, 6), .55 if FINE else .85, True), hs.outputs[0], deep.outputs[0])
        b = n.bump(n.noise(c, 900, 4), .16 * grain, .0005); vo = n.t.nodes.new("ShaderNodeTexVoronoi"); n.put(vo.inputs["Vector"], c); vo.inputs["Scale"].default_value = 260
        b = n.bump(n.math("MULTIPLY", n.ramp(vo.outputs["Distance"], .08, .2, -1, 0), n.ramp(n.noise(c, 60), .52, .6), False), .35 * grain * (.6 if comb else 1), .0005, b)
        if comb:
            mp = n.t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.012, .012, 1); mp.inputs["Rotation"].default_value = (.012, .008, 0); n.put(mp.inputs["Vector"], c); b = n.bump(n.noise(mp.outputs[0], 620, 3), .30, .0005, b)
        i = n.bsdf.inputs; i["Subsurface Weight"].default_value = sss; i["Subsurface Radius"].default_value = (1, .7, .5); i["Subsurface Scale"].default_value = .0035
        _mats[key] = n.done(col, n.ramp(n.noise(c, 130, 5), .3, .7, rough - .1, rough + .14), b)
    return _mats[key]


def _solid(key, color, rough, bump=0.0, scale=400, var=.1, **extra):
    if key not in _mats:
        n = sf.Nodes(key); c = n.t.nodes.new("ShaderNodeTexCoord").outputs["Object"]
        hs = n.t.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = sf.srgb(color); n.put(hs.inputs["Value"], n.ramp(n.noise(c, scale / 6, 4), .3, .7, 1 - var, 1 + var))
        _mats[key] = n.done(hs.outputs[0], n.ramp(n.noise(c, scale / 3, 3), .3, .7, max(.02, rough - .06), rough + .06), n.bump(n.noise(c, scale, 5), bump, .0006) if bump else None, **extra)
    return _mats[key]


def ganache(): return _solid("Ganache", "#4a2412" if FINE else "#2c140b", .14, .05, 300, .12, Coat_Weight=.5, Subsurface_Weight=.05, Subsurface_Scale=.002)
def gold(): return _solid("Gold dust", "#c99b3b", .34, .25, 700, .18, metal=.75)
def silver(): return _solid("Pearl", "#d9d7d2", .2, 0, 200, .08, metal=.55)
def board(): return _solid("Cake board", "#ece8df", .5, .05, 300, .03)
def leafgreen(): return cream("#4f8f3a", .42)


def sponge(color, crumb):
    key = "Sponge" + color
    if key not in _mats:
        n = sf.Nodes(key); c = n.t.nodes.new("ShaderNodeTexCoord").outputs["Object"]
        vo = n.t.nodes.new("ShaderNodeTexVoronoi"); n.put(vo.inputs["Vector"], c); vo.inputs["Scale"].default_value = 380
        v2 = n.t.nodes.new("ShaderNodeTexVoronoi"); n.put(v2.inputs["Vector"], c); v2.inputs["Scale"].default_value = 900
        holes = n.math("ADD", n.math("MULTIPLY", n.ramp(vo.outputs["Distance"], .1, .45), .7), n.math("MULTIPLY", n.ramp(v2.outputs["Distance"], .1, .5), .3))
        col = n.mix(holes, sf.srgb(crumb), sf.srgb(color)); col = n.mix(n.ramp(n.noise(c, 70, 5), .4, .7, 0, .35), col, sf.srgb(crumb))
        n.bsdf.inputs["Subsurface Weight"].default_value = .15; n.bsdf.inputs["Subsurface Scale"].default_value = .003
        _mats[key] = n.done(col, .88, n.bump(holes, .9, .0014))
    return _mats[key]


def berry_mat():
    if "Strawberry" not in _mats:
        n = sf.Nodes("Strawberry"); c = n.t.nodes.new("ShaderNodeTexCoord").outputs["Object"]; at = n.t.nodes.new("ShaderNodeAttribute"); at.attribute_name = "ripe"
        ripe = n.math("ADD", at.outputs["Fac"], n.ramp(n.noise(c, 90, 3), .3, .7, -.12, .12), True)
        cr = n.t.nodes.new("ShaderNodeValToRGB"); n.put(cr.inputs[0], ripe); e = cr.color_ramp.elements; e[0].color = sf.srgb("#e9b08c"); e[1].color = sf.srgb("#a50d12"); m = cr.color_ramp.elements.new(.3); m.color = sf.srgb("#d2211c")
        i = n.bsdf.inputs; i["Subsurface Weight"].default_value = .3; i["Subsurface Radius"].default_value = (1, .25, .12); i["Subsurface Scale"].default_value = .004; i["Coat Weight"].default_value = .55; i["Coat Roughness"].default_value = .08
        _mats["Strawberry"] = n.done(cr.outputs[0], .26, n.bump(n.noise(c, 700, 3), .08, .0005))
    return _mats["Strawberry"]


# ------------------------------------------------------------------ outlines and iced bodies
def circle(n=720):
    a = np.linspace(0, TAU, n, endpoint=False); return np.stack([np.cos(a), np.sin(a)], -1)


def heart(n=900):
    t = np.linspace(0, TAU, 6000, endpoint=False); x = 16 * np.sin(t) ** 3; y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    p = np.stack([x, y + 1.0], -1) / 15.5
    k = np.exp(-(np.fft.fftfreq(6000) * 6000 / 11) ** 2)[:, None]; p = np.fft.ifft(np.fft.fft(p, axis=0) * k, axis=0).real  # soften the notch and the point
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; q = np.linspace(0, s[-1], n, endpoint=False); p = np.r_[p, p[:1]]
    return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], -1)


def outward(o):
    d = np.roll(o, -1, 0) - np.roll(o, 1, 0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.stack([d[:, 1], -d[:, 0]], -1)
    return m if (m * o).sum() > 0 else -m


def iced(name, out, R, H, mat, seed=0, rustic=1.0, z0=0.0, lip=1.0, corner=.005, arc=None):
    """An iced tier. Side strokes run round the cake, the top was swept with a palette knife, and the
    rim keeps the small ridge where the two meet. `arc` leaves a wedge open."""
    o = out * R; nrm = outward(o); prof = []
    for z in np.linspace(0, H - corner, max(30, int(H / .0011))): prof.append((0.0, z, 0.0, 1.0))
    for a in np.linspace(0, math.pi / 2, 9)[1:]: prof.append((-corner * (1 - math.cos(a)), H - corner + corner * math.sin(a), math.sin(a), math.cos(a)))
    side = len(prof); shrink = np.linspace(1, 0.0, max(40, int(R / .0014)))[1:]
    n, m = len(o), len(prof) + len(shrink); V = np.zeros((n, m, 3)); D = np.zeros((n, m, 3))
    for j, (off, z, nz, nr) in enumerate(prof): V[:, j, :2] = o + nrm * off; V[:, j, 2] = z; D[:, j, :2] = nrm * nr; D[:, j, 2] = nz
    rim = o - nrm * corner
    for j, k in enumerate(shrink): V[:, side + j, :2] = rim * k; V[:, side + j, 2] = H; D[:, side + j, 2] = 1
    arcl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))][:, None] * np.ones((1, m)); ang = np.arctan2(o[:, 1], o[:, 0])[:, None]
    cx, sx = np.cos(ang) * R, np.sin(ang) * R
    zz = V[..., 2]; S = vec(cx, sx, zz * 1.0)
    # side: long horizontal strokes with ledges where one stroke overlaps another
    warp = noise(S * 14, seed + 3, 2) * .006; st = vec(cx * 9, sx * 9, (zz + warp) * 160)
    patch = zz * 62 + noise(vec(cx * 13, sx * 13, zz * 16), seed + 5, 2) * 1.5; ledge = (patch - np.floor(patch)) * np.clip(noise(vec(cx * 17, sx * 17, zz * 40), seed + 6, 2) * 2.2 + .35, 0, 1)
    d_side = .0011 * noise(S * 28, seed, 3) + .00042 * noise(st, seed + 1, 3) + .0010 * (ledge ** 4) - .0007 * np.clip(noise(S * 210, seed + 9) - .52, 0, 1) * 3
    # top: arcs of a palette knife turning about a point off to one side
    X, Y = V[..., 0], V[..., 1]; rr = np.hypot(X - R * .7, Y + R * .5); aa = np.arctan2(Y + R * .5, X - R * .7)
    p2 = noise(vec(rr * 34, aa * 2.4, 1), seed + 7, 2) * 2.8; l2 = p2 - np.floor(p2)
    d_top = .0009 * noise(vec(X, Y, 0) * 26, seed + 2, 3) + .0004 * noise(vec(rr * 330, aa * 5, 0), seed + 4, 2) + .0010 * l2 ** 5
    if FINE:  # one even coat: wide shallow waves, the odd place where the scraper was lifted, a soft swirl on top
        tilt = zz + .004 * soft(S * 11, seed + 3); lift = soft(vec(cx * 21, sx * 21, tilt * 60), seed + 6, 2); d_side = .0007 * soft(S * 19, seed, 2) + .00020 * soft(vec(cx * 8, sx * 8, tilt * 190), seed + 1, 2) + .0006 * np.clip(lift - .34, 0, 1) - .0005 * np.clip(-lift - .40, 0, 1)
        d_top = .0006 * soft(vec(X, Y, 0) * 24, seed + 2, 2) + .00045 * soft(vec(rr * 120, aa * 2.2, 0), seed + 4, 2); lip = lip * .55
    edge = np.exp(-(((np.hypot(X, Y) - np.hypot(rim[:, 0], rim[:, 1])[:, None]) / .0045) ** 2)) * (zz > H - .004)
    d_top = d_top + lip * edge * (.0009 + .0020 * np.clip((soft if FINE else noise)(vec(cx * 60, sx * 60, 3), seed + 8, 3) + .25, 0, 1))
    wt = D[..., 2]; d = (d_side * (1 - wt) + d_top * wt) * rustic; V = V + D * d[..., None]; V[..., 2] += z0
    if arc:
        a = (np.arange(n) / n * TAU); keep = (a >= arc / 2) & (a <= TAU - arc / 2); V = V[keep]; return mesh(name, V.reshape(-1, 3), grid_faces(len(V), m), mat)
    return mesh(name, V.reshape(-1, 3), grid_faces(n, m, True), mat)


# ------------------------------------------------------------------ piping and decorations
def p_rosette(r=.018, seed=0):
    rnd = np.random.default_rng(seed); n = 170; t = np.linspace(0, 1, n); turns = 2.15; a = t * turns * TAU + rnd.uniform(0, 6)
    rr = r * (.10 + .56 * t ** .8); z = .0052 + .0085 * (1 - t) ** 1.5 + noise(vec(t * 9, 0, seed), seed) * .0006
    tube = r * .40 * np.minimum(1, np.minimum(.35 + t * 6, (1 - t) * 9 + .12)); return sweep(vec(rr * np.cos(a), rr * np.sin(a), z * r / .018), tube, 6, .5, t * 5.5, .11, seed, 60)


def p_kiss(r=.013, h=.02, seed=0, star=7, twist=.9, depth=.5):
    rnd = np.random.default_rng(seed); t = np.linspace(0, 1, 70); lean = rnd.uniform(-.1, .1, 2) * h
    prof = r * np.interp(t, [0, .1, .28, .5, .75, .93, 1], [.72, .96, 1, .8, .42, .12, .015]); P = vec(lean[0] * t ** 2, lean[1] * t ** 2, h * t)
    return sweep(P, prof, star, depth, t * twist + rnd.uniform(0, 1), .10, seed, 98, .7)


def p_shell(r=.0075, seed=0):
    t = np.linspace(0, 1, 46); prof = r * np.interp(t, [0, .12, .35, .7, 1], [.35, .85, 1, .5, .06]); P = vec(t * r * 3.1, 0, r * (.55 + .5 * np.sin(np.clip(t * 1.4, 0, 1) * math.pi)) * (1 - .4 * t))
    return sweep(P, prof, 7, .42, 0, .1, seed, 56)


def sheet(P, thick, seed=0):
    """Closes a (nu, nv, 3) surface into a thin petal with a rounded edge"""
    nu, nv, _ = P.shape; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1)[..., None] + 1e-12
    u = np.linspace(-1, 1, nu)[:, None]; v = np.linspace(0, 1, nv)[None]; t = thick * np.sqrt(np.clip(1 - u ** 8, 0, 1) * np.clip(1 - v ** 12, 0, 1) + .02)
    V = np.concatenate([(P + N * t[..., None] / 2).reshape(-1, 3), (P - N * t[..., None] / 2).reshape(-1, 3)]); F = grid_faces(nu, nv); k = nu * nv; f = [F, F[:, ::-1] + k]
    ring = np.r_[np.arange(nv), np.arange(1, nu) * nv + nv - 1, (nu - 1) * nv + np.arange(nv - 2, -1, -1), np.arange(nu - 2, 0, -1) * nv]; nx = np.roll(ring, -1)
    f.append(np.stack([ring, ring + k, nx + k, nx], -1)); return V, np.concatenate(f).astype(np.int32)


ROSE = ((2, .0022, .0165, .0004, .0004, 2.6), (3, .0042, .0170, .0016, .0016, 1.5), (4, .0066, .0165, .0042, .0032, 1.15), (5, .0092, .0150, .0075, .0048, .95), (6, .0115, .0122, .0105, .0056, .82))
ROSE_FINE = ((2, .0020, .0172, .0002, .0003, 2.7), (3, .0036, .0178, .0010, .0012, 1.7), (3, .0052, .0180, .0022, .0024, 1.6), (4, .0070, .0177, .0038, .0036, 1.25), (5, .0088, .0168, .0058, .0050, 1.02), (6, .0104, .0150, .0082, .0062, .88))  # cupped, with deeper lips


def p_rose(size=.02, seed=0):
    """A sugar rose: tight spiral bud, then rounds of petals that open and roll back at the lip"""
    rnd = np.random.default_rng(seed); out = []; s = size / .02
    for ring, (cnt, r0, h, opening, curl, span) in enumerate(ROSE_FINE if FINE else ROSE):
        for i in range(cnt):
            a0 = TAU * i / cnt + ring * .7 + rnd.uniform(-.12, .12); u = np.linspace(-1, 1, 34)[:, None]; v = np.linspace(0, 1, 26)[None]; k = rnd.uniform(.9, 1.1)
            top = np.sqrt(np.clip(1 - .55 * np.abs(u) ** 2.6, 0, 1)) * (1 + .035 * np.sin(u * 5 + i)); wide = .55 + .45 * np.sin(np.clip(v * 1.25, 0, 1) * math.pi / 2)
            roll = np.clip(v - .62, 0, 1) / .38; r = r0 * (.45 + .55 * v ** .5) + opening * k * v ** 1.7 + curl * k * roll ** 2 + .0011 * u + .0008 * noise(vec(u * 2.5, v * 2.5, i + ring * 9), seed, 2) * v
            r = r - .0016 * u ** 2 * v * ring * .5; z = h * v * top - curl * .55 * roll ** 2.5 + .0005 * noise(vec(u * 5, v, i + 4), seed) * v; a = a0 + u * span * wide
            if FINE: q = soft(vec(u * 3.1, v * 1.4, i * 3.7 + ring * 9), seed + 5, 2) * v ** 2; r = r + .0016 * q * (.4 + ring * .16); z = z + .0011 * soft(vec(u * 4, v, i * 5.1 + ring), seed + 6, 2) * v ** 2
            out.append(sheet(vec(r * np.cos(a), r * np.sin(a), z) * s, (.0005 if FINE else .0007) * s))
    return out


def p_flower(r=.0115, seed=0):
    out = []; rnd = np.random.default_rng(seed)
    for i in range(5):
        a = TAU * i / 5 + rnd.uniform(-.06, .06); u = np.linspace(-1, 1, 22)[:, None]; v = np.linspace(0, 1, 24)[None]; w = r * .46 * np.sin(np.clip(v * .9 + .07, 0, 1) * math.pi) ** .62
        x = r * (.06 + v * (1 - .10 * np.abs(u) ** 2)); y = u * w; z = r * (.12 + .42 * v ** 1.6 + .20 * np.abs(u) ** 2 * np.sin(v * math.pi)) - r * .10 * np.exp(-(u * 4) ** 2) * v + .0004 * noise(vec(u * 3, v * 3, i), seed)
        out.append(sheet(vec(x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), z), .0011))
    return out


def p_ball(r, seg=16):
    a = np.linspace(0, TAU, seg, endpoint=False)[:, None]; b = np.linspace(.001, math.pi - .001, seg // 2 + 1)[None]
    return vec(r * np.cos(a) * np.sin(b), r * np.sin(a) * np.sin(b), -r * np.cos(b)).reshape(-1, 3)[:], grid_faces(seg, seg // 2 + 1, True)


def p_leaf(l=.022, seed=0):
    u = np.linspace(-1, 1, 30)[:, None]; v = np.linspace(0, 1, 34)[None]; w = l * .30 * np.sin(np.clip(v * .92 + .08, 0, 1) * math.pi) ** .7 * (1 - v * .35)
    z = l * (.10 + .20 * np.sin(v * 2.4)) + np.abs(u) * w * .5 + .0006 * np.sin(v * 34 + np.abs(u) * 3) * np.abs(u) + .0004 * noise(vec(u * 3, v * 8, 0), seed)
    return sheet(vec(v * l, u * w, z), .0014)


def strawberry(name, l=.032, seed=0, dip=False, drizzle=False, calyx=True):
    """Whole berry lying along +x, tip outwards, with dimpled seeds"""
    rnd = np.random.default_rng(seed); g = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(g); nu, nv = 150, 130
    f = lambda t: l * .43 * np.interp(t, np.linspace(0, 1, 11), [.02, .55, .82, .95, 1, .97, .88, .74, .55, .32, .0]) * rk; rk = rnd.uniform(.92, 1.08)
    a = np.linspace(0, TAU, nu, endpoint=False)[:, None]; tt = np.linspace(0, 1, nv); tt = tt - .025 * np.sin(tt * TAU); prof = f(tt)
    for _ in range(6): prof[1:-1] = (prof[:-2] + 2 * prof[1:-1] + prof[2:]) / 4
    lump = 1 + .05 * noise(vec(np.cos(a) * 1.4, np.sin(a) * 1.4, tt[None] * 2.5), seed, 2); R = prof[None] * lump
    P = vec(tt[None] * l, R * np.cos(a), R * np.sin(a)); d = np.full((nu, nv), 1.0); seeds = []
    k = 0
    for row in np.arange(.09, .97, .072):
        c = max(4, int(round(TAU * np.interp(row, tt, prof) / (l * .115))));
        for i in range(c): seeds.append((row + rnd.uniform(-.008, .008), TAU * (i + .5 * (k % 2)) / c + rnd.uniform(-.05, .05)))
        k += 1
    C = np.array([[t * l, np.interp(t, tt, prof) * math.cos(b), np.interp(t, tt, prof) * math.sin(b)] for t, b in seeds]); q = P.reshape(-1, 3)
    near = np.min(np.linalg.norm(q[:, None] - C[None], axis=2), axis=1).reshape(nu, nv); dim = np.exp(-(near / (l * .028)) ** 2) * l * .022
    nr = vec(0 * R, np.cos(a) * np.ones_like(R), np.sin(a) * np.ones_like(R)); o = mesh(name + "_flesh", (P - nr * dim[..., None]).reshape(-1, 3), grid_faces(nu, nv, True), berry_mat())
    at = o.data.attributes.new("ripe", "FLOAT", "POINT"); at.data.foreach_set("value", (np.broadcast_to(np.clip(tt * 3.2 - .12, 0, 1)[None], (nu, nv))).astype(np.float32).ravel()); o.parent = g
    ball = p_ball(l * .017, 8); parts = []
    for (t, b), c in zip(seeds, C):
        n = np.array([0, math.cos(b), math.sin(b)]); parts.append((ball[0] * (1.7, .8, .8) + c - n * l * .012, ball[1]))
    s = many(name + "_seeds", parts, _solid("Seeds", "#d9a441", .35)); s.parent = g
    if calyx:
        L = []
        for i in range(9):
            b = TAU * i / 9 + rnd.uniform(-.2, .2); ll = l * rnd.uniform(.30, .44); u = np.linspace(-1, 1, 9)[:, None]; v = np.linspace(0, 1, 16)[None]; w = ll * .22 * np.sin(np.clip(v * .8 + .2, 0, 1) * math.pi) ** .8
            x = -l * .03 + l * .02 + ll * .42 * v ** 2 * rnd.uniform(-.8, .9) + np.abs(u) * w * .3; rad = v * ll + .0004; y = u * w
            L.append(sheet(vec(x, rad * math.cos(b) - y * math.sin(b), rad * math.sin(b) + y * math.cos(b)), .0004))
        c = many(name + "_calyx", L, _solid("Calyx", "#4d7a2c", .5, .1, 500, .2)); c.parent = g
    if dip:
        keep = tt > .42; th = tt[keep]; edge = .42 + .05 * noise(vec(np.cos(a) * 1.6, np.sin(a) * 1.6, 5), seed, 2)[:, :1]; T = edge + (1.004 - edge) * np.linspace(0, 1, 60)[None]; rr = np.interp(T, tt, prof) * np.array([np.interp(T[i], tt, lump[i]) for i in range(nu)]) + .0011 * np.clip(np.linspace(0, 1, 60)[None] * 9 + .05, 0, 1)
        q = mesh(name + "_dip", vec(T * l + .0009 * (T > .98), rr * np.cos(a), rr * np.sin(a)).reshape(-1, 3), grid_faces(nu, 60, True), ganache()); q.parent = g
    if drizzle:
        n = 420; t = np.linspace(0, 1, n); row = .12 + .8 * t; b = math.pi / 2 + 1.5 * np.sin(t * TAU * 6.5) + .1 * noise(vec(t * 20, 0, 0), seed); r = np.interp(row, tt, prof) + .0004
        q = many(name + "_drizzle", [sweep(vec(row * l, r * np.cos(b), r * np.sin(b)), .00095 * (1 + .45 * noise(vec(t * 40, 1, 0), seed)), rag=.0, sides=14)], ganache()); q.parent = g
    return g


def scatter(name, pts, size, mat, seed=0, long=1.0, tilt=.35):
    """Sugar grains or sprinkles: one small rounded box per point"""
    rnd = np.random.default_rng(seed); c = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * .5; F = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); parts = []
    for p in pts: parts.append(place((c * (long, 1, 1), F), p, (rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(0, 6)), size * rnd.uniform(.7, 1.25)))
    o = many(name, parts, mat); o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), bool)); return o


def base(R, mat=None, shape=None):
    o = (circle(180) if shape is None else shape) * R; n = len(o); prof = [(0, 0), (1, 0), (1.002, .0012), (1, .0032), (0, .0034)]; V = np.array([[*(o[i] * k), z] for i in range(n) for k, z in prof]); return mesh("cake_board", V, grid_faces(n, 5, True), mat or board())


def group(name, before, lift=.0034):
    g = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(g)
    for o in set(bpy.data.objects) - before - {g}:  # finished shapes, so every copy shares one mesh in memory
        if o.type == "MESH" and o.modifiers:
            dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    for o in set(bpy.data.objects) - before - {g}:
        if o.parent is None:
            o.parent = g
            if not o.name.startswith("cake_board"): o.location.z += lift
    return g


def pearls(R, z, rows, r, seed=0):
    ball = p_ball(r, 10); n = int(TAU * R / (r * 2.02)); rnd = np.random.default_rng(seed)
    return many("pearls", [(ball[0] + (R * math.cos(a), R * math.sin(a), z + k * r * 1.8 + rnd.uniform(-.0001, .0001)), ball[1]) for k in range(rows) for a in (TAU * (i + .5 * (k % 2)) / n for i in range(n))], silver())


def border(fn, R, z, step, mat, name, tilt=0.0, seed=0, variants=7):
    P = [fn(i + seed) for i in range(variants)]; n = int(TAU * R / step); rnd = np.random.default_rng(seed)
    return many(name, [place(P[i % variants], (R * math.cos(a), R * math.sin(a), z), (0, tilt, a + math.pi / 2 + rnd.uniform(-.1, .1)), rnd.uniform(.93, 1.07)) for i, a in ((i, TAU * i / n) for i in range(n))], mat)


def on_side(a, R, z, out=0.0): return (math.cos(a) * (R + out), math.sin(a) * (R + out), z)


# ------------------------------------------------------------------ the cakes. Their front faces -y.
FRONT = -math.pi / 2


def rose_tiers():
    b = set(bpy.data.objects); ivory = cream("#fbf1e1" if FINE else "#f4e6cf", comb=True); pink = cream("#f3a9b2" if FINE else "#ee9fa4", .5); base(.155); z = 0; c = circle()
    for i, (R, H) in enumerate(((.122, .098), (.09, .092), (.06, .086))): iced(f"tier{i}", c, R, H, ivory, 10 + i * 7, 1.15, z); pearls(R + .0012, z + .0022, 4, .0014, i); z += H
    rs = []; lv = []
    for i, (a, R, zz, s) in enumerate(((-.42, .06, .214, .0235), (-.20, .09, .178, .0245), (.21, .09, .184, .022), (.02, .09, .126, .026), (.43, .09, .147, .0225), (.21, .122, .088, .0245), (-.88, .06, .245, .0195))):  # R: the tier each one is pressed into
        aa = FRONT + a; r = R - .0035; p = on_side(aa, r, zz); rot = (0, 1.2, aa)
        rs += [place(q, p, rot) for q in p_rose(s, i)]
        for k in (-1, 1): lv.append(place(p_leaf(s * 1.25, i), on_side(aa + k * .10, r, zz - .010), (0, .7, aa + k * 1.3)))
    many("roses", rs, pink); many("leaves", lv, cream("#a5b58a" if FINE else "#e6e3c4")); return group("rose_tiers", b)


def teal_garden():
    b = set(bpy.data.objects); R, H = .094, .112; base(.125); iced("tier", circle(), R, H, cream("#0f95a8", .42), 31, 1.0); yellow = cream("#f6dd78"); white = cream("#fbf6ee"); rnd = np.random.default_rng(5)
    ro, fl, lf, pe = [], [], [], []
    for i in range(17):  # a wreath round the top that spills over the front
        a = FRONT + .55 + TAU * i / 17; r = R - .0165 + rnd.uniform(-.002, .002)
        if i % 3 == 0: ro.append(place(p_rosette(.0195, i), (r * math.cos(a), r * math.sin(a), H), (rnd.uniform(-.15, .15), rnd.uniform(-.15, .15), 0)))
        else:
            p = (r * math.cos(a), r * math.sin(a), H + .002); t = (rnd.uniform(-.4, .4), rnd.uniform(-.4, .4), rnd.uniform(0, 6)); fl += [place(q, p, t) for q in p_flower(.0135, i)]; pe.append((p_ball(.0019, 12)[0] + np.array(p) + (0, 0, .0032), p_ball(.0019, 12)[1]))
        if i % 2: lf.append(place(p_leaf(.021, i), ((r + .012) * math.cos(a + .12), (r + .012) * math.sin(a + .12), H - .001), (0, .15, a + rnd.uniform(-.8, .8))))
    for i, (a, z, k) in enumerate(((-.10, .100, 1), (.12, .086, 0), (-.16, .070, 0), (.02, .056, 1), (.22, .058, 0), (-.13, .036, 0), (.10, .030, 1), (-.02, .018, 0))):
        aa = FRONT + a; p = on_side(aa, R, z, .001)
        if k: ro.append(place(p_rosette(.0215 if i < 4 else .018, 40 + i), p, (0, math.pi / 2, aa)))
        else: fl += [place(q, p, (0, math.pi / 2, aa)) for q in p_flower(.0135, 40 + i)]; q = p_ball(.0019, 12); pe.append((q[0] + np.array(on_side(aa, R, z, .0044)), q[1]))
        lf.append(place(p_leaf(.021, 40 + i), on_side(aa + .13 * (1 if i % 2 else -1), R, z - .004, -.002), (0, math.pi / 2, aa), 1.0))
    many("rosettes", ro, yellow); many("flowers", fl, white); many("leaves", lf, leafgreen()); many("centres", pe, gold())
    r = np.sqrt(rnd.uniform(0, 1, 120)) * .058; a = rnd.uniform(0, 6.3, 120); scatter("sprinkles", [(x * math.cos(y), x * math.sin(y), H + .0014) for x, y in zip(r, a)], .0011, _solid("Gold sugar", "#eac14f", .3), 3, 3.8, .12)
    border(lambda s: p_shell(.0062, s), R + .0045, 0, .0135, white, "border", 0, 3); return group("teal_garden", b)


def berry_heart():
    b = set(bpy.data.objects); R, H = .105, .072; h = heart(); base(.128, None, heart(300)); iced("tier", h, R, H, cream("#fbf4e8"), 50, 1.1); o = h * R; nn = outward(o); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; sh, k = [], 0
    for zz, inset, r, st in ((H, .004, .0072, .0150), (0, -.004, .0072, .0150)):
        for d in np.arange(0, s[-1], st):
            i = int(np.searchsorted(s, d)) % len(o); t = np.roll(o, -4, 0)[i] - np.roll(o, 4, 0)[i]; p = o[i] - nn[i] * inset; sh.append(place(p_shell(r, k % 9), (p[0], p[1], zz), (0, 0, math.atan2(t[1], t[0])))); k += 1
    many("border", sh, cream("#3a1c10", .34, .08)); rnd = np.random.default_rng(2); pts = []
    P = heart(300) * .044 + (0, .004); q = rnd.uniform(-.05, .05, (15000, 2)); A, B = P[None], np.roll(P, -1, 0)[None]; X, Y = q[:, :1], q[:, 1:]; up = (A[..., 1] > Y) != (B[..., 1] > Y)
    q = q[(up & (X < (B[..., 0] - A[..., 0]) * (Y - A[..., 1]) / np.where(up, B[..., 1] - A[..., 1], 1) + A[..., 0])).sum(1) % 2 == 1]; scatter("sugar", [(x, y, H + .0008 + rnd.uniform(0, .0011)) for x, y in q], .00095, _solid("Red sugar", "#c3101b", .18, 0, 300, .3, Coat_Weight=.4), 1, 1.0, .8)
    for i, (x, y, a) in enumerate(((0, -.080, FRONT), (-.052, -.032, FRONT - .55), (.052, -.032, FRONT + .55), (-.073, .020, FRONT - 1.0), (.073, .020, FRONT + 1.0), (-.048, .064, 2.3), (.048, .064, .8))):
        g = strawberry(f"berry{i}", .036, i, drizzle=True); g.location = (x - math.cos(a) * .018, y - math.sin(a) * .018, H + .0135); g.rotation_euler = (rnd.uniform(-.3, .3), .06, a)
    return group("berry_heart", b)


def ruffled_chocolate():
    b = set(bpy.data.objects); c = circle(); R = .098; sf2 = sponge("#4a2413", "#1f0d07"); base(.12)
    def rough(name, z0, H, rad, m, amp, sd):
        o = iced(name, c, rad, H, m, sd, .8, z0, 0, .003); v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); r = np.hypot(v[:, 0], v[:, 1]); k = 1 + amp * (noise(v * 330, sd, 2) - .6 * np.clip(noise(v * 160, sd + 1), 0, 1)) * (r > rad * .9) / rad; v[:, :2] *= k[:, None]; o.data.vertices.foreach_set("co", v.ravel()); o.data.update()
    rough("sponge_a", 0, .026, R, sf2, .0016, 3); rough("fill_a", .0255, .006, R - .001, cream("#8a5b3c"), .0006, 4); rough("sponge_b", .031, .024, R - .0005, sf2, .0016, 5); rough("mousse", .0545, .015, R - .0005, cream("#7b4a2e", .5), .0005, 6)
    K = [p_kiss(.0128, .021, s, 7, .8, .56) for s in range(10)]; parts = []; rnd = np.random.default_rng(1); i = 0
    for ring, cnt in ((.0855, 25), (.0645, 18), (.043, 12), (.0215, 6), (0, 1)):
        for j in range(cnt): a = TAU * j / cnt + ring * 31; parts.append(place(K[i % 10], (ring * math.cos(a), ring * math.sin(a), .0690), (rnd.uniform(-.14, .14), rnd.uniform(-.14, .14), rnd.uniform(0, 6)), rnd.uniform(.94, 1.08))); i += 1
    many("kisses", parts, cream("#9b6a48", .52)); a = rnd.uniform(0, 6.3, 260); r = R + np.abs(rnd.normal(.004, .006, 260)); scatter("crumbs", [(x * math.cos(y), x * math.sin(y), .0008) for x, y in zip(r, a)], .0017, sf2, 4, 1.3, 1.5); return group("ruffled_chocolate", b)


def drip_slice():
    """Strawberry layer cake with a wedge gone, so the crumb shows"""
    b = set(bpy.data.objects); R, H, arc = .092, .112, 1.0; ic = cream("#f8d3d8" if FINE else "#f8dfe0", comb=True); nr_, nz_ = (640, 900) if FINE else (190, 240); wob = soft if FINE else noise; inner = cream("#fdf3ea"); sp = sponge("#edcf93", "#c08e4c"); jam = _solid("Jam", "#a3121f", .1, .3, 260, .25, Coat_Weight=.6, Subsurface_Weight=.2, Subsurface_Scale=.003); base(.12); iced("tier", circle(), R, H, ic, 71, 1.0, arc=arc)
    for sgn in (-1, 1):
        a = sgn * arc / 2; r = np.linspace(0, R + .0006, nr_)[:, None]; z = np.linspace(.0003, H, nz_)[None]; zz = z + .0014 * wob(vec(r * 60, z * 0, sgn * 1.3), 8, 2); L = np.zeros((nr_, nz_), int)
        if FINE: zz = zz + .0005 * soft(vec(r * 420, z * 90, sgn * 2.7), 4, 2)
        lay = np.full_like(zz, 0) + zz; pos = (lay % .0265) / .0265; L[(pos > .80)] = 1; L[(pos > .775) & (pos <= .84)] = 3; L[(lay > H - .006)] = 2; L[np.broadcast_to(r > R - .0055 + .0008 * noise(vec(0 * z, z * 90, sgn), 3), L.shape)] = 2
        spg = L == 0; p3 = vec(r * np.ones_like(z), z * np.ones_like(r), sgn * 3.0); d = np.where(spg, -.0009 * np.clip(wob(p3 * 420, 1, 2), 0, 1) * 2 + .0007 * wob(p3 * 120, 2, 2), .0007 + .0004 * wob(p3 * 90, 5, 2)) ; d = d * np.clip((R + .0006 - r) / .002, 0, 1)
        n = np.array([math.sin(a), -math.cos(a), 0]) * sgn; P = vec(r * math.cos(a) * np.ones_like(z), r * math.sin(a) * np.ones_like(z), z * np.ones_like(r)) - n * d[..., None]; F = grid_faces(nr_, nz_); idx = L[:-1, :-1].ravel()
        mesh("cut", P.reshape(-1, 3), F, [sp, inner, ic, jam], True, idx)
    n = 720; gap = .002 if FINE else .01; a = np.linspace(arc / 2 + gap, TAU - arc / 2 - gap, n); rnd = np.random.default_rng(6); L = .006 + .003 * noise(vec(np.cos(a) * 5, np.sin(a) * 5, 0), 3, 2); at = arc / 2 + .09  # ganache with runs of different lengths
    while at < TAU - arc / 2 - .08: L = np.maximum(L, rnd.uniform(.014, .058) * np.exp(-(np.abs(a - at) / rnd.uniform(.040, .052)) ** 4)); at += rnd.uniform(.16, .27)
    top = np.linspace(0, 1, 70); dn = np.linspace(0, 1, 60)[1:]; V = np.zeros((n, 129, 3)); ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]; r = (R - .004) * top[None]; V[:, :70] = vec(r * ca, r * sa, H + .0026 + .0004 * noise(vec(r * ca, r * sa, 0) * 40, 2))
    s = dn[None] * (L[:, None] + .006); corner = np.clip(s / .006, 0, 1) * math.pi / 2; body = np.clip(s - .006, 0, 1); left = np.clip(L[:, None] - body, 0, 1); th = .0026 * np.clip(left / .0016, 0, 1) ** .5 + .0013 * np.exp(-((left - .004) / .004) ** 2) * (L[:, None] > .013)
    V[:, 70:] = vec((R - .004 + np.sin(corner) * .004 + th * np.sin(corner)) * ca, (R - .004 + np.sin(corner) * .004 + th * np.sin(corner)) * sa, H - .004 + (.004 + .0026) * np.cos(corner) - body); mesh("ganache", V.reshape(-1, 3), grid_faces(n, 129), ganache())
    if FINE:  # its thickness, where the slice was taken out
        for e in (0, -1): A = V[e]; rr = np.minimum(np.hypot(A[:, 0], A[:, 1]), R - .001); B = vec(rr * ca[e], rr * sa[e], np.minimum(A[:, 2], H - .0008)); mesh("ganache_end", np.stack([A, B], 1).reshape(-1, 3), grid_faces(129, 2), ganache())
    K = [p_kiss(.0125, .021, s, 8, 1.6, .42) for s in range(6)]; m = 9; parts = []
    for i in range(m):
        q = arc / 2 + .2 + (TAU - arc - .4) * i / (m - 1); parts.append(place(K[i % 6], (.070 * math.cos(q), .070 * math.sin(q), H + .0022), (0, 0, i)))
        if i % 2 == 0: g = strawberry(f"top{i}", .034, 20 + i, dip=i % 4 == 0); g.location = (.040 * math.cos(q), .040 * math.sin(q), H + .032 if False else H + .0135); g.rotation_euler = (.3 * i, -.25, q + 2.6)
    many("kisses", parts, inner); g = group("drip_slice", b); g["open"] = 1; return g


def moon():
    b = set(bpy.data.objects); R, H = .11, .074; base(.142); iced("tier", circle(), R, H, cream("#2347a8" if FINE else "#1f3f96", .36, .15, comb=True), 90, .9); rnd = np.random.default_rng(9); from mathutils.geometry import tessellate_polygon; from mathutils import Vector
    def cut(pts, t, loc, rot):  # rolled icing cut-out with soft edges
        n = len(pts); c = pts.mean(0); rings = [(1, 0), (1, t * .6), (.985, t * .9), (.95, t)]; V = [((p[0] - c[0]) * k + c[0], (p[1] - c[1]) * k + c[1], z) for k, z in rings for p in pts]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)]
        T = tessellate_polygon([[Vector((*p, 0)) for p in pts]]); me = bpy.data.meshes.new("cutout"); me.from_pydata(V, [], F + [tuple(3 * n + i for i in f) for f in T]); o = bpy.data.objects.new("cutout", me); bpy.context.collection.objects.link(o); me.materials.append(gold()); o.location = loc; o.rotation_euler = rot
    star = lambda s: np.array([[(s if i % 2 == 0 else s * .47) * math.cos(TAU * i / 10 + .3), (s if i % 2 == 0 else s * .47) * math.sin(TAU * i / 10 + .3)] for i in range(10)])
    m = 90; t = np.linspace(-1, 1, m); A = math.pi + t * 1.98; out = np.stack([.062 * np.cos(A), .062 * np.sin(A)], -1); fat = .031 * (1 - np.abs(t) ** 2.2) ** .8  # crescent, fattest in the middle
    inn = out - np.stack([np.cos(A), np.sin(A)], -1) * fat[:, None]; V = np.zeros((m, 9, 3))
    for j, (k, z) in enumerate(((0, 0), (0, .0028), (.02, .0040), (.07, .0046), (.5, .0049), (.93, .0046), (.98, .0040), (1, .0028), (1, 0))): V[:, j, :2] = out * (1 - k) + inn * k; V[:, j, 2] = z * np.minimum(1, fat / .004)
    V[..., 2] += .0003 * noise(V * 120, 4, 2); q = mesh("moon", V.reshape(-1, 3), grid_faces(m, 9), gold()); q.location = (-.02, 0, H + .001); q.rotation_euler = (0, 0, .15)
    for x, y, s in ((.045, .055, .017), (.074, .018, .011), (.028, .012, .008), (.052, -.030, .015), (.016, -.030, .007), (.022, -.068, .012), (.080, -.03, .006), (.01, .085, .009), (-.055, -.075, .008), (-.075, .062, .007)): cut(star(s), .0034, (x, y, H + .0012), (0, 0, rnd.uniform(0, 6)))
    for i in range(22): a = TAU * i / 22 + rnd.uniform(-.06, .06); cut(star(rnd.uniform(.006, .011)), .0026, on_side(a, R, rnd.uniform(.028, .058), .0006), (0, math.pi / 2, a))
    border(lambda s: p_kiss(.0088, .0125, s, 8, .3, .42), R + .0075, 0, .0128, cream("#e9c266", .4), "border", 0, 2); return group("moon", b)


def cupcake(kind=0, seed=0):
    b = set(bpy.data.objects); n = 240; a = np.linspace(0, TAU, n, endpoint=False)[:, None]; z = np.linspace(0, .036, 26)[None]; k = z / .036; r = (.0245 + .0095 * k) * (1 + .034 * np.abs(((a * 40 / TAU) % 1) * 2 - 1) - .017) + .0006 * noise(vec(np.cos(a) * 3, np.sin(a) * 3, k * 2), seed); wrap = _solid("Paper case", "#efe3cb", .7, .1, 300, .05, Subsurface_Weight=.2, Subsurface_Scale=.002)
    o = mesh("case", vec(r * np.cos(a), r * np.sin(a), z + .0008 * np.cos(a * 40) * (k > .98)).reshape(-1, 3), grid_faces(n, 26, True), wrap); o.modifiers.new("s", "SOLIDIFY").thickness = .0004
    t = np.linspace(0, 1, 40)[None]; rr = .0338 * np.cos(t * math.pi / 2) ** .7; zz = .033 + .013 * np.sin(t * math.pi / 2); q = vec(rr * np.cos(a), rr * np.sin(a), zz); q = q * (1 + .035 * noise(q * 300, seed, 3)[..., None]); mesh("crumb", q.reshape(-1, 3), grid_faces(n, 40, True), sponge(("#d9a765", "#4a2413", "#b8322e")[kind % 3], ("#a87236", "#1f0d07", "#6d1614")[kind % 3]))
    s = np.linspace(0, 1, 330); aa = s * TAU * 3.3 + seed; rad = .0205 * (1 - s) ** .85 + .0004; h = .043 + .030 * s ** 1.05; many("swirl", [sweep(vec(rad * np.cos(aa), rad * np.sin(aa), h), .0092 * np.interp(s, [0, .03, .5, .93, 1], [.35, 1, .88, .42, .04]), 7, .46, s * 8, .1, seed, 64)], cream(("#f6e4c4", "#f3c3cd", "#fbf5ea")[kind % 3]))
    if kind % 3 == 0:
        q = vec(np.linspace(-1, 1, 40)[:, None] * .0, 0, 0); m = np.linspace(0, 1, 40)[None]; w = .0062 * np.sin(m * math.pi) ** .6 * (1 + .10 * np.sin(a * 9 + m * 14)); p = many("pecan", [place((vec((m - .5) * .021, w * np.cos(a), w * .55 * np.sin(a)).reshape(-1, 3), grid_faces(n, 40, True)), (.004, 0, .0705), (.2, -.5, seed))], _solid("Pecan", "#7a4420", .4, .5, 500, .25))
    elif kind % 3 == 1: rnd = np.random.default_rng(seed); u = rnd.uniform(0, 1, 60); v = rnd.uniform(0, 6.3, 60); scatter("sprinkles", [((.026 * (1 - x) + .003) * math.cos(y), (.026 * (1 - x) + .003) * math.sin(y), .046 + .027 * x) for x, y in zip(u, v)], .0010, _solid("Berry sugar", "#b02d56", .3), seed, 3.6, 1.2)
    else: g = strawberry("cupberry", .022, seed); g.location = (.003, 0, .0835); g.rotation_euler = (0, math.pi / 2 + .38, .7); 
    return group("cupcake", b, 0)


CAKES = dict(rose_tiers=rose_tiers, teal_garden=teal_garden, berry_heart=berry_heart, ruffled_chocolate=ruffled_chocolate, drip_slice=drip_slice, moon=moon)
