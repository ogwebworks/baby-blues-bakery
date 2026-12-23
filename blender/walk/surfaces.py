"""Scanned, weathered materials for the walkthrough. Everything is mapped in world metres."""
import os
import bpy

ASSETS = os.environ.get("WALK_ASSETS") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets"))
POLY = os.path.join(ASSETS, "polyhaven")


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


class Nodes:
    """Tiny wrapper so a material reads top to bottom."""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.bsdf = next(n for n in self.t.nodes if n.type == "BSDF_PRINCIPLED")

    def add(self, kind, **inputs):
        n = self.t.nodes.new(kind)
        for key, val in inputs.items():
            if hasattr(n, key) and key not in n.inputs:
                setattr(n, key, val)
            else:
                self.put(n.inputs[key.replace("_", " ")] if key.replace("_", " ") in n.inputs else n.inputs[key], val)
        return n

    def put(self, socket, val):
        if isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, socket)
        else:
            socket.default_value = val

    def math(self, op, a, b=0.0, clamp=False):
        n = self.t.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self.put(n.inputs[0], a); self.put(n.inputs[1], b)
        return n.outputs[0]

    def ramp(self, v, lo, hi, a=0.0, b=1.0):
        n = self.t.nodes.new("ShaderNodeMapRange")
        self.put(n.inputs["Value"], v)
        for k, x in (("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)): n.inputs[k].default_value = x
        return n.outputs[0]

    def mix(self, fac, a, b, mode="MIX"):
        n = self.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
        self.put(n.inputs[0], fac); self.put(n.inputs[6], a); self.put(n.inputs[7], b)
        return n.outputs[2]

    def noise(self, vec, scale, detail=6.0, rough=0.6, distort=0.0):
        n = self.t.nodes.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], vec)
        for k, x in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", distort)): n.inputs[k].default_value = x
        return n.outputs[0]

    def coords(self, scale=1.0, stretch=(1, 1, 1), per_piece=True):
        """World position, shifted by a random amount for each separate board or slab"""
        geo = self.t.nodes.new("ShaderNodeNewGeometry")
        v = geo.outputs["Position"]
        if per_piece:
            c = self.t.nodes.new("ShaderNodeCombineXYZ")
            r = geo.outputs["Random Per Island"]
            self.put(c.inputs[0], self.math("MULTIPLY", r, 7.3)); self.put(c.inputs[1], self.math("MULTIPLY", r, 3.1)); self.put(c.inputs[2], self.math("MULTIPLY", r, 11.7))
            a = self.t.nodes.new("ShaderNodeVectorMath"); self.put(a.inputs[0], v); self.put(a.inputs[1], c.outputs[0]); v = a.outputs[0]
        m = self.t.nodes.new("ShaderNodeMapping"); self.put(m.inputs["Vector"], v)
        m.inputs["Scale"].default_value = tuple(scale * s for s in stretch)
        return m.outputs[0]

    def image(self, folder, which, vec, blend=0.15):
        n = self.t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(POLY, folder, which + ".jpg"), check_existing=True)
        n.projection = "BOX"; n.projection_blend = blend
        if which != "diff": n.image.colorspace_settings.name = "Non-Color"
        self.put(n.inputs["Vector"], vec)
        return n.outputs[0]

    def grey(self, col):
        n = self.t.nodes.new("ShaderNodeRGBToBW"); self.put(n.inputs[0], col); return n.outputs[0]

    def pos(self):
        s = self.t.nodes.new("ShaderNodeSeparateXYZ")
        self.put(s.inputs[0], self.t.nodes.new("ShaderNodeNewGeometry").outputs["Position"])
        return s.outputs

    def edge_dirt(self, dist=0.03, samples=4):
        n = self.t.nodes.new("ShaderNodeAmbientOcclusion"); n.samples = samples
        n.inputs["Distance"].default_value = dist
        return self.math("SUBTRACT", 1.0, n.outputs["AO"], clamp=True)

    def bump(self, height, strength=0.3, dist=0.002, prev=None):
        n = self.t.nodes.new("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength; n.inputs["Distance"].default_value = dist
        self.put(n.inputs["Height"], height)
        if prev is not None: self.put(n.inputs["Normal"], prev)
        return n.outputs[0]

    def done(self, color=None, rough=None, normal=None, metal=None, **extra):
        i = self.bsdf.inputs
        for key, v in (("Base Color", color), ("Roughness", rough), ("Normal", normal), ("Metallic", metal)):
            if v is not None: self.put(i[key], v)
        for key, v in extra.items(): self.put(i[key.replace("_", " ")], v)
        return self.mat


def painted_wood(name, color, grain=0.5, rough=0.42, wear=1.0, along="z"):
    """Brushed house paint over sawn timber: grain and knots show through, dirt sits in the joints,
    splash-back greys the bottom boards and a few chips show the wood."""
    n = Nodes(name)
    st = {"z": (1, 1, 1), "x": (1, 1, 1)}[along]
    v = n.coords(0.9, st)
    if along == "x":
        v.node.inputs["Rotation"].default_value = (0, 1.5708, 0)
    wood = n.grey(n.image("rough_wood", "diff", v))
    base = srgb(color)
    big = n.noise(n.coords(1.0, per_piece=False), 1.1, 4)
    piece = n.t.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    shade = n.math("ADD", n.ramp(big, 0.3, 0.7, 0.86, 1.08), n.ramp(piece, 0, 1, -0.07, 0.07))
    hsv = n.t.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Color"].default_value = base
    n.put(hsv.inputs["Value"], shade); n.put(hsv.inputs["Saturation"], n.ramp(big, 0.3, 0.7, 0.9, 1.05))
    col = hsv.outputs[0]
    col = n.mix(n.ramp(wood, 0.06, 0.3, 0.32 * wear, 0.0), col, srgb("#2b4a50") if color != "#efe9dc" else srgb("#8d8470"))
    dirt = n.edge_dirt(0.02)
    col = n.mix(n.math("MULTIPLY", dirt, 0.75 * wear, True), col, srgb("#26302f"))
    low = n.math("MULTIPLY", n.ramp(n.pos()[2], 0.0, 0.42, 1.0, 0.0), n.ramp(n.noise(n.coords(1, per_piece=False), 7, 8), 0.35, 0.7))
    col = n.mix(n.math("MULTIPLY", low, 0.5 * wear, True), col, srgb("#6f6a5a"))
    chips = n.math("MULTIPLY", n.ramp(n.noise(n.coords(1, (1, 1, 0.35)), 38, 5), 0.71, 0.73), n.ramp(big, 0.5, 0.62), True)
    col = n.mix(n.math("MULTIPLY", chips, 0.85 * wear, True), col, srgb("#8d7a62"))
    b = n.bump(wood, grain, 0.0035)
    b = n.bump(n.noise(n.coords(1, (1, 1, 0.08)), 420, 2), 0.12, 0.0006, b)
    b = n.bump(chips, -0.4, 0.0006, b)
    return n.done(col, n.ramp(n.noise(n.coords(1), 9, 4), 0.3, 0.7, rough - 0.08, rough + 0.16), b)


def raw_timber(name, along="z", tint="#8a5a34"):
    """Rough-sawn cedar, stained and sun-bleached, as round the shop door."""
    n = Nodes(name)
    v = n.coords(1.15)
    if along == "x": v.node.inputs["Rotation"].default_value = (0, 1.5708, 0)
    g = n.grey(n.image("rough_wood", "diff", v))
    cr = n.t.nodes.new("ShaderNodeValToRGB"); n.put(cr.inputs[0], n.ramp(g, 0.03, 0.42))
    e = cr.color_ramp.elements; e[0].color = srgb("#2a170c"); e[1].color = srgb("#b98855")
    m = cr.color_ramp.elements.new(0.45); m.color = srgb(tint)
    col = n.mix(n.math("MULTIPLY", n.edge_dirt(0.03), 0.7), cr.outputs[0], srgb("#1c110a"))
    return n.done(col, 0.78, n.bump(g, 0.9, 0.006))


def scanned(name, folder, scale, tint=None, amount=0.5, bump=1.0, bump_dist=0.004, bright=1.0, rough=(0.5, 0.95), per_piece=True, extra=None):
    n = Nodes(name)
    v = n.coords(scale, per_piece=per_piece)
    d = n.image(folder, "diff", v)
    col = d
    if tint:
        hs = n.t.nodes.new("ShaderNodeHueSaturation"); n.put(hs.inputs["Color"], d); hs.inputs["Saturation"].default_value = 1 - amount
        hs.inputs["Value"].default_value = bright; col = n.mix(1.0, hs.outputs[0], srgb(tint), "MULTIPLY")
    if extra: col = extra(n, col)
    return n.done(col, n.ramp(n.grey(n.image(folder, "rough", v)), 0, 1, *rough), n.bump(n.grey(d), bump, bump_dist))


def sidewalk():
    def stains(n, col):
        w = n.coords(1, per_piece=False)
        col = n.mix(n.math("MULTIPLY", n.ramp(n.noise(w, 1.7, 7, 0.65, 0.6), 0.5, 0.78), 0.6, True), col, srgb("#4a443b"))
        spots = n.t.nodes.new("ShaderNodeTexVoronoi"); n.put(spots.inputs["Vector"], w); spots.inputs["Scale"].default_value = 3.1
        gum = n.math("MULTIPLY", n.ramp(spots.outputs["Distance"], 0.05, 0.065, 1, 0), n.ramp(n.noise(w, 0.9), 0.5, 0.55), True)
        col = n.mix(n.math("MULTIPLY", gum, 0.6), col, srgb("#2e2a26"))
        return n.mix(n.math("MULTIPLY", n.edge_dirt(0.05), 0.9, True), col, srgb("#2b2721"))
    return scanned("Sidewalk", "concrete_floor_02", 0.55, "#efe4d4", 0.75, 0.6, 0.0025, 3.6, extra=stains)


def simple(name, color, rough=0.5, metal=0.0, **kw):
    n = Nodes(name)
    b = n.bump(n.noise(n.coords(1), 60, 5), 0.06, 0.001)
    r = n.ramp(n.noise(n.coords(1), 14, 6), 0.3, 0.7, max(rough - 0.08, 0.02), min(rough + 0.12, 1))
    return n.done(srgb(color), r, b, metal, **kw)


def brushed_steel():
    """Worktop steel: fine lengthwise brushing, faint wipe marks and small scratches"""
    n = Nodes("Brushed steel"); g = n.noise(n.coords(1, (3, 900, 900), False), 1.0, 3); w = n.noise(n.coords(1, per_piece=False), 3.0, 4, .5, .4)
    scr = n.math("MULTIPLY", n.ramp(n.noise(n.coords(1, (9, 260, 1), False), 1.0, 2), .70, .74), .5, True)
    r = n.math("ADD", n.ramp(g, .3, .7, .24, .36), n.ramp(w, .35, .65, 0, .05))
    return n.done(n.mix(scr, srgb("#c2c2c0"), srgb("#8f8f8d")), r, n.bump(g, .10, .0002), 1.0)


def emitter(name, color, strength):
    n = Nodes(name)
    n.bsdf.inputs["Base Color"].default_value = srgb(color)
    n.bsdf.inputs["Emission Color"].default_value = srgb(color); n.bsdf.inputs["Emission Strength"].default_value = strength
    return n.mat


def printed(name, path, rough=0.35, alpha=False, emit=0.0):
    n = Nodes(name)
    t = n.t.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
    n.put(n.bsdf.inputs["Base Color"], t.outputs[0]); n.bsdf.inputs["Roughness"].default_value = rough
    if alpha: n.put(n.bsdf.inputs["Alpha"], t.outputs[1])
    if emit:
        n.put(n.bsdf.inputs["Emission Color"], t.outputs[0]); n.bsdf.inputs["Emission Strength"].default_value = emit
    return n.mat
