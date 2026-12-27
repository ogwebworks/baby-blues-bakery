"""The walk in full HD on a slow computer: only some pictures are rendered, larger than needed, and every film
frame is worked out from the two nearest ones. The place of each point in the shop is known for every frame, so
it is looked up where that point really was in the rendered pictures; nothing is guessed from the pictures themselves.
    python between.py <store.blend> <renders> keys [stretch ...]      the pictures (slow; finished ones are skipped)
    python between.py <store.blend> <renders> films [stretch ...]     one lossless film for each stretch, for pack.py; `way` is the inside shot for hero_pack.py
    python between.py <store.blend> <renders> glass [stretch ...]     the glass of the shop's door, rendered for every film frame and laid over the finished films: behind the slats of its blind there is always something that neither neighbour has seen
Needs bpy, numpy, opencv-python-headless and ffmpeg.
"""
import json, os, subprocess, sys, time
import bpy
import numpy as np
from mathutils import Matrix, Vector
import tour

KEYS = dict(shop_case=11, case_counter=13, door_shop=27, counter_deli=14, deli_fridge=11, street_door=15, open=14)  # steps between rendered pictures, most wanted stretch first
BIG, OUT, FINE, SAMPLES = (2560, 1440), (1920, 1080), 2, 10  # rendered size, film size, points looked up per film pixel and side, samples
PARTS = ("DOOR_PIVOT", "LEVER", "BELL", "CLAPPER")  # what moves
PIECE = 25  # pictures in a piece of film
GLASS = dict(street_door=(0, 144), open=(14, 80))  # film frames in which the slats, or what is behind them, move
arg = lambda n, d: type(d)(os.environ.get(n, d)); pct = arg("WALK_PERCENT", 100)
ease = lambda u: .75 * u * u * u * (u * (u * 6 - 15) + 10) + .25 * u * u * (3 - 2 * u)


def pose(cam, n, u):
    cam.data.type = "PERSP"; cam.data.lens = tour.LENS; cam.data.dof.use_dof = False; tour.pose_even(cam, n, u)
    if n == "open": tour.look(cam, *tour.STOPS["door"][:2])


def ready():
    s = bpy.context.scene; r, c = s.render, s.cycles; tour.gpu(); r.resolution_x, r.resolution_y = BIG; r.resolution_percentage = pct; r.use_persistent_data = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "8"
    c.samples = arg("SAMPLES", SAMPLES); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 9; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 5
    if os.environ.get("WALK_THREADS"): r.threads_mode = "FIXED"; r.threads = int(os.environ["WALK_THREADS"])


def keys(out, legs):
    ready(); s = bpy.context.scene; r, cam = s.render, s.camera
    before = dict(open=("street_door", KEYS["street_door"]), shop_case=("door_shop", KEYS["door_shop"]), case_counter=("shop_case", KEYS["shop_case"]), counter_deli=("case_counter", KEYS["case_counter"]), deli_fridge=("counter_deli", KEYS["counter_deli"]))
    todo = [(n, i) for n in legs for i in range(KEYS[n] + 1) if "ONLY" not in os.environ or str(i) in os.environ["ONLY"].split(",")]; left = [(n, i) for n, i in todo if not os.path.exists(f"{out}/keys/{n}/{i:03d}.png")]; print(f"{len(todo) - len(left)} done already, {len(left)} to render", flush=True); T = time.time()
    for k, (n, i) in enumerate(left):
        t = time.time(); p = f"{out}/keys/{n}/{i:03d}.png"; os.makedirs(os.path.dirname(p), exist_ok=True); same = f"{out}/keys/{before[n][0]}/{before[n][1]:03d}.png" if i == 0 and n in before else ""; after = next((f"{out}/keys/{m}/000.png" for m, (q, j) in before.items() if q == n and j == i), "")
        if os.path.exists(p): continue
        twin = next((q for q in (same, after) if q and os.path.exists(q)), None)  # one stretch starts with the picture the last one ended with
        if twin: open(p, "wb").write(open(twin, "rb").read()); continue
        pose(cam, n, i / KEYS[n]); r.filepath = p + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(r.filepath, p); print(f"KEY {k + 1}/{len(left)} {n} {i} {time.time() - t:.0f}s, about {(time.time() - T) / (k + 1) * (len(left) - k - 1) / 60:.0f} min left", flush=True)


def ghost(parts=PARTS):
    """Turns the scene into one that shows, instead of colours, how far away everything is and which moving part it belongs to"""
    s = bpy.context.scene
    for m in bpy.data.materials:
        if not m.node_tree: m.use_nodes = True
        m.cycles.emission_sampling = "NONE"  # they glow, but light nothing: listing them all as lamps would fill the memory
        N, L = m.node_tree.nodes, m.node_tree.links; out = next((n for n in N if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or N.new("ShaderNodeOutputMaterial"); clear = any(n.type == "BSDF_TRANSPARENT" for n in N); b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
        for k in list(out.inputs["Displacement"].links) + list(out.inputs["Volume"].links): L.remove(k)
        t = N.new("ShaderNodeBsdfTransparent")
        if clear: L.new(t.outputs[0], out.inputs["Surface"]); continue
        e = N.new("ShaderNodeEmission"); x = N.new("ShaderNodeCombineXYZ"); L.new(N.new("ShaderNodeCameraData").outputs["View Z Depth"], x.inputs[0]); L.new(N.new("ShaderNodeObjectInfo").outputs["Object Index"], x.inputs[1]); L.new(x.outputs[0], e.inputs["Color"]); top = e.outputs[0]
        if b and b.inputs["Alpha"].is_linked:
            g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .5; L.new(b.inputs["Alpha"].links[0].from_socket, g.inputs[0]); q = N.new("ShaderNodeMixShader"); L.new(g.outputs[0], q.inputs[0]); L.new(t.outputs[0], q.inputs[1]); L.new(top, q.inputs[2]); top = q.outputs[0]
        L.new(top, out.inputs["Surface"])
    plain = next(m for m in bpy.data.materials if m.node_tree and not any(n.type == "BSDF_TRANSPARENT" and n.outputs[0].is_linked for n in m.node_tree.nodes))
    for o in bpy.data.objects:
        o.pass_index = 0
        if o.type == "LIGHT": o.hide_render = True
        if o.type in ("MESH", "CURVE", "FONT") and not any(k.material for k in o.material_slots): o.data.materials.clear(); o.data.materials.append(plain)
    for k, n in enumerate(parts):
        for o in tour.tree(bpy.data.objects[n]): o.pass_index = k + 1
    w = s.world.node_tree; g = w.nodes.new("ShaderNodeBackground"); g.inputs[0].default_value = (1, 0, 0, 1); g.inputs[1].default_value = 500; w.links.new(g.outputs[0], next(n for n in w.nodes if n.type == "OUTPUT_WORLD").inputs["Surface"])
    r, c = s.render, s.cycles; c.samples = 1; c.use_adaptive_sampling = c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 32; c.pixel_filter_type = "BOX"; c.filter_width = .01; r.filter_size = .01; r.use_persistent_data = True; c.sample_clamp_direct = c.sample_clamp_indirect = 0
    r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "32"; r.image_settings.color_mode = "RGB"; r.image_settings.exr_codec = "NONE"; r.resolution_x, r.resolution_y = OUT[0] * FINE, OUT[1] * FINE; r.resolution_percentage = pct


def shot(tmp):
    """The scene as it stands, seen by `ghost`: how far away every point is and which part it belongs to"""
    s = bpy.context.scene; s.render.filepath = tmp; bpy.ops.render.render(write_still=True); bpy.context.view_layer.update(); im = bpy.data.images.load(tmp, check_existing=False); im.colorspace_settings.name = "Non-Color"; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1]
    return np.ascontiguousarray(a[..., 0]), np.round(a[..., 1]).astype(np.uint8)


def edges(z):
    """Where near and far meet: colours there are a mixture, so they are used only if there is nothing better"""
    import cv2
    near = np.minimum(z, 60); lo, hi = cv2.erode(near, np.ones((3, 3))), cv2.dilate(near, np.ones((3, 3))); return near, lambda jump: ((hi - lo) > jump).astype(np.float32)


def far(n, u, tmp): s = bpy.context.scene; pose(s.camera, n, u); z, part = shot(tmp); return z, part, np.array(s.camera.matrix_world), [np.array(bpy.data.objects[p].matrix_world) for p in PARTS]


def rays(w, h, f, drop=0.0): return np.meshgrid((np.arange(w, dtype=np.float32) + .5 - w / 2) / f, -(np.arange(h, dtype=np.float32) + .5 - h / 2 - drop) / f)


def lookup(X, Y, f, drop, z, part, near, tol):
    """The picture for points at distance `z`, taken from rendered pictures. `near`: for each the picture, its distances, its edges, how much it counts, and for every part the way from here to there. `tol`: what still counts as the same point, close by and per metre"""
    import cv2
    h, w = z.shape; pts = np.stack([X * z, Y * z, -z], -1); n = near[0][0].shape[2]; total = np.zeros((h, w, n), np.float32); weight = np.zeros((h, w, 1), np.float32); rest = np.zeros((h, w, n), np.float32); restw = np.zeros((h, w, 1), np.float32)
    for im, zk, edge, share, moves in near:
        Q = (pts @ moves[0][:3, :3].T.astype(np.float32)) + moves[0][:3, 3].astype(np.float32)
        for q, m in enumerate(moves[1:]):
            who = part == q + 1
            if who.any(): Q[who] = (pts[who] @ m[:3, :3].T.astype(np.float32)) + m[:3, 3].astype(np.float32)
        d = np.maximum(-Q[..., 2], 1e-3); x, y = Q[..., 0] / d * f + w / 2 - .5, -Q[..., 1] / d * f + h / 2 + drop - .5; there = cv2.remap(zk, x, y, cv2.INTER_NEAREST, borderValue=-1); e = cv2.remap(edge, x, y, cv2.INTER_LINEAR, borderValue=1)
        gap = np.abs(there - np.minimum(d, 60)) / (tol[0] + tol[1] * np.minimum(d, 60)); seen = np.clip(2 - gap, 0, 1) * (1 - .97 * np.clip(e, 0, 1)); sx, sy = im.shape[1] / w, im.shape[0] / h; col = cv2.remap(im, (x + .5) * sx - .5, (y + .5) * sy - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        v = (seen * share)[..., None]; total += col * v; weight += v; v = (share * np.where(there < 0, 1e-4, 1 / (1 + gap * gap)))[..., None].astype(np.float32); rest += col * v; restw += v  # `rest`: hidden in both pictures, so the nearest thing to it
    good = np.clip(weight / .02, 0, 1); return total / np.maximum(weight, 1e-6) * good + rest / np.maximum(restw, 1e-9) * (1 - good)


def plan(n):
    """Which stretch every frame of a film lies in, and how far along it. `way` is the inside shot of the page's opening: from the door to the cinnamon rolls at one unbroken pace"""
    if n != "way": M = round(tour.LEGS[n][2] * 48); return [(n, j / M if n == "open" else ease(j / M)) for j in range(M + 1)]
    tour.even("shop_case", 0); part, _, _, X, *_ = next(w for w in tour.WALKS if "shop_case" in w[0]); a, b = X[0] + .773 * (X[1] - X[0]), X[3]; L = []
    for j in range(414): t = j / 413; x = a + (b - a) * (.35 * t + .65 * (1 - (1 - t) ** 2)); k = 0 if x < X[1] else 1 if x < X[2] else 2; L.append((part[k], (x - X[k]) / (X[k + 1] - X[k])))
    return L


def pen(to, W, H): return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "4", "-pix_fmt", "yuv444p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-f", "matroska", to], stdin=subprocess.PIPE)


def pane(cam):
    """Where the door's glass is in the picture: left, top, right, bottom, in steps of 4 rendered pixels, which are 3 of the film"""
    g = bpy.data.objects["door_glass"]; bpy.context.view_layer.update(); P = [cam.matrix_world.inverted() @ g.matrix_world @ Vector(c) for c in g.bound_box]; f = tour.LENS / 36 * BIG[0]
    x, y = [BIG[0] / 2 + p.x / -p.z * f for p in P], [BIG[1] / 2 - p.y / -p.z * f for p in P]; return [max(0, int((min(x) - 6) // 4 * 4)), max(0, int((min(y) - 6) // 4 * 4)), min(BIG[0], int(-(-(max(x) + 6) // 4) * 4)), min(BIG[1], int(-(-(max(y) + 6) // 4) * 4))]


def glass(out, legs):
    import cv2
    ready(); s = bpy.context.scene; r, c, cam = s.render, s.cycles, s.camera; c.samples = arg("SAMPLES", 16); r.use_border = r.use_crop_to_border = True; (w, h), (W, H) = BIG, OUT
    only = [int(v) for v in os.environ["ONLY"].split(",")] if "ONLY" in os.environ else None; todo = [(n, j) for n in legs for j in range(GLASS[n][0], GLASS[n][1] + 1) if not only or j in only]; T = time.time(); done = 0
    for k, (n, j) in enumerate(todo):
        p = f"{out}/glass/{n}/{j:03d}.png"; os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p): continue
        t = time.time(); pose(cam, *plan(n)[j]); x0, y0, x1, y1 = pane(cam); r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + .01) / w, (x1 + .01) / w, 1 - (y1 - .01) / h, 1 - (y0 - .01) / h; r.filepath = p + ".part.png"; bpy.ops.render.render(write_still=True)
        if cv2.imread(r.filepath).shape[:2] != (y1 - y0, x1 - x0): raise SystemExit(f"{p} has the wrong size")
        json.dump([x0, y0, x1, y1], open(p[:-3] + "json", "w")); os.replace(r.filepath, p); done += 1; print(f"GLASS {k + 1}/{len(todo)} {n} {j} {time.time() - t:.0f}s, about {(time.time() - T) / done * (len(todo) - k - 1) / 60:.0f} min left", flush=True)
    if only: return
    for n in legs:
        path = f"{out}/leg/{n}.mkv"; old = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=in_color_matrix=bt709:in_range=tv", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE); p = pen(path + ".part", W, H)
        for j in range(len(plan(n))):
            fr = np.frombuffer(old.stdout.read(W * H * 3), np.uint8); q = f"{out}/glass/{n}/{j:03d}"
            if fr.size != W * H * 3: raise SystemExit(f"{path} is too short")
            fr = fr.reshape(H, W, 3).copy()
            if os.path.exists(q + ".png"):
                x0, y0, x1, y1 = (v * 3 // 4 for v in json.load(open(q + ".json"))); im = cv2.resize(cv2.imread(q + ".png"), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32); near = lambda n, a, b: np.minimum(np.where(a > 0, np.arange(n) + .5, 9), np.where(b, np.arange(n)[::-1] + .5, 9)) / 4
                m = np.clip(np.minimum(near(y1 - y0, y0, y1 < H)[:, None], near(x1 - x0, x0, x1 < W)[None]), 0, 1)[..., None].astype(np.float32); fr[y0:y1, x0:x1] = np.round(im * m + fr[y0:y1, x0:x1] * (1 - m))
            p.stdin.write(fr.tobytes())
        p.stdin.close()
        if p.wait(): raise SystemExit(f"{path} was not written")
        os.replace(path + ".part", path); print("GLASS IN", n, flush=True)


def film(out, name):
    import cv2
    P = plan(name); W, H = (round(v * pct / 100) for v in OUT); w, h = W * FINE, H * FINE; f = tour.LENS / 36 * w; X, Y = rays(w, h, f); tmp = f"{out}/_far.exr"
    path = f"{out}/leg/{name}.mkv"; os.makedirs(f"{out}/leg", exist_ok=True); have = {}; T = time.time()
    def key(n, i):
        if (n, i) not in have:
            for q in [q for q in have if q[0] != n or q[1] < i - 1]: del have[q]
            im = cv2.imread(f"{out}/keys/{n}/{i:03d}.png"); z, part, cam, at = far(n, i / KEYS[n], tmp); near, edge = edges(z); have[n, i] = (im, near, edge(.02 + .03 * near), np.linalg.inv(cam), at)
        return have[n, i]
    def draw(j):
        n, u = P[j]; K = KEYS[n]; i = min(K - 1, int(u * K)); t = u * K - i
        if t < 1e-6 or t > 1 - 1e-6: fr = cv2.resize(key(n, i + round(t))[0], (W, H), interpolation=cv2.INTER_AREA); return fr
        A, B = key(n, i), key(n, i + 1); z, part, cam, at = far(n, u, tmp)
        fr = lookup(X, Y, f, 0, z, part, [(im, zk, edge, share, [back @ cam] + [back @ ak[q] @ np.linalg.inv(at[q]) @ cam for q in range(len(PARTS))]) for (im, zk, edge, back, ak), share in ((A, 1 - t), (B, t))], (.012, .012)); fr = cv2.resize(np.clip(fr, 0, 255), (W, H), interpolation=cv2.INTER_AREA); return np.round(fr).astype(np.uint8)
    # the film is kept in pieces of PIECE pictures until it is whole, so that a run that is stopped carries on from its last piece
    pieces = [(s, f"{path}.{s:04d}") for s in range(0, len(P), PIECE)]
    for s, to in pieces:
        if os.path.exists(to): continue
        p = pen(to + ".part", W, H)
        for j in range(s, min(s + PIECE, len(P))): p.stdin.write(draw(j).tobytes())
        p.stdin.close()
        if p.wait(): raise SystemExit(f"{to} was not written")
        os.replace(to + ".part", to); print(f"FRAME {name} {j + 1}/{len(P)} {time.time() - T:.0f}s", flush=True)
    with open(path + ".txt", "w") as t: t.writelines(f"file '{to}'\n" for _, to in pieces)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", path + ".txt", "-c", "copy", "-f", "matroska", path + ".part"], check=True); os.replace(path + ".part", path)
    for to in [path + ".txt", *(to for _, to in pieces)]: os.remove(to)
    print("FILM", name, len(P), "frames", f"{time.time() - T:.0f}s", flush=True)


def main():
    store, out, what, *legs = sys.argv[1:]; out = os.path.abspath(out); legs = legs or list(KEYS); os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(store)); tour.manifest(out, 60, True); T = json.load(open(f"{out}/tour.json")); T["exact"] = True; json.dump(T, open(f"{out}/tour.json", "w"))
    if what == "keys": return keys(out, legs)
    if what == "glass": return glass(out, [n for n in legs if n in GLASS])
    ghost()
    for n in legs:
        if not os.path.exists(f"{out}/leg/{n}.mkv") and all(os.path.exists(f"{out}/keys/{m}/{int(u * KEYS[m] - 1e-9) + d:03d}.png") for m, u in plan(n) for d in (0, 1)): film(out, n)


if __name__ == "__main__": main()
