# Display-cake assembly: body + piped border + top decor, built from real geometry per the
# blender-brief.md "Products" section. Mirrors the *options* products.ts's CAKE_CATALOG uses
# (shape/frosting/accent/accent2/border/decor/finish), rebuilt natively for Blender.
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import math
import bpy_kit as k

IN = 0.0254


def _mats(frosting, accent, accent2, rustic=False):
    return {
        "frosting": k.mat_frosting("Frosting", frosting, roughness=0.5 if rustic else 0.38, sss=0.12),
        "accent": k.mat_frosting("Accent", accent, roughness=0.36),
        "accent2": k.mat_frosting("Accent2", accent2, roughness=0.36),
        "gold": k.mat_glossy("Gold", "#d4af37", roughness=0.2),
        "green": k.mat_frosting("Leaf", "#3f7a3a", roughness=0.4),
        "red": k.mat_berry("StrawberryRed", "#b0101c"),
        "choc": k.mat_chocolate("StrawberryChoc", "#3a2115"),
    }


def _drop_flower(name, petal_mat, center_mat, size=0.013):
    pieces = []
    for i in range(5):
        a = k.TAU * i / 5
        petal = k.shell_mesh(f"{name}_p{i}", size=size * 0.62, seed=i)
        petal.rotation_euler = (0, 0, a)
        petal.location = (math.cos(a) * size * 0.18, math.sin(a) * size * 0.18, 0)
        pieces.append(petal)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=size * 0.26, segments=10, ring_count=6)
    center = bpy.context.active_object
    center.scale.z = 0.6
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    joined = k.join_into(pieces[0], pieces[1:])
    k.assign_material(joined, petal_mat)
    center.name = f"{name}_center"
    k.assign_material(center, center_mat)
    both = k.join_into(joined, [center])
    both.name = name
    return both


def _sprinkle(_):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0012, depth=0.006, vertices=6)
    return bpy.context.active_object


def _leaf(name, mat, size=0.013):
    centerline = [(0, 0, 0), (0, size * 0.5, size * 0.1), (0, size, 0.0)]
    radii = [size * 0.02, size * 0.34, size * 0.02]
    leaf = k.swept_tube(name, centerline, radii, n_sides=6, cap_start=True, cap_end=True)
    leaf.scale = (0.4, 1.0, 1.0)
    bpy.ops.object.select_all(action="DESELECT")
    leaf.select_set(True)
    bpy.context.view_layer.objects.active = leaf
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    k.assign_material(leaf, mat)
    return leaf


def _gold_star(name, mat, r=0.009):
    import bmesh
    bm = bmesh.new()
    verts = []
    for i in range(10):
        a = k.TAU * i / 10 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.42
        verts.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, 0)))
    bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, vec=(0, 0, r * 0.3), verts=[v for v in ret["geom"] if isinstance(v, bmesh.types.BMVert)])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = k.new_object(me, name)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    k.assign_material(obj, mat)
    return obj


def _gold_moon(name, mat, r=0.028):
    import bmesh
    bm = bmesh.new()
    n = 24
    outer = [(math.cos(a) * r, math.sin(a) * r) for a in
             [math.pi * 0.5 + math.pi * (i / (n - 1)) for i in range(n)]]
    inner_r, offset = r * 0.8, r * 0.42
    inner = [(offset + math.cos(a) * inner_r, math.sin(a) * inner_r) for a in
             [math.pi * 0.5 + math.pi * (i / (n - 1)) for i in range(n)]]
    pts = outer + list(reversed(inner))
    verts = [bm.verts.new((x, y, 0)) for x, y in pts]
    bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, vec=(0, 0, r * 0.14), verts=[v for v in ret["geom"] if isinstance(v, bmesh.types.BMVert)])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = k.new_object(me, name)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    k.assign_material(obj, mat)
    return obj


def _strawberry(name, red_mat, choc_mat, size=0.0235):
    """A berry standing on its cut end, tip up, dipped in chocolate from the tip down to a wavy line."""
    s, seed = size, sum(map(ord, name)) % 17
    prof = [(0, 0), (0.33, 0), (0.44, 0.1), (0.47, 0.25), (0.44, 0.42), (0.36, 0.6), (0.25, 0.78), (0.12, 0.93), (0, 0.98)]
    berry = k.lathe(name, [(a * s, b * s) for a, b in prof], n=32, jitter=0.0009, seed=seed)
    k.assign_material(berry, red_mat)
    coat = [(0.462, 0.36), (0.485, 0.40), (0.455, 0.47), (0.385, 0.62), (0.27, 0.80), (0.135, 0.96), (0, 1.02)]
    dip = k.lathe(f"{name}_dip", [(a * s, b * s) for a, b in coat], n=32, jitter=0.0009, seed=seed, drip=0.006)
    k.assign_material(dip, choc_mat)
    body = k.join_into(berry, [dip])
    body.name = name
    return body


def build_display_cake(name, shape="round", dia_in=6, frosting="#fbf6ec", accent="#e87a9a",
                        accent2="#f4d675", border="shell", decor="none", finish="smooth", seed=0):
    dia = dia_in * IN
    height = 0.092 if dia_in <= 6 else 0.104
    rustic = finish == "rustic"
    mats = _mats(frosting, accent, accent2, rustic=rustic)
    pts = k.cake_points(shape, dia, n=64 if shape != "heart" else 160)
    body = k.prism_from_points(pts, height, name)
    k.add_bevel(body, width=0.006, segments=4)
    k.apply_all_modifiers(body)
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.shade_smooth()
    k.assign_material(body, mats["frosting"])
    parts = [body]

    perim = sum(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(len(pts)))
    r = k.rng(seed)

    if border != "none":
        stride = max(1, round(len(pts) / max(8, round(perim / 0.014))))
        if border == "bead":
            unit = lambda i: k.variant("cake_bead", i, lambda v: k.bead_mesh("bead", radius=0.0062, squash=0.78), 1)
            bcol = mats["accent"]
        else:
            unit = lambda i: k.shell_mesh(f"{name}_sh{i}", size=0.0082, seed=i + seed)
            bcol = mats["accent"] if border == "rosette" else (mats["frosting"] if r() < 0.001 else mats["accent"])
        b = k.border_along(pts, 0.004, unit, bcol, stride=stride)
        parts.append(b)
        if border != "rosette":
            rim = [(x - nx * 0.007, y - ny * 0.007, nx, ny) for x, y, nx, ny in pts]
            parts.append(k.border_along(rim, height + 0.001, unit, mats["accent"], stride=stride, scale=0.85))
        if border == "rosette":
            rstride = max(1, round(len(pts) / max(6, round(perim / 0.034))))
            roses = []
            ring_idx = range(0, len(pts), rstride)
            for j, i in enumerate(ring_idx):
                x, y, nx, ny = pts[i]
                rose = k.rosette_mesh(f"{name}_rb{i}", radius=0.0145, seed=i + seed)
                rose.location = (x - nx * 0.004, y - ny * 0.004, height - 0.004)
                k.assign_material(rose, mats["accent2"] if j % 3 == 2 else mats["accent"])
                roses.append(rose)
            parts.extend(roses)

    # cake board, wider than the piped base
    board = k.lathe(f"{name}_board", [(0, 0), (dia * 0.66, 0), (dia * 0.66, 0.003), (0, 0.003)], n=72)
    k.assign_material(board, k.mat_simple("CakeBoard", "#efe9dc", roughness=0.45))
    parts.append(board)

    # ---- top decor
    e = dia / 2
    if decor == "crescent":
        ring = [p for i, p in enumerate(pts) if i % max(1, len(pts) // 40) == 0]
        n = len(ring)
        from_i, count = n // 2, 5
        step = max(1, n // 14)
        decor_objs = []
        for i in range(count):
            p = ring[(from_i + i * step) % n]
            x, y, nx, ny = p
            inset = 0.78
            rose = k.rosette_mesh(f"{name}_c{i}", radius=0.015 + (i % 2) * 0.002, seed=i + seed)
            rose.location = (x * inset, y * inset, height - 0.002)
            k.assign_material(rose, mats["accent2"] if i % 3 == 2 else mats["accent"])
            decor_objs.append(rose)
            leaf = _leaf(f"{name}_lf{i}", mats["green"], size=0.016)
            leaf.location = (x * inset + nx * 0.012, y * inset + ny * 0.012, height - 0.001)
            leaf.rotation_euler = (0, 0, math.atan2(ny, nx))
            decor_objs.append(leaf)
        for i in range(count - 1):
            p = ring[(from_i + step // 2 + i * step) % n]
            x, y, nx, ny = p
            fl = _drop_flower(f"{name}_fl{i}", mats["frosting"], mats["accent2"], size=0.012)
            fl.location = (x * 0.68, y * 0.68, height)
            decor_objs.append(fl)
        parts.extend(decor_objs)
    elif decor == "berries":
        ring_n = max(6, round(perim / 0.052))
        ring = k.cake_points(shape, dia * 0.74, ring_n)
        bs = []
        for i, (x, y, nx, ny) in enumerate(ring):
            s = _strawberry(f"{name}_sb{i}", mats["red"], mats["choc"])
            s.location = (x, y, height - 0.001)
            s.rotation_euler = (0, 0, math.atan2(ny, nx))
            bs.append(s)
        parts.extend(bs)
    elif decor == "stars":
        moon = _gold_moon(f"{name}_moon", mats["gold"], r=e * 0.32)
        moon.location = (-e * 0.4, 0, height)
        parts.append(moon)
        for i in range(8):
            a = r() * k.TAU
            d = e * (0.35 + r() * 0.45)
            x, y = math.cos(a) * d, math.sin(a) * d
            if x < -e * 0.1:
                continue
            st = _gold_star(f"{name}_st{i}", mats["gold"], r=0.006 + r() * 0.007)
            st.location = (x, y, height)
            st.rotation_euler = (0, 0, r() * k.TAU)
            parts.append(st)
    elif decor == "flowers":
        for i in range(7):
            a = -0.9 + i * 0.3
            d = e * (0.55 + (i % 2) * 0.12)
            x, y = math.cos(a + math.pi) * d, math.sin(a + math.pi) * d
            fl = _drop_flower(f"{name}_fw{i}", mats["accent"] if i % 2 else mats["frosting"], mats["accent2"], size=0.016)
            fl.location = (x, y, height)
            parts.append(fl)
    elif decor == "dots":
        # flat fondant dots; none may overlap, cross a corner or touch the piping
        half = dia * 0.92 / 2

        def scatter(n, u_max, v_lo, v_hi):
            out = []
            for _ in range(400):
                rr = 0.006 + r() * 0.0075
                u, v = (r() * 2 - 1) * (u_max - rr), v_lo + rr + r() * (v_hi - v_lo - 2 * rr)
                if len(out) < n and all(math.hypot(u - a, v - b) > rr + c + 0.005 for a, b, c in out):
                    out.append((u, v, rr))
            return out

        def dot(loc, rot, rr):
            d = k.lathe(f"{name}_dot", [(0, 0), (rr, 0), (rr, 0.0008), (rr * 0.93, 0.0016), (0, 0.0018)], n=32)
            d.location, d.rotation_euler = loc, rot
            k.assign_material(d, mats["accent"])
            parts.append(d)

        for s in range(4):
            a = s * math.pi / 2
            for u, v, rr in scatter(9, half - 0.014, 0.014, height - 0.012):
                dot((math.cos(a) * half - math.sin(a) * u, math.sin(a) * half + math.cos(a) * u, v),
                    (math.pi / 2, 0, a + math.pi / 2), rr)
        for u, v, rr in scatter(16, half - 0.02, -half + 0.02, half - 0.02):
            dot((u, v, height), (0, 0, 0), rr)
    elif decor == "sprinkles":
        pal = [k.mat_glossy(f"{name}_spr{i}", c, 0.3) for i, c in
               enumerate(["#e94f6a", "#f4c542", "#4fb0e4", "#7ccf73", "#b07be0"])]
        for i in range(140):
            x, y = (r() * 2 - 1) * e * 0.88, (r() * 2 - 1) * e * 0.88
            if math.hypot(x, y) > e * 0.9:
                continue
            sp = k.variant("sprinkle", 0, _sprinkle, 1)
            sp.location = (x, y, height + 0.002)
            sp.rotation_euler = (math.pi / 2, 0, r() * k.TAU)
            k.assign_material(sp, pal[i % len(pal)])
            parts.append(sp)

    cake = k.join_into(parts[0], parts[1:])
    cake.name = name
    bpy.ops.object.select_all(action="DESELECT")
    cake.select_set(True)
    bpy.context.view_layer.objects.active = cake
    bpy.ops.object.shade_smooth()
    cake["height"] = height
    cake["shape"] = shape
    return cake


def build_catalog(catalog, dia_in=8):
    """Builds every (opts, label) entry in catalog. Returns [(obj, label), ...], each obj at
    local origin (not yet positioned) with obj["label"] and obj["height"] set."""
    out = []
    for i, (opts, label) in enumerate(catalog):
        cake = build_display_cake(f"cake_{i:02d}", dia_in=dia_in, seed=i * 31 + 7, **opts)
        cake["label"] = label
        out.append((cake, label))
    return out
