# Shared bpy helpers: materials, shape perimeters, and piped-icing primitives (beads, shells,
# rosettes) built as real geometry, not textures. Mirrors the spirit of the site's kit.ts/
# products.ts but is written idiomatically for Blender (modifiers, curves, bmesh).
import bpy
import bmesh
import math
import os
import random
from mathutils import Vector, noise as mnoise

TAU = math.pi * 2


def rng(seed):
    r = random.Random(seed)
    return lambda: r.random()


# --------------------------------------------------------------------------- materials
def _new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes["Principled BSDF"]


def hex_to_rgb(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    # sRGB -> linear, so colors picked as web hex match what they look like on screen
    def to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (to_lin(r), to_lin(g), to_lin(b), 1.0)


def mat_simple(name, color_hex, roughness=0.5, metallic=0.0):
    m, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = hex_to_rgb(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def mat_emissive(name, color_hex, strength=3.0, roughness=0.5):
    """A visibly lit LED strip: emits real light (via the Principled BSDF's own emission
    inputs, so it still shows up as a normal surface in reflections) instead of just being
    a painted-on light color with no actual illumination."""
    m, bsdf = _new_mat(name)
    rgb = hex_to_rgb(color_hex)
    bsdf.inputs["Base Color"].default_value = rgb
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = rgb
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def mat_frosting(name, color_hex, roughness=0.38, sss=0.12):
    """Buttercream: soft sheen, slight SSS, tiny roughness variation via noise so it isn't
    perfectly uniform CG smooth."""
    m, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = hex_to_rgb(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (0.01, 0.006, 0.004)
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 180.0
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = roughness - 0.07
    ramp.inputs["To Max"].default_value = roughness + 0.1
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    # spatula drag: long horizontal streaks around the sides
    coord = nt.nodes.new("ShaderNodeTexCoord")
    stretch = nt.nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (9.0, 9.0, 110.0)
    streak = nt.nodes.new("ShaderNodeTexNoise")
    streak.inputs["Scale"].default_value = 1.0
    streak.inputs["Detail"].default_value = 3.0
    drag = nt.nodes.new("ShaderNodeBump")
    drag.inputs["Strength"].default_value = 0.45
    drag.inputs["Distance"].default_value = 0.0018
    nt.links.new(coord.outputs["Object"], stretch.inputs["Vector"])
    nt.links.new(stretch.outputs["Vector"], streak.inputs["Vector"])
    nt.links.new(streak.outputs[0], drag.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], drag.inputs["Normal"])
    nt.links.new(drag.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_glossy(name, color_hex, roughness=0.08):
    m, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = hex_to_rgb(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.6
    return m


def mat_chocolate(name, color_hex="#3a2115"):
    return mat_glossy(name, color_hex, roughness=0.22)


def mat_checker_floor(name, tile_size=0.3, color_a="#161615", color_b="#e9e5d8",
                       roughness=0.32, mapping_scale=None):
    """Black/white checkerboard, native Checker Texture (so it exports resolution-independent),
    with a touch of noise-driven roughness variation so it doesn't read as a flat CG tile."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    coord = nt.nodes.new("ShaderNodeTexCoord")
    scale = mapping_scale if mapping_scale is not None else (1.0 / tile_size)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    checker = nt.nodes.new("ShaderNodeTexChecker")
    checker.inputs["Scale"].default_value = 1.0
    checker.inputs["Color1"].default_value = hex_to_rgb(color_a)
    checker.inputs["Color2"].default_value = hex_to_rgb(color_b)
    nt.links.new(mapping.outputs["Vector"], checker.inputs["Vector"])
    grime = nt.nodes.new("ShaderNodeTexNoise")
    grime.inputs["Scale"].default_value = 0.7
    grime.inputs["Detail"].default_value = 9.0
    grime.inputs["Roughness"].default_value = 0.65
    wear = nt.nodes.new("ShaderNodeMapRange")
    wear.inputs["From Min"].default_value = 0.45
    wear.inputs["From Max"].default_value = 0.8
    wear.inputs["To Max"].default_value = 0.06
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    nt.links.new(mapping.outputs["Vector"], grime.inputs["Vector"])
    nt.links.new(grime.outputs[0], wear.inputs["Value"])
    nt.links.new(wear.outputs["Result"], mixc.inputs[0])
    nt.links.new(checker.outputs["Color"], mixc.inputs[6])
    mixc.inputs[7].default_value = hex_to_rgb("#8d8576")
    nt.links.new(mixc.outputs[2], bsdf.inputs["Base Color"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale * 6.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = roughness - 0.08
    ramp.inputs["To Max"].default_value = roughness + 0.1
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_image(name, image_path, roughness=0.65, use_alpha=False, emission_strength=0.0):
    """A material whose Base Color (and optionally Alpha) comes from a baked image, for
    printed/painted elements (menu boards, signs, labels) that are easier as 2D art than shaders."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    img = bpy.data.images.load(image_path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if use_alpha:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else m.blend_method
    if emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


def mat_glass(name="Glass", roughness=0.0, smudge=0.0):
    """Thin architectural glass. A refractive Principled pane blocks direct light when caustics are
    off, which left everything behind glass black, so light passes straight through here and only
    the Fresnel reflection is glossy."""
    m, _ = _new_mat(name)
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    out = new("ShaderNodeOutputMaterial")
    mix = new("ShaderNodeMixShader")
    clear = new("ShaderNodeBsdfTransparent")
    clear.inputs["Color"].default_value = (0.97, 0.98, 0.98, 1)
    gloss = new("ShaderNodeBsdfAnisotropic")
    gloss.inputs["Roughness"].default_value = roughness
    fres = new("ShaderNodeFresnel")
    geo = new("ShaderNodeNewGeometry")
    ior = new("ShaderNodeMapRange")
    ior.inputs["To Min"].default_value = 1.5
    ior.inputs["To Max"].default_value = 1 / 1.5
    link(geo.outputs["Backfacing"], ior.inputs["Value"])
    link(ior.outputs["Result"], fres.inputs["IOR"])
    link(clear.outputs[0], mix.inputs[1])
    link(gloss.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs["Surface"])
    if smudge > 0:
        coord = new("ShaderNodeTexCoord")
        noise = new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 5.0
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Distortion"].default_value = 1.5
        haze = new("ShaderNodeMapRange")
        haze.inputs["From Min"].default_value = 0.52
        haze.inputs["From Max"].default_value = 0.78
        haze.inputs["To Max"].default_value = smudge
        add = new("ShaderNodeMath")
        rough = new("ShaderNodeMath")
        rough.operation = "MULTIPLY"
        rough.inputs[1].default_value = 4.0
        link(coord.outputs["Object"], noise.inputs["Vector"])
        link(noise.outputs[0], haze.inputs["Value"])
        link(fres.outputs[0], add.inputs[0])
        link(haze.outputs["Result"], add.inputs[1])
        link(add.outputs[0], mix.inputs[0])
        link(haze.outputs["Result"], rough.inputs[0])
        link(rough.outputs[0], gloss.inputs["Roughness"])
    else:
        link(fres.outputs[0], mix.inputs[0])
    return m


def mat_baked(name, light_hex, dark_hex, roughness=0.62):
    """Baked dough: patchy browning plus crumb-scale bump."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    coord = new("ShaderNodeTexCoord")
    patches = new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 38.0
    patches.inputs["Detail"].default_value = 6.0
    ramp = new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[1].position = 0.66
    ramp.color_ramp.elements[0].color = hex_to_rgb(dark_hex)
    ramp.color_ramp.elements[1].color = hex_to_rgb(light_hex)
    crumb = new("ShaderNodeTexNoise")
    crumb.inputs["Scale"].default_value = 420.0
    crumb.inputs["Detail"].default_value = 5.0
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.0008
    link(coord.outputs["Object"], patches.inputs["Vector"])
    link(coord.outputs["Object"], crumb.inputs["Vector"])
    link(patches.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])
    link(crumb.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Radius"].default_value = (0.01, 0.006, 0.003)
    return m


def mat_berry(name, color_hex):
    """Strawberry skin: glossy red with small pale seeds set in dimples."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    coord = new("ShaderNodeTexCoord")
    cells = new("ShaderNodeTexVoronoi")
    cells.inputs["Scale"].default_value = 260.0
    ramp = new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.17
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[0].color = hex_to_rgb("#d9b25a")
    ramp.color_ramp.elements[1].color = hex_to_rgb(color_hex)
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.0006
    link(coord.outputs["Object"], cells.inputs["Vector"])
    link(cells.outputs["Distance"], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])
    link(cells.outputs["Distance"], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.35
    return m


def mat_paint(name, color_hex, roughness=0.6):
    """Rolled wall paint: orange-peel bump and slightly uneven tone and sheen."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    c = hex_to_rgb(color_hex)
    coord = new("ShaderNodeTexCoord")
    broad = new("ShaderNodeTexNoise")
    broad.inputs["Scale"].default_value = 1.7
    broad.inputs["Detail"].default_value = 6.0
    ramp = new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[0].color = (c[0] * 0.88, c[1] * 0.88, c[2] * 0.87, 1)
    ramp.color_ramp.elements[1].color = c
    peel = new("ShaderNodeTexNoise")
    peel.inputs["Scale"].default_value = 260.0
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.0006
    link(coord.outputs["Object"], broad.inputs["Vector"])
    link(coord.outputs["Object"], peel.inputs["Vector"])
    link(broad.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])
    link(peel.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = roughness
    return m


def mat_wood(name, folder, repeat=0.9):
    """Scanned wood (diff/rough/nor jpgs) box-projected in real-world metres."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    coord = new("ShaderNodeTexCoord")
    mapping = new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1 / repeat,) * 3
    link(coord.outputs["Object"], mapping.inputs["Vector"])

    def tex(fname, data):
        t = new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(folder, fname), check_existing=True)
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        t.projection = "BOX"
        t.projection_blend = 0.1
        link(mapping.outputs[0], t.inputs["Vector"])
        return t.outputs["Color"]

    link(tex("diff.jpg", False), bsdf.inputs["Base Color"])
    link(tex("rough.jpg", True), bsdf.inputs["Roughness"])
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    bump.inputs["Distance"].default_value = 0.0005
    link(tex("diff.jpg", False), bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    return m


def mat_steel(name="Steel"):
    m, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.62, 0.63, 0.65, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Metallic"].default_value = 1.0
    return m


def mat_colorfield(name, color_a, color_b, roughness=0.8, angle=0.4):
    """Abstract colour-field canvas: soft-edged painted bands with brushy, wandering borders."""
    m, bsdf = _new_mat(name)
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    coord = new("ShaderNodeTexCoord")
    split = new("ShaderNodeSeparateXYZ")
    wobble = new("ShaderNodeTexNoise")
    wobble.inputs["Scale"].default_value = 3.2
    wobble.inputs["Detail"].default_value = 9.0
    amount = new("ShaderNodeMath")
    amount.operation = "MULTIPLY_ADD"
    amount.inputs[1].default_value = 0.34
    amount.inputs[2].default_value = angle * 0.1 - 0.17
    add = new("ShaderNodeMath")
    ramp = new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    a, b = hex_to_rgb(color_a), hex_to_rgb(color_b)
    deep = tuple(c * 0.35 for c in a[:3]) + (1,)
    stops = [(0.0, deep), (0.27, deep), (0.31, a), (0.52, a), (0.57, b), (0.8, b), (0.86, (0.9, 0.86, 0.78, 1))]
    e[0].position, e[0].color = stops[0]
    e[1].position, e[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        e.new(pos).color = col
    link(coord.outputs["Generated"], split.inputs[0])
    link(coord.outputs["Object"], wobble.inputs["Vector"])
    link(wobble.outputs[0], amount.inputs[0])
    link(split.outputs["Z"], add.inputs[0])
    link(amount.outputs[0], add.inputs[1])
    link(add.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    return m


def mat_plastic(name="Plastic"):
    m, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Transmission Weight"].default_value = 0.85
    bsdf.inputs["IOR"].default_value = 1.45
    return m


# --------------------------------------------------------------------------- shape perimeters
# Each returns a list of (x, z, nx, nz) tuples: a point on the outline and its outward normal,
# matching the intent of products.ts's edgePoints()/cakeShape().

def _normals_from_loop(pts):
    out = []
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i - 1]
        x1, z1 = pts[(i + 1) % n]
        # outward normal: perpendicular to the local tangent, pointing away from the centroid
        tx, tz = x1 - x0, z1 - z0
        nx, nz = tz, -tx
        L = math.hypot(nx, nz) or 1.0
        out.append((pts[i][0], pts[i][1], nx / L, nz / L))
    return out


def round_points(dia, n=64):
    r = dia / 2
    pts = [(math.cos(TAU * i / n) * r, math.sin(TAU * i / n) * r) for i in range(n)]
    return _normals_from_loop(pts)


def rounded_rect_points(w, d, corner, n=64):
    # n points spread proportionally over the 4 straight sides + 4 rounded corners
    segs = []
    x, z = w / 2, d / 2
    corners = [(-x + corner, -z + corner, math.pi, 1.5 * math.pi),
               (x - corner, -z + corner, 1.5 * math.pi, TAU),
               (x - corner, z - corner, 0, 0.5 * math.pi),
               (-x + corner, z - corner, 0.5 * math.pi, math.pi)]
    pts = []
    per_corner = max(2, n // 16)
    for i in range(4):
        cx, cz, a0, a1 = corners[i]
        for k in range(per_corner):
            a = a0 + (a1 - a0) * k / per_corner
            pts.append((cx + math.cos(a) * corner, cz + math.sin(a) * corner))
        nxc, nzc, _, _ = corners[(i + 1) % 4]
        steps = max(2, n // 8)
        for k in range(steps):
            t = k / steps
            pts.append((cx + math.cos(a1) * corner + (nxc + math.cos(corners[(i + 1) % 4][2]) * corner - (cx + math.cos(a1) * corner)) * t,
                        cz + math.sin(a1) * corner + (nzc + math.sin(corners[(i + 1) % 4][2]) * corner - (cz + math.sin(a1) * corner)) * t))
    return _normals_from_loop(pts)


def heart_points(w, n=160):
    raw = []
    for i in range(n):
        t = TAU * i / n
        hx = 16 * math.sin(t) ** 3
        hz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        raw.append((hx, hz))
    xs = [p[0] for p in raw]; zs = [p[1] for p in raw]
    cx, cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
    k = w / (max(xs) - min(xs))
    pts = [((x - cx) * k, (z - cz) * k) for x, z in raw]
    return _normals_from_loop(pts)


def sheet_points(w, n=64):
    return rounded_rect_points(w * 1.55, w * 1.08, w * 0.01, n)


def cake_points(shape, dia, n=64):
    if shape == "round":
        return round_points(dia, n)
    if shape == "square":
        return rounded_rect_points(dia * 0.92, dia * 0.92, 0.012, n)
    if shape == "heart":
        return heart_points(dia * 1.08, max(n, 12))
    return sheet_points(dia, n)


# --------------------------------------------------------------------------- geometry builders
def new_object(mesh_data, name):
    obj = bpy.data.objects.new(name, mesh_data)
    bpy.context.collection.objects.link(obj)
    return obj


def prism_from_points(pts, height, name):
    """A vertical prism: flat bottom/top caps following the (x,z) outline, straight sides."""
    bm = bmesh.new()
    bottom = [bm.verts.new((x, z, 0)) for x, z, _, _ in pts]
    top = [bm.verts.new((x, z, height)) for x, z, _, _ in pts]
    bm.verts.ensure_lookup_table()
    bm.faces.new(reversed(bottom))
    bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return new_object(me, name)


def add_bevel(obj, width=0.004, segments=3, limit_angle=math.radians(45)):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = limit_angle
    return mod


def rounded_box(w, h, d, name, bevel=0.01, segments=3):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (w, d, h)
    obj.location.z = h / 2
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    add_bevel(obj, width=bevel, segments=segments)
    return obj


def lathe(name, profile, n=64, half=None, power=2.0, rib=0.0, rib_n=0, ribbed=(), wave_z=0.0,
          wave_n=0, jitter=0.0, seed=0, drip=0.0):
    """Surface of revolution from (radius, z) points. With `half`, radii are fractions of a
    superellipse (power 2 = oval, 5 = rounded box). `jitter` pushes points about with smooth
    noise so nothing is machine-perfect; `drip` lets the first ring run down unevenly."""
    bm = bmesh.new()
    hw, hd = half or (1.0, 1.0)
    rings = []
    for j, (r, z) in enumerate(profile):
        if r == 0:
            rings.append([bm.verts.new((0, 0, z))])
            continue
        ring = []
        for i in range(n):
            a = TAU * i / n
            ca, sa = math.cos(a), math.sin(a)
            e = (abs(ca) ** power + abs(sa) ** power) ** (-1 / power)
            rr = r * e * (1 + (rib * math.cos(rib_n * a) if j in ribbed else 0))
            x, y, zz = ca * rr * hw, sa * rr * hd, z + wave_z * math.sin(wave_n * a + seed)
            if jitter:
                p = Vector((x * 55 + seed * 7.3, y * 55, z * 55))
                x += mnoise.noise(p) * jitter
                y += mnoise.noise(p + Vector((9, 0, 0))) * jitter
                if j not in (0,):
                    zz += mnoise.noise(p + Vector((0, 9, 0))) * jitter * 0.6
            if drip and j == 0:
                zz -= max(0.0, mnoise.noise(Vector((ca * 3 + seed, sa * 3, 1.7)))) * drip
            ring.append(bm.verts.new((x, y, zz)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            i2 = (i + 1) % n
            if len(a) == 1 and len(b) == 1:
                break
            if len(a) == 1:
                bm.faces.new((a[0], b[i2], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[i2], b[0]))
            else:
                bm.faces.new((a[i], a[i2], b[i2], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # light bakes start from the outside face
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return new_object(me, name)


_variants = {}


def variant(key, index, make, count=5):
    """Repeated piping: builds `count` differently-seeded originals once, then hands out copies."""
    slot = (key, index % count)
    if slot not in _variants:
        proto = make(slot[1])
        for c in list(proto.users_collection):
            c.objects.unlink(proto)
        _variants[slot] = proto
    o = _variants[slot].copy()
    o.data = o.data.copy()
    bpy.context.collection.objects.link(o)
    return o


def bead_mesh(name, radius=0.006, squash=0.82):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=14, ring_count=10)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale.z = squash
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def swept_tube(name, centerline, radii, n_sides=10, flute=0.0, cap_start=True, cap_end=True):
    """A tube of varying radius along an explicit centerline - built directly as ring lofts,
    so the taper is exact and predictable. `flute` adds angular ridges (star-tip texture)."""
    bm = bmesh.new()
    rings = []
    n = len(centerline)
    for i in range(n):
        cx, cy, cz = centerline[i]
        rad = radii[i]
        # local frame: tangent along the centerline, roughly-stable up/right axes
        nxt = centerline[min(i + 1, n - 1)]
        prv = centerline[max(i - 1, 0)]
        tx, ty, tz = nxt[0] - prv[0], nxt[1] - prv[1], nxt[2] - prv[2]
        tl = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        tx, ty, tz = tx / tl, ty / tl, tz / tl
        # pick a reference "up" not parallel to tangent
        up = (0, 0, 1) if abs(tz) < 0.9 else (1, 0, 0)
        rx_, ry_, rz_ = (ty * up[2] - tz * up[1], tz * up[0] - tx * up[2], tx * up[1] - ty * up[0])
        rl = math.sqrt(rx_ * rx_ + ry_ * ry_ + rz_ * rz_) or 1.0
        rx_, ry_, rz_ = rx_ / rl, ry_ / rl, rz_ / rl
        ux_, uy_, uz_ = (ry_ * tz - rz_ * ty, rz_ * tx - rx_ * tz, rx_ * ty - ry_ * tx)
        ring = []
        for k in range(n_sides):
            ang = TAU * k / n_sides
            rr = rad * (1.0 + flute * math.cos(ang * 4.0)) if rad > 0 else 0.0
            px = cx + (rx_ * math.cos(ang) + ux_ * math.sin(ang)) * rr
            py = cy + (ry_ * math.cos(ang) + uy_ * math.sin(ang)) * rr
            pz = cz + (rz_ * math.cos(ang) + uz_ * math.sin(ang)) * rr
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    if cap_start and radii[0] > 0.00001:
        bm.faces.new(reversed(rings[0]))
    if cap_end and radii[-1] > 0.00001:
        bm.faces.new(rings[-1])
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_sides):
            k2 = (k + 1) % n_sides
            try:
                bm.faces.new((a[k], a[k2], b[k2], b[k]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = new_object(me, name)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    return obj


def shell_mesh(name, size=0.0085, seed=0):
    return variant(("shell", round(size, 5)), seed, lambda i: _shell_mesh(name, size, i))


def rosette_mesh(name, radius=0.019, seed=0, rings=3, height=0.019):
    radius = round(radius, 3)
    return variant(("rosette", radius, rings, height), seed,
                   lambda i: _rosette_mesh(name, radius, i, rings, height))


def _shell_mesh(name, size=0.0085, seed=0):
    """A piped shell: a rounded dome head (a real sphere, so it's reliably round) with a
    short fluted tail tapering to a point, like a star-tip shell pulled off in one stroke."""
    r = rng(seed)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=size, segments=14, ring_count=9, location=(0, 0, 0))
    head = bpy.context.active_object
    head.name = name + "_head"
    head.scale = (0.92, 1.0, 0.8)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    n = 8
    centerline, radii = [], []
    for i in range(n):
        t = i / (n - 1)
        y = size * 0.1 + t * size * 1.9
        z = size * 0.1 * (1.0 - t)
        centerline.append((0.0, y, z))
        radii.append(size * 0.82 * (1.0 - t ** 1.4) * (0.97 + r() * 0.06))
    tail = swept_tube(name + "_tail", centerline, radii, n_sides=10, flute=0.12, cap_start=False, cap_end=False)
    joined = join_into(head, [tail])
    joined.name = name
    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.shade_smooth()
    return joined


def _rosette_mesh(name, radius=0.019, seed=0, rings=3, height=0.019):
    """A piped rosette: built the reliable way, as stacked decreasing-radius coils (real
    torus geometry, so it's always valid) topped with a small tapered peak, like a piping
    tip spiraling up and lifting off at the top."""
    r = rng(seed)
    pieces = []
    for i in range(rings):
        t = i / max(1, rings - 1)
        major = radius * (1.0 - t * 0.6) * (0.95 + r() * 0.08)
        minor = radius * 0.3 * (1.0 - t * 0.2)
        bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                          major_segments=22, minor_segments=10,
                                          location=(0, 0, height * 0.1 + t * height * 0.5))
        ring = bpy.context.active_object
        ring.name = f"{name}_ring{i}"
        ring.rotation_euler = (0, 0, r() * TAU)
        bpy.ops.object.shade_smooth()
        pieces.append(ring)
    n = 6
    centerline = [(0.0, 0.0, height * 0.55 + (k / (n - 1)) * height * 0.4) for k in range(n)]
    radii = [radius * 0.22 * (1.0 - (k / (n - 1)) ** 1.3) for k in range(n)]
    tip = swept_tube(f"{name}_tip", centerline, radii, n_sides=8, flute=0.1, cap_start=True, cap_end=False)
    pieces.append(tip)
    base = pieces[0]
    joined = join_into(base, pieces[1:])
    joined.name = name
    bpy.ops.object.select_all(action="DESELECT")
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.shade_smooth()
    return joined


def join_into(target, extras):
    if not extras:
        return target
    bpy.ops.object.select_all(action="DESELECT")
    for o in extras:
        o.select_set(True)
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    return target


def assign_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def border_along(pts, y, unit_fn, mat, stride=1, scale=1.0, tilt_out=0.0):
    """Places a copy of unit_fn() at every `stride`-th perimeter point, oriented to the local
    outward normal, and returns one joined object."""
    bpy.ops.object.select_all(action="DESELECT")
    pieces = []
    for i in range(0, len(pts), stride):
        x, z, nx, nz = pts[i]
        u = unit_fn(i)
        u.location = (x + nx * 0.0015, z + nz * 0.0015, y)
        yaw = math.atan2(nz, nx)
        u.rotation_euler = (tilt_out, 0, yaw)
        u.scale = (scale, scale, scale)
        pieces.append(u)
    base = pieces[0]
    joined = join_into(base, pieces[1:])
    assign_material(joined, mat)
    joined.name = f"border_{len(pts)}"
    return joined


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def apply_all_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            obj.modifiers.remove(mod)
