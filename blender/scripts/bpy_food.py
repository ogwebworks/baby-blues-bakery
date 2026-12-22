"""Bakery food and its packaging as real geometry: thin ribbed domes (not solid glass blocks),
crimped pies with toppings, layered pudding cups, loaves, cookies, rolls. Every builder returns
one joined object with its origin at the centre of its base."""
import bpy
import bmesh
import math
import random
import bpy_kit as k
from mathutils import Vector, noise

TAU = math.tau
_mats = {}


def reset():
    _mats.clear()


def _m(key, fn):
    if key not in _mats:
        _mats[key] = fn(key)
    return _mats[key]


def m_crust():
    return _m("PieCrust", lambda n: k.mat_baked(n, "#e3b877", "#a9662c"))


def m_sponge():
    return _m("PoundCakeCrust", lambda n: k.mat_baked(n, "#dba55a", "#8f5424"))


def m_cookie(tone):
    light, dark = [("#d9a763", "#a86c33"), ("#e6c68c", "#bb8747"), ("#b98046", "#7d4b22")][tone]
    return _m(f"Cookie{tone}", lambda n: k.mat_baked(n, light, dark))


def m_cream():
    return _m("WhippedCream", lambda n: k.mat_frosting(n, "#fbf4e4", roughness=0.42))


def m_choc():
    return _m("Chocolate", lambda n: k.mat_glossy(n, "#3a1f12", roughness=0.3))


def m_gloss(key, color, rough=0.12):
    return _m(key, lambda n: k.mat_glossy(n, color, roughness=rough))


def m_clear():
    return _m("ClearPET", lambda n: k.mat_glass(n, roughness=0.03))


def m_black():
    return _m("BlackTray", lambda n: k.mat_simple(n, "#151515", roughness=0.35))


def m_foil():
    return _m("PieFoil", lambda n: k.mat_steel(n))


def _join(parts, name):
    for o in parts:
        if o.modifiers:
            k.apply_all_modifiers(o)
    obj = k.join_into(parts[0], parts[1:])
    obj.name = name
    return obj


def _ball(r, loc, mat, squash=1.0, seg=12, rot=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=max(6, seg * 2 // 3), location=loc)
    o = bpy.context.active_object
    o.scale.z = squash
    o.rotation_euler = (rot, 0, rot * 3)
    bpy.ops.object.shade_smooth()
    k.assign_material(o, mat)
    return o


def _chunk(size, loc, mat, rnd):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
    o = bpy.context.active_object
    o.scale = (1, 0.6 + rnd.random() * 0.6, 0.5 + rnd.random() * 0.4)
    o.rotation_euler = (rnd.random() * 0.7, rnd.random() * 0.7, rnd.random() * TAU)
    k.assign_material(o, mat)
    return o


def _on_disc(rnd, r):
    a, d = rnd.random() * TAU, math.sqrt(rnd.random()) * r
    return math.cos(a) * d, math.sin(a) * d


# --------------------------------------------------------------------------- packaging
def dome(name, half_w, half_d, h, power=2.0, ribs=40):
    """A thin open-bottomed lid: vertical ribbed sides, a rounded shoulder and a flat top."""
    prof = [(1.03, 0.0), (1.03, 0.004), (1.0, 0.005), (0.97, h * 0.72), (0.95, h * 0.86),
            (0.90, h * 0.95), (0.82, h), (0.55, h * 1.005), (0.0, h * 1.005)]
    ribbed = {2, 3}
    o = k.lathe(name, prof, n=ribs * 6, half=(half_w, half_d), power=power,
                rib=0.014, rib_n=ribs, ribbed=ribbed)
    k.assign_material(o, m_clear())
    return o


def tray(name, half_w, half_d, h, power=2.0):
    prof = [(0.0, 0.0), (0.92, 0.0), (1.0, h), (1.06, h), (1.06, h + 0.0015), (0.98, h + 0.0015),
            (0.90, 0.002), (0.0, 0.002)]
    o = k.lathe(name, prof, n=96, half=(half_w, half_d), power=power)
    k.assign_material(o, m_black())
    return o


# --------------------------------------------------------------------------- pies
def lime_slice(name, r=0.0175, t=0.0028):
    """Thin cut wheel: dark rind, pale pith, eight translucent segments."""
    rind = k.lathe(name, [(r * 0.93, 0), (r, t * 0.25), (r, t * 0.75), (r * 0.93, t)], n=40)
    k.assign_material(rind, m_gloss("LimeRind", "#3f7d22", 0.35))
    pith = k.lathe(f"{name}_p", [(0, 0), (r * 0.94, 0), (r * 0.94, t), (0, t)], n=40)
    k.assign_material(pith, _m("LimePith", lambda n: k.mat_simple(n, "#eef3c8", 0.5)))
    parts = [rind, pith]
    bm = bmesh.new()
    for s in range(8):
        mid = TAU * (s + 0.5) / 8
        outline = [(0.13, 0.0)] + [(0.83, u) for u in (-0.33, -0.2, 0.0, 0.2, 0.33)]
        for side, z in ((1, t + 0.0003), (-1, -0.0003)):
            vs = [bm.verts.new((math.cos(mid + u) * r * q, math.sin(mid + u) * r * q, z)) for q, u in outline]
            bm.faces.new(vs if side > 0 else vs[::-1])
    me = bpy.data.meshes.new(f"{name}_s")
    bm.to_mesh(me)
    bm.free()
    seg = k.new_object(me, f"{name}_s")
    k.assign_material(seg, m_gloss("LimeFlesh", "#a5c93f", 0.15))
    parts.append(seg)
    return _join(parts, name)


def pie(name, kind, dia=0.165, seed=0):
    rnd = random.Random(seed)
    r, h = dia / 2, 0.032
    pan = k.lathe(name, [(0, 0), (r * 0.74, 0), (r * 0.98, h), (r * 1.03, h + 0.001)], n=96)
    k.assign_material(pan, m_foil())
    parts = [pan]

    crimp = k.lathe(f"{name}_crimp",
                    [(r * 0.84, h - 0.004), (r * 0.86, h + 0.006), (r * 0.92, h + 0.011),
                     (r * 0.99, h + 0.008), (r * 1.02, h + 0.001), (r * 0.98, h - 0.003)],
                    n=168, wave_z=0.0028, wave_n=28, jitter=0.0012, seed=seed)
    k.assign_material(crimp, m_crust())
    parts.append(crimp)

    fill_mat = {
        "cherry": lambda: m_gloss("CherryGel", "#6d0a14", 0.08),
        "strawberry": lambda: m_gloss("StrawberryGel", "#a81626", 0.1),
        "keylime": lambda: _m("KeyLime", lambda n: k.mat_frosting(n, "#dfe59a", roughness=0.28)),
        "coconut": m_cream,
        "peanut": lambda: _m("PeanutCream", lambda n: k.mat_frosting(n, "#c2894a", roughness=0.4)),
        "cookies": lambda: _m("CookiesCream", lambda n: k.mat_frosting(n, "#e9e0d2", roughness=0.42)),
    }[kind]()
    top = h + (0.004 if kind in ("cherry", "strawberry", "keylime") else 0.012)
    fill = k.lathe(f"{name}_fill", [(r * 0.87, h - 0.002), (r * 0.8, h + 0.002), (r * 0.5, top), (r * 0.2, top + 0.001), (0, top + 0.001)],
                   n=96, jitter=0.0009 if kind == "keylime" else 0.0022, seed=seed + 3)
    k.assign_material(fill, fill_mat)
    parts.append(fill)

    if kind == "cherry":
        reds = [m_gloss("CherryA", "#8e0d18"), m_gloss("CherryB", "#b5121f"), m_gloss("CherryC", "#5e0810")]
        for i in range(46):
            x, y = _on_disc(rnd, r * 0.76)
            parts.append(_ball(0.0082 + rnd.random() * 0.002, (x, y, top + 0.002 + rnd.random() * 0.002),
                               reds[i % 3], 0.85))
    elif kind == "strawberry":
        reds = [_m("StrawberryA", lambda n: k.mat_berry(n, "#a30d18")), _m("StrawberryB", lambda n: k.mat_berry(n, "#bd1a22"))]
        for ring, n in ((0.68, 12), (0.36, 6), (0.0, 1)):
            for i in range(n):
                a = TAU * i / n + rnd.random() * 0.2
                size = 0.027 + rnd.random() * 0.005
                b = k.lathe(f"{name}_b", [(0, 0), (size * .36, size * .02), (size * .47, size * .2),
                                          (size * .42, size * .48), (size * .27, size * .76), (size * .1, size * .95), (0, size)],
                            n=20, jitter=0.0018, seed=i)
                b.rotation_euler = (rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), a)
                b.location = (math.cos(a) * r * ring, math.sin(a) * r * ring, top - 0.002)
                k.assign_material(b, reds[i % 2])
                parts.append(b)
    if kind in ("keylime", "coconut", "peanut", "cookies"):
        n = 9
        for i in range(n):
            a = TAU * i / n
            s = k.rosette_mesh(f"{name}_r{i}", radius=0.0125 + rnd.random() * 0.0015, seed=seed + i, height=0.02)
            s.location = (math.cos(a) * r * 0.68, math.sin(a) * r * 0.68, h + 0.004)
            k.assign_material(s, m_cream())
            parts.append(s)
    if kind == "coconut":
        flake = [_m("CoconutFlake", lambda n: k.mat_simple(n, "#fff9ec", 0.6)), m_crust()]
        for i in range(110):
            x, y = _on_disc(rnd, r * 0.8)
            c = _chunk(0.005, (x, y, top + 0.004 + rnd.random() * 0.006), flake[i % 6 == 0], rnd)
            c.scale.y *= 0.3
            parts.append(c)
    elif kind in ("peanut", "cookies"):
        mats = [m_choc(), m_crust() if kind == "peanut" else _m("CookieCrumb", lambda n: k.mat_simple(n, "#1d1512", 0.8))]
        for i in range(60):
            x, y = _on_disc(rnd, r * 0.62)
            parts.append(_chunk(0.004 + rnd.random() * 0.007, (x, y, top + 0.004), mats[i % 2], rnd))
    elif kind == "keylime":
        for i in range(3):
            a = TAU * i / 3
            sl = lime_slice(f"{name}_l{i}")
            sl.rotation_euler = (0.3, 0, a)
            sl.location = (math.cos(a) * 0.016, math.sin(a) * 0.016, top + 0.004)
            parts.append(sl)
    return _join(parts, name)


def boxed_pie(name, kind, seed=0):
    base = tray(name, 0.093, 0.093, 0.014)
    p = pie(f"{name}_pie", kind, seed=seed)
    p.location.z = 0.0025
    return _join([base, p, dome(f"{name}_dome", 0.096, 0.096, 0.078)], name)


# --------------------------------------------------------------------------- pudding cups, loaves
def pudding_cup(name, layers, garnish, seed=0):
    r0, r1, h = 0.031, 0.040, 0.082
    cup = k.lathe(name, [(0, 0), (r0, 0), (r1, h), (r1 * 1.05, h), (r1 * 1.05, h + 0.002)], n=64)
    k.assign_material(cup, m_clear())
    parts = [cup]
    z = 0.002
    for i, (color, th, baked) in enumerate(layers):
        ra, rb = (r0 + (r1 - r0) * t / h - 0.0012 for t in (z, z + th))
        lay = k.lathe(f"{name}_l{i}", [(0, z), (ra, z), (rb, z + th), (0, z + th)], n=48,
                      wave_z=0.0018, wave_n=5, seed=seed + i)
        mat = (_m(f"Crumb{color}", lambda n, c=color: k.mat_baked(n, c, "#a87440")) if baked
               else _m(f"Pudding{color}", lambda n, c=color: k.mat_frosting(n, c, roughness=0.3)))
        k.assign_material(lay, mat)
        parts.append(lay)
        z += th
    sw = k.rosette_mesh(f"{name}_sw", radius=0.024, seed=seed, rings=4, height=0.026)
    sw.location.z = z - 0.002
    k.assign_material(sw, m_cream())
    parts.append(sw)
    if garnish == "wafer":
        w = k.lathe(f"{name}_w", [(0, 0), (0.014, 0), (0.0155, 0.002), (0.013, 0.005), (0, 0.006)], n=32, jitter=0.0004)
        w.rotation_euler = (math.radians(65), 0, 0.5)
        w.location = (0, 0.004, z + 0.018)
        k.assign_material(w, m_cookie(1))
    else:
        w = _ball(0.0105, (0, 0, z + 0.026), m_gloss("BerryA", "#c4182a", 0.2), 1.2)
    parts.append(w)
    lid = k.lathe(f"{name}_lid", [(r1 * 1.07, h + 0.001), (r1 * 1.07, h + 0.005), (r1 * 0.98, h + 0.006),
                                  (r1 * 0.93, h + 0.02), (r1 * 0.74, h + 0.034), (r1 * 0.4, h + 0.041), (0, h + 0.042)], n=64)
    k.assign_material(lid, m_clear())
    parts.append(lid)
    return _join(parts, name)


def boxed_loaf(name, seed=0):
    base = tray(name, 0.118, 0.062, 0.010, power=5)
    loaf = k.lathe(f"{name}_loaf", [(0, 0), (0.86, 0.0), (0.97, 0.035), (1.0, 0.05), (0.93, 0.062), (0.6, 0.073), (0.25, 0.077), (0, 0.077)],
                   n=120, half=(0.103, 0.047), power=4, jitter=0.0035, seed=seed)
    loaf.location.z = 0.003
    k.assign_material(loaf, m_sponge())
    glaze = k.lathe(f"{name}_glaze", [(0.99, 0.048), (0.96, 0.061), (0.62, 0.0755), (0.25, 0.0795), (0, 0.0795)],
                    n=120, half=(0.103, 0.047), power=4, jitter=0.0035, seed=seed, drip=0.02)
    glaze.location.z = 0.003
    k.assign_material(glaze, m_gloss("SugarGlaze", "#f6ecd8", 0.18))
    return _join([base, loaf, glaze, dome(f"{name}_dome", 0.121, 0.065, 0.095, power=5, ribs=44)], name)


# --------------------------------------------------------------------------- cookies and pastries
def cookie(name, kind, r=0.034, seed=0):
    rnd = random.Random(seed)
    tone = {"choc": 0, "peanut": 0, "snicker": 1, "oat": 2, "thumb": 1, "sugar": 1}[kind]
    c = k.lathe(name, [(0, 0), (r * 0.9, 0), (r, 0.003), (r * 0.93, 0.008), (r * 0.6, 0.0115), (0, 0.0125)],
                n=48, jitter=0.0016, seed=seed)
    k.assign_material(c, m_cookie(tone))
    parts = [c]
    if kind in ("choc", "oat"):
        for i in range(9):
            x, y = _on_disc(rnd, r * 0.78)
            parts.append(_ball(0.0036 + rnd.random() * 0.0015, (x, y, 0.0115), m_choc() if kind == "choc" else m_gloss("Raisin", "#2b130f", 0.4), 0.6, 8))
    elif kind == "thumb":
        parts.append(_ball(r * 0.38, (0, 0, 0.0115), m_gloss("Jam", "#8f1020", 0.08), 0.28))
    elif kind == "sugar":
        cols = ["#e94f6a", "#f4c542", "#4fb0e4", "#7ccf73"]
        for i in range(24):
            x, y = _on_disc(rnd, r * 0.7)
            j = i % 4
            parts.append(_chunk(0.0028, (x, y, 0.0125), _m(f"Spr{j}", lambda n, j=j: k.mat_simple(n, cols[j], 0.35)), rnd))
    return _join(parts, name)


def cinnamon_roll(name, seed=0):
    n, turns = 90, 3.1
    pts, rad = [], []
    for i in range(n):
        t = i / (n - 1)
        a, rr = t * turns * TAU, 0.004 + 0.031 * t
        pts.append((math.cos(a) * rr, math.sin(a) * rr, (0.0145 + 0.006 * (1 - t)) / 2.2))
        rad.append(0.0066 * min(1.0, 0.15 + (1 - t) * 14))  # the tail tapers into the coil
    dough = k.swept_tube(name, pts, rad, n_sides=12)
    dough.scale.z = 2.2
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    k.assign_material(dough, m_cookie(1))
    core = k.lathe(f"{name}_core", [(0, 0.004), (0.027, 0.004), (0.029, 0.0235), (0, 0.030)], n=40)
    k.assign_material(core, _m("Cinnamon", lambda n: k.mat_baked(n, "#7a431c", "#4a240e")))
    # drizzled icing, so the coil still shows between the ribbons
    rnd = random.Random(seed)
    path, wid = [], []
    rows, per = 7, 9
    for j in range(rows):
        y = -0.027 + 0.054 * j / (rows - 1)
        half = math.sqrt(max(0.0, 0.034 ** 2 - y * y))
        for i in range(per):
            u = -1 + 2 * i / (per - 1)
            x = half * u * (1 if j % 2 else -1)
            d = math.hypot(x, y) / 0.034
            z = 0.0335 - 0.0045 * d ** 2 - (0.007 if abs(u) == 1 else 0)
            path.append((x, y + rnd.uniform(-.0012, .0012), z + rnd.uniform(-.0004, .0004)))
            wid.append(0.0019 + rnd.random() * 0.0011)
    icing = k.swept_tube(f"{name}_ice", path, wid, n_sides=8)
    k.assign_material(icing, m_gloss("SugarGlaze", "#f6ecd8", 0.18))
    return _join([dough, core, icing], name)


def cannoli(name, seed=0):
    shell = k.lathe(name, [(0.0135, -0.05), (0.0155, -0.03), (0.0165, 0), (0.0155, 0.03), (0.0135, 0.05),
                           (0.0115, 0.05), (0.013, 0), (0.0115, -0.05), (0.0135, -0.05)], n=48, jitter=0.0014, seed=seed)
    shell.rotation_euler = (0, math.radians(90), 0)
    shell.location.z = 0.0165
    k.assign_material(shell, m_cookie(0))
    parts = [shell]
    rnd = random.Random(seed)
    for s in (-1, 1):
        parts.append(_ball(0.0125, (s * 0.05, 0, 0.0165), m_cream(), 0.95))
        for _ in range(7):
            parts.append(_ball(0.0022, (s * 0.061, (rnd.random() - .5) * 0.014, 0.0165 + (rnd.random() - .5) * 0.014), m_choc(), 0.8, 8))
    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True)
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    return _join(parts, name)


def eclair(name, seed=0):
    prof = [(0, 0), (0.75, 0.0), (0.97, 0.008), (1.0, 0.016), (0.9, 0.026), (0.6, 0.033), (0, 0.035)]
    body = k.lathe(name, prof, n=96, half=(0.066, 0.019), power=2.8, jitter=0.002, seed=seed)
    k.assign_material(body, m_cookie(0))
    glaze = k.lathe(f"{name}_g", [(0.96, 0.022), (0.88, 0.0285), (0.6, 0.0355), (0, 0.0375)], n=96, half=(0.066, 0.019),
                    power=2.8, jitter=0.002, seed=seed, drip=0.05)
    k.assign_material(glaze, m_gloss("ChocGlaze", "#2c140b", 0.14))
    return _join([body, glaze], name)


def crumbs(name, center, w, d, n, mat, seed=0):
    rnd = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n):
        s = 0.0006 + rnd.random() ** 2 * 0.0018
        x, y = rnd.gauss(0, w / 3), rnd.gauss(0, d / 3)
        v = [bm.verts.new((x + (rnd.random() - .5) * 2 * s, y + (rnd.random() - .5) * 2 * s, z * s)) for z in (0, 0, 0, 1.3)]
        for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)):
            bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = k.new_object(me, name)
    o.location = center
    k.assign_material(o, mat)
    return o


def duplicate(obj, name, loc, rot_z=0.0):
    o = obj.copy()
    o.name = name
    o.location = loc
    o.rotation_euler = (0, 0, rot_z)
    bpy.context.collection.objects.link(o)
    return o


def text(name, body, size, loc, mat, tilt=0.0, align_y="CENTER"):
    """Flat lettering that faces +Y (into the room) and reads left to right from there."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude = body, size, 0.0003
    cu.align_x, cu.align_y = "CENTER", align_y
    o = bpy.data.objects.new(name, cu)
    o.location = loc
    o.rotation_euler = (math.radians(90) + tilt, 0, math.radians(180))
    k.assign_material(o, mat)
    bpy.context.collection.objects.link(o)
    return o
