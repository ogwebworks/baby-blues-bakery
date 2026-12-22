"""Bakes the Cycles lighting into web-ready models.

  python export_web.py --stage food|cakes|surf:<group>|env   (needs the scene saved by build)

Food keeps its light in vertex colours (alpha holds roughness); large flat surfaces get image
bakes. Everything is stored as sqrt(radiance / RANGE), decoded in the site's shader."""
import bpy, sys, os, math, time, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy_kit as k

RANGE = 4.0
V = __import__("mathutils").Vector
# every place the site's camera can stand (Blender space), for dropping faces nobody can see
EYES = [V(p) for p in [(-0.5, 2.9, 1.62), (-0.3, 2.9, 1.5), (1.95, -1.1, 1.55), (1.0, 1.0, 1.6), (2.0, -1.7, 0.98), (-0.3, -0.55, 1.05),
                       (0.8, -1.0, 1.0), (1.05, -1.6, 1.47), (0.45, -1.6, 1.47), (-1.0, -1.4, 1.5), (-2.59, -1.6, 1.43), (-2.6, -1.0, 1.7)]]
GLASS = ("CaseGlass", "FridgeGlass", "AcrylicDisplay", "ClearPET", "BreadBag", "StorefrontGlass")
SCANS = ("potted_plant", "croissant", "carrot_cake", "hamburger")
say = lambda *a: print(">>>", *a, flush=True)


def tag(o):
    """Which export group an object belongs to."""
    mats = [s.material.name for s in o.material_slots if s.material]
    n, m0 = o.name, mats[0] if mats else ""
    top = o
    while top.parent:
        top = top.parent
    t = top.name
    if n.startswith("wall_front") or t.startswith("design_standin"):
        return None
    if any(x in m0 for x in SCANS):
        return "scans"
    if o.type == "MESH" and n.startswith("cake_") and "label" in o:
        return n.split(".")[0]
    if m0.split(".")[0] in GLASS and len(mats) == 1:
        return "glass"
    if n.startswith("room_floor"): return "floor"
    if n.startswith("wall_back"): return "back"
    if n.startswith(("wall_", "room_")): return "sides"
    if n == "menu_board_panel": return "menu"
    if n == "order_sign_panel": return "sign"
    if n.startswith("stock_") or n.startswith(("cookie_", "cinnamon_", "cannoli_", "eclair_")) or "crumbs" in n: return "food"
    if o.type == "FONT": return "food"
    if n.startswith("cupstand_") or n.startswith(("shelf_pan_cup", "shelf_loaf", "shelf_fudge_piece", "shelf_cookiebox_cookie")): return "food"
    if n.startswith("piping_tip"): return "food"
    if n.startswith("fridge"): return "fridge"
    if t.startswith("counter"): return "counter"
    if n.startswith(("case_", "step_paper", "menucard", "sign_", "pastrytray")): return "case"
    return "props"


def pin_generated(o):
    """Generated coordinates follow the object's bounds, which joining changes; fix them to world space."""
    pts = [o.matrix_world @ V(c) for c in o.bound_box]
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    nt = o.data.materials[0].node_tree
    for l in list(nt.links):
        if l.from_socket.name == "Generated":
            to = l.to_socket
            geo, m = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
            m.inputs["Location"].default_value = [-a / max(b - a, 1e-6) for a, b in zip(lo, hi)]
            m.inputs["Scale"].default_value = [1 / max(b - a, 1e-6) for a, b in zip(lo, hi)]
            nt.links.new(geo.outputs["Position"], m.inputs["Vector"]); nt.links.new(m.outputs[0], to)


def flatten():
    """Real meshes with every modifier applied, world-space, no parents."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in list(bpy.data.objects):
        if o.type not in ("MESH", "FONT"):
            continue
        g = tag(o)
        if o.type == "FONT":
            o.data.resolution_u = 3
        elif o.name.startswith("wall_"):
            o.modifiers.clear()  # bevels here are thinner than a light-map texel and only show as lines
        elif o.name.endswith("_canvas"):
            pin_generated(o)
    dg.update()
    for o in list(bpy.data.objects):
        if o.type not in ("MESH", "FONT"):
            continue
        g = tag(o)
        if g is None:
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if g.startswith("cake_"):   # keep the cake's own origin so the site can find it
            n = bpy.data.objects.new("x_" + g, me); n.matrix_world = o.matrix_world.copy()
            n["label"], n["height"] = o["label"], o["height"]
        else:
            me.transform(o.matrix_world)
            if o.matrix_world.determinant() < 0:
                me.flip_normals()
            n = bpy.data.objects.new("x_" + o.name, me)
        n["g"] = g
        bpy.context.collection.objects.link(n)
        out.append((o, n))
    for o, n in out:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update()


def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def join(g, name):
    objs = [o for o in bpy.data.objects if o.get("g") == g]
    select(objs)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def hidden(o):
    """True for faces turned away from every camera position."""
    me, mw = o.data, o.matrix_world
    n = len(me.polygons)
    c, nn = np.empty(n * 3), np.empty(n * 3)
    me.polygons.foreach_get("center", c); me.polygons.foreach_get("normal", nn)
    c = c.reshape(-1, 3); nn = nn.reshape(-1, 3)
    R = np.array(mw.to_3x3()); c = c @ R.T + np.array(mw.translation); nn = nn @ np.linalg.inv(R)
    seen = np.zeros(n, bool)
    eyes = [np.array(e) for e in EYES]
    if o.get("height"):
        p = np.array(mw.translation); eyes.append(p + np.array([0, .75, .2]))
    for e in eyes:
        d = e - c
        seen |= (d * nn).sum(1) > -0.06 * np.linalg.norm(d, axis=1)
    return ~seen


def drop(o, mask):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(mask)[0]], context="FACES")
    bm.to_mesh(o.data); bm.free()


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def prep_materials():
    """Diffuse-only bake: metals become grey, subsurface off, glass left alone."""
    rough = {}
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        r = b.inputs["Roughness"]
        rough[m.name] = r.default_value
        if m.name.startswith(("Frosting", "Accent", "Leaf", "cupstand_frost", "shelf_pan_frost", "WhippedCream", "Pudding", "KeyLime", "PeanutCream", "CookiesCream")):
            rough[m.name] = 0.45
        b.inputs["Subsurface Weight"].default_value = 0
        if not b.inputs["Metallic"].is_linked and b.inputs["Metallic"].default_value > 0.5:
            b.inputs["Metallic"].default_value = 0
            rough[m.name] = 0.3
    return rough


def cycles(samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"; c = s.cycles
    c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 7, 4, 2, 40
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6
    b = s.render.bake
    b.use_pass_direct = b.use_pass_indirect = b.use_pass_diffuse = b.use_pass_emit = True
    b.use_pass_glossy = b.use_pass_transmission = False
    b.margin = 6; b.use_clear = True
    return b


def bake_vertices(o, rough):
    me = o.data
    # bump finer than the vertex spacing only turns into blotches
    for m in me.materials:
        for n in (m.node_tree.nodes if m and m.use_nodes else ()):
            if n.type == "BSDF_PRINCIPLED":
                for l in list(n.inputs["Normal"].links): m.node_tree.links.remove(l)
    a = me.color_attributes.new("Bake", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = a
    select([o])
    bpy.ops.object.bake(type="COMBINED", target="VERTEX_COLORS")
    a = me.color_attributes["Bake"]
    v = np.empty(len(me.vertices) * 4, np.float32); a.data.foreach_get("color", v)
    v = v.reshape(-1, 4)
    v[:, :3] = np.sqrt(np.clip(v[:, :3] / RANGE, 0, 1))
    al = np.full(len(v), 0.6, np.float32)
    for p in me.polygons:
        m = me.materials[p.material_index]
        al[list(p.vertices)] = rough.get(m.name, 0.6) if m else 0.6
    v[:, 3] = al
    a.data.foreach_set("color", v.ravel())


def remesh_cake(o):
    """Keeps the piping crisp, and cuts the smooth icing and board into an even grid for the light to sit on."""
    import bmesh
    mats = [m.name.split(".")[0] if m else "" for m in o.data.materials]
    smooth = [i for i, m in enumerate(mats) if m in ("Frosting", "CakeBoard")]
    pm = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", pm)
    body = o.copy(); body.data = o.data.copy(); bpy.context.collection.objects.link(body)
    drop(body, ~np.isin(pm, smooth)); drop(o, np.isin(pm, smooth))
    if tris(o): decimate(o, 0.42)
    bm = bmesh.new(); bm.from_mesh(body.data)
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    for axis, step in ((0, 0.013), (1, 0.013), (2, 0.009)):
        n = V([float(axis == i) for i in range(3)])
        at = lo[axis] + step * 0.5
        while at < hi[axis]:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * at, plane_no=n, dist=1e-5)
            at += step
    bm.to_mesh(body.data); bm.free()
    select([o, body]); bpy.ops.object.join()


def smooth_icing(o, names=("Frosting", "CakeBoard"), rounds=4):
    """Averages sampling noise out of the baked light on the plain icing."""
    me = o.data; a = me.color_attributes["Bake"]
    c = np.empty(len(me.vertices) * 4, np.float32); a.data.foreach_get("color", c); c = c.reshape(-1, 4)
    ok = np.zeros(len(c), bool)
    for p in me.polygons:
        if me.materials[p.material_index].name.split(".")[0] in names: ok[list(p.vertices)] = True
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    e = e[ok[e].all(1)]
    for _ in range(rounds):
        t, n = c[:, :3].copy(), np.ones((len(c), 1), np.float32)
        for i, j in ((0, 1), (1, 0)):
            np.add.at(t, e[:, i], c[e[:, j], :3]); np.add.at(n, e[:, i], 1)
        c[:, :3] = t / n
    a.data.foreach_set("color", c.ravel())


def split_glass(o):
    """Moves clear plastic out of a joined group into its own mesh."""
    import bmesh
    idx = [i for i, m in enumerate(o.data.materials) if m and m.name.split(".")[0] in GLASS]
    if not idx:
        return
    gl = o.copy(); gl.data = o.data.copy(); gl["g"] = "glass"; gl.name = o.name + "_glass"
    bpy.context.collection.objects.link(gl)
    pm = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", pm)
    is_glass = np.isin(pm, idx)
    drop(o, is_glass); drop(gl, ~is_glass)


def decimate(o, ratio):
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio
    select([o]); bpy.ops.object.modifier_apply(modifier="d")


def denoise(rgb):
    """Intel Open Image Denoise, using the library that ships with Blender."""
    import ctypes as C, glob
    lib = C.CDLL(next(f for d in sys.path for f in sorted(glob.glob(os.path.join(d, "bpy", "lib", "libOpenImageDenoise.so.2*")))))
    for f in ("oidnNewDevice", "oidnNewFilter"): getattr(lib, f).restype = C.c_void_p
    dev = C.c_void_p(lib.oidnNewDevice(0)); lib.oidnCommitDevice(dev)
    fl = C.c_void_p(lib.oidnNewFilter(dev, b"RT"))
    lib.oidnSetFilterBool(fl, b"hdr", C.c_bool(True))
    src = np.ascontiguousarray(rgb, np.float32); dst = np.zeros_like(src); h, w, _ = src.shape
    for n, a in ((b"color", src), (b"output", dst)):
        lib.oidnSetSharedFilterImage(fl, n, C.c_void_p(a.ctypes.data), 3, C.c_size_t(w), C.c_size_t(h), C.c_size_t(0), C.c_size_t(0), C.c_size_t(0))
    lib.oidnCommitFilter(fl); lib.oidnExecuteFilter(fl)
    err = C.c_char_p(); code = lib.oidnGetDeviceError(dev, C.byref(err))
    if code: raise RuntimeError(err.value)
    return dst


def unwrap(o, dead):
    """Fresh atlas for the faces that can be seen; the rest collapse to one point."""
    me = o.data
    uv = me.uv_layers.new(name="Bake"); me.uv_layers.active = uv
    me.polygons.foreach_set("select", ~dead)
    select([o])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0025, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = me.uv_layers["Bake"]
    for i in np.nonzero(dead)[0]:
        for li in me.polygons[i].loop_indices:
            uv.data[li].uv = (0.0005, 0.0005)


def bake_surface(o, w, h, out, encode=True):
    img = bpy.data.images.new("bake", w, h, float_buffer=True, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    for m in o.data.materials:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img
        m.node_tree.nodes.active = t
    select([o])
    bpy.ops.object.bake(type="COMBINED", target="IMAGE_TEXTURES", save_mode="INTERNAL")
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    np.save(out.replace(".png", "_raw.npy"), a.reshape(h, w, 4)[:, :, :3])
    rgb = denoise(np.nan_to_num(a.reshape(h, w, 4)[:, :, :3]))
    x = np.clip(rgb / RANGE, 0, 1)
    x = np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
    from PIL import Image
    x = x + (np.random.default_rng(1).random(x.shape) - 0.5) / 255  # dither hides banding in the darks
    Image.fromarray((np.clip(x[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(out)


def stand_in(o, name, tex=None):
    """One plain material named after the group; the site swaps in the real shader."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex)
        m.node_tree.links.new(t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    o.data.materials.clear(); o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))


def export(objs, path, color=False):
    from mathutils import Matrix
    turn = Matrix.Rotation(math.pi, 4, "Z")   # lands on the site's coordinates
    for o in objs:
        o.matrix_world = turn @ o.matrix_world
    bpy.context.view_layer.update()
    select(objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_extras=True, export_animations=False,
                              export_vertex_color="ACTIVE" if color else "NONE", export_active_vertex_color_when_no_material=color,
                              export_all_vertex_colors=False, export_tangents=False)


SURF = {"back": (2048, 2048, 48), "sides": (1280, 1280, 40), "case": (2048, 2048, 64), "fridge": (1536, 1536, 64),
        "counter": (1536, 1536, 48), "props": (1536, 1536, 56), "menu": (1024, 680, 64), "sign": (512, 256, 96), "floor": (1024, 1024, 64)}


def prepare(src, dst):
    bpy.ops.wm.open_mainfile(filepath=src)
    flatten()
    for o in list(bpy.data.objects):
        g = o.get("g")
        if g and (g == "food" or g.startswith("cake_")):
            n = tris(o)
            if n > 1500 and o.name.startswith(("x_stock", "x_cupstand", "x_shelf_pan", "x_cannoli", "x_cinn", "x_cookie")):
                decimate(o, 0.4 if n > 8000 else 0.55)
    groups = {o["g"] for o in bpy.data.objects if o.get("g")}
    for g in sorted(groups - {"glass"}):
        if g == "scans": continue
        o = join(g, g)
        split_glass(o)
    for o in list(bpy.data.objects):
        if o.get("g") and o["g"].startswith("cake_"): remesh_cake(o)
        if o.get("g") == "scans" and "leaves" in o.data.materials[0].name: decimate(o, 0.4)
        if o.get("g"): say(o.name, o["g"], tris(o))
    bpy.ops.wm.save_as_mainfile(filepath=dst)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    stage, work = a[0], a[1]
    web = os.path.join(work, "web.blend"); out = os.path.join(work, "web"); os.makedirs(out, exist_ok=True)
    t = time.time()
    if stage == "prepare":
        prepare(a[2], web); say("prepared", round(time.time() - t)); return
    bpy.ops.wm.open_mainfile(filepath=web)
    if stage == "env":
        cycles(96); s = bpy.context.scene
        cd = bpy.data.cameras.new("env"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"
        cam = bpy.data.objects.new("env", cd); s.collection.objects.link(cam)
        cam.location = (-0.3, 0.3, 1.35); cam.rotation_euler = (math.pi / 2, 0, math.pi / 2)  # looks down -X, the site's +X
        s.camera = cam; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 512, 256, 100
        s.cycles.use_denoising = True
        s.render.image_settings.file_format = "HDR"; s.render.filepath = os.path.join(out, "room.hdr")
        bpy.ops.render.render(write_still=True); say("env", round(time.time() - t)); return
    rough = prep_materials()
    if stage == "glass":
        objs = [o for o in bpy.data.objects if o.get("g") == "glass"]
        for o in objs: stand_in(o, "pane" if o.name.startswith(("x_case_", "x_fridge_")) else "acrylic" if o.name.startswith("x_step_") else "clear")
        for i, nm in enumerate(("pane", "clear", "acrylic")):
            sel = [o for o in bpy.data.objects if o.get("g") == "glass" and o.data.materials[0].name.split(".")[0] == nm]
            select(sel)
            if len(sel) > 1: bpy.ops.object.join()
            bpy.context.active_object.name = nm
        o = bpy.data.objects["clear"]; decimate(o, 0.45)
        export([bpy.data.objects["pane"], bpy.data.objects["acrylic"], o], os.path.join(out, "glass.glb")); return
    if stage in ("food", "cakes"):
        cycles(int(a[2]) if len(a) > 2 else 96)
        objs = [o for o in bpy.data.objects if o.get("g") == "food" or False] if stage == "food" else \
               sorted((o for o in bpy.data.objects if str(o.get("g", "")).startswith("cake_")), key=lambda o: o["g"])
        if os.environ.get("ONLY"): objs = [o for o in objs if o["g"] in os.environ["ONLY"].split(",")]
        for o in objs:
            bake_vertices(o, rough)
            if stage == "cakes":
                smooth_icing(o)
                smooth_icing(o, [n for n in (m.name.split(".")[0] for m in o.data.materials) if n not in ("Frosting", "CakeBoard")], 1)
            drop(o, hidden(o)); stand_in(o, "food" if stage == "food" else "icing"); say(o.name, tris(o), round(time.time() - t))
        for o in objs: o.name = o["g"]
        export(objs, os.path.join(out, stage + ".glb"), color=True); return
    if stage == "scans":
        cycles(96); objs = [o for o in bpy.data.objects if o.get("g") == "scans"]
        keep = {}
        for o in objs:
            m = o.data.materials[0]; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            l = b.inputs["Base Color"].links
            if l:  # several objects can share one material, already unlinked by the first
                keep[m.name] = l[0].from_node.image.filepath_raw
            for x in list(l): m.node_tree.links.remove(x)
            b.inputs["Base Color"].default_value = (1, 1, 1, 1)
        mat_of = {o.name: o.data.materials[0].name for o in objs}
        for o in objs:
            if tris(o) > 20000: decimate(o, 0.3)
            bake_vertices(o, rough)
        src = os.path.join(out, "scans_src"); os.makedirs(src, exist_ok=True)
        from PIL import Image
        for o in objs:
            p = bpy.path.abspath(keep[mat_of[o.name]]); im = Image.open(p); im.thumbnail((512, 512))
            q = os.path.join(src, os.path.basename(p).rsplit(".", 1)[0] + ".png"); im.save(q); say(o.name, p, im.mode, tris(o))
            leaf = "leaves" in mat_of[o.name]
            drop(o, hidden(o)) if not leaf else None
            stand_in(o, "leaf" if leaf else "scan", q)
        export(objs, os.path.join(out, "scans.glb"), color=True); return
    w, h, spp = SURF[stage]; b = cycles(spp)
    o = bpy.data.objects[stage]
    dead = hidden(o)
    if stage == "floor":
        for m in o.data.materials:
            p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            for l in list(p.inputs["Base Color"].links): m.node_tree.links.remove(l)
            p.inputs["Base Color"].default_value = (1, 1, 1, 1)
        nz = np.array([p.normal.z for p in o.data.polygons]); dead |= nz < 0.99
    if stage not in ("menu", "sign"): unwrap(o, dead)
    png = os.path.join(out, stage + ".png")
    bake_surface(o, w, h, png)
    keepuv = "Bake" if stage not in ("menu", "sign") else o.data.uv_layers.active.name
    for l in [l.name for l in o.data.uv_layers if l.name != keepuv]: o.data.uv_layers.remove(o.data.uv_layers[l])
    drop(o, dead); stand_in(o, stage, png)
    export([o], os.path.join(out, stage + ".glb")); say(stage, tris(o), round(time.time() - t))


if __name__ == "__main__":
    main()
