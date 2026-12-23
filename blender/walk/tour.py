"""Renders everything the tour page needs from the built shop: a 360 picture for every place you can
stand, the moving stretches between them, and a close-up of every item. Finished files are skipped, so
it can be stopped (Ctrl+C) and started again at any time.
    blender -b store.blend -P tour.py -- <out folder> <preview|final|test> [pano leg close] [part of parts]
"""
import json, math, os, sys, time
import bpy
from mathutils import Matrix, Vector

LENS, TOP, IN = 20, .930, .62
# place: where you stand, what you face, brightness, how far open the door is
STOPS = dict(street=((-.10, -6.4, 1.55), (.20, 0, 1.42), 0, 0), door=((-1.20, -2.55, 1.54), (-1.22, 0, 1.50), 0, 0), door_open=((-1.20, -2.55, 1.54), (-1.22, 0, 1.50), 0, 1),
             shop=((-.50, .75, 1.52), (.15, 3.20, 1.10), IN, 0), case=((-1.38, 1.78, 1.22), (-1.38, 3.30, .80), IN, 0), counter=((-.02, 1.95, 1.42), (-.06, 3.40, 1.14), IN, 0),
             deli=((1.60, 1.85, 1.35), (1.60, 3.40, .92), IN, 0), fridge=((2.72, 1.72, 1.35), (2.88, 3.20, 1.00), IN, 0))
# stretch: from, to, seconds, points passed on the way
LEGS = dict(street_door=("street", "door", 3.0, [(-.75, -4.4, 1.55)]), open=("door", "door_open", 1.7, []), door_shop=("door_open", "shop", 3.0, [(-1.25, -.4, 1.54), (-1.16, .25, 1.54)]),
            shop_case=("shop", "case", 1.7, []), case_counter=("case", "counter", 1.9, []), counter_deli=("counter", "deli", 1.9, []), deli_fridge=("deli", "fridge", 1.6, []))
# extra angles for the quick look only
VIEWS = dict(bread_shelf=((-1.55, 1.70, 1.45), (-3.20, 2.28, 1.08)), door_side=((.90, 2.30, 1.52), (-.70, .10, 1.30)))
# final: pano width, stretch size, close-up size, samples for each, frames a second
QUALITY = dict(best=(8192, (1920, 1080), (1600, 1200), 192, 96, 256, 30), final=(6144, (1280, 720), (1200, 900), 64, 40, 96, 24), preview=(3072, (640, 360), (800, 600), 14, 8, 20, 12), look=(1024, (1280, 720), (1000, 750), 32, 64, 64, 4), test=(1024, (640, 360), (400, 300), 6, 6, 6, 4))
CAKES = dict(ruffled_chocolate=(.24, .10, .10), rose_tiers=(.27, .30, 0), drip_slice=(.24, .19, .11), berry_heart=(.25, .10, 0), teal_garden=(.24, .15, .11), moon=(.28, .10, 0))   # width, height, stand
PIECES = {**{n: 1 for n in ("napoleon", "cream_puff", "eclair", "cannoli", "danish", "cinnamon_roll", "muffin", "cupcakes")}, **{f"cookie{i}": 1 for i in range(5)}, "square": 1, "croissant": 1, **{f"pie{i}": 2 for i in range(6)}, **{f"cup{i}": 3 for i in range(3)}, **{f"loaf{i}": 4 for i in range(3)}, **{f"pound{i}": 5 for i in range(3)}}


def smooth(x): x = min(1, max(0, x)); return x * x * x * (x * (x * 6 - 15) + 10)


def door(k, t=None):
    ob = bpy.data.objects; ob["DOOR_PIVOT"].rotation_euler = (0, 0, -math.radians(96) * k); lv = sw = 0
    if t is not None:  # t in seconds since the hand touched the handle
        lv = smooth(t / .22) * (1 - smooth((t - .45) / .25)); hit = t - .55; sw = 0 if hit < 0 else math.radians(34) * math.exp(-1.5 * hit) * math.sin(hit * 11.5)
    ob["LEVER"].rotation_euler = (0, math.radians(-38) * lv, 0); ob["BELL"].rotation_euler = (sw, 0, sw * .12); ob["CLAPPER"].rotation_euler = (-sw * 1.25, 0, 0)


def look(cam, pos, at): cam.location = pos; cam.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def along(pts, u):
    """Point on a smooth line through pts, moving at an even speed"""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; S = []
    for i in range(1, len(P) - 2):
        for j in range(40):
            t = j / 40; a, b, c, d = P[i - 1:i + 3]; S.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    S.append(P[-2]); D = [0]
    for a, b in zip(S, S[1:]): D.append(D[-1] + (b - a).length)
    x = u * D[-1]; i = min(next((i for i in range(len(D) - 1) if D[i + 1] >= x), len(D) - 2), len(D) - 2); return S[i].lerp(S[i + 1], (x - D[i]) / max(1e-9, D[i + 1] - D[i]))


def pose_leg(cam, name, u):
    a, b, sec, mid = LEGS[name]; A, B = STOPS[a], STOPS[b]; e = smooth(u) * .75 + (u * u * (3 - 2 * u)) * .25; s = bpy.context.scene
    if name == "open": look(cam, A[0], A[1]); door(smooth((u * sec - .3) / (sec - .35)), u * sec)
    else:
        p = along([A[0], *mid, B[0]], e); da, db = (Vector(A[1]) - Vector(A[0])).normalized(), (Vector(B[1]) - Vector(B[0])).normalized(); look(cam, p, p + da.lerp(db, e)); door(A[3])
    s.view_settings.exposure = A[2] + (B[2] - A[2]) * smooth((e - .45) / .5)


def gpu():
    """Uses the graphics card if there is one, best kind first"""
    pr = bpy.context.preferences.addons.get("cycles") or bpy.context.preferences.addons.new("cycles") if hasattr(bpy.context.preferences.addons, "new") else bpy.context.preferences.addons.get("cycles")
    if pr:
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try: pr.preferences.compute_device_type = kind; pr.preferences.get_devices()
            except Exception: continue
            on = [d for d in pr.preferences.devices if d.type == kind]
            if on:
                for d in pr.preferences.devices: d.use = d.type == kind
                bpy.context.scene.cycles.device = "GPU"; print("GRAPHICS CARD:", kind, ", ".join(d.name for d in on), flush=True); return True
    bpy.context.scene.cycles.device = "CPU"; print("NO GRAPHICS CARD FOUND, using the processor (much slower)", flush=True); return False


def tree(o): return [o] + [q for c in o.children for q in tree(c)]


def hide(o, v):
    for q in tree(o): q.hide_render = v


def plate():
    import numpy as np; P = [(0, .006), (.055, .006), (.062, .008), (.105, .017), (.107, .0185), (.105, .019), (.062, .0105), (.055, .0085), (0, .0085)]; n = 128; V = [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z - .005) for i in range(n) for r, z in P]; m = len(P); F = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    me = bpy.data.meshes.new("plate"); me.from_pydata(V, [], F); me.materials.append(bpy.data.materials["China"]); [setattr(f, "use_smooth", True) for f in me.polygons]; o = bpy.data.objects.new("plate", me); bpy.context.scene.collection.objects.link(o); return o


def close_jobs(cam):
    """Yields (name, setup, undo). Everything is set out on the clear end of the steel counter."""
    s = bpy.context.scene; protos = json.loads(s["protos"]); spot = Vector((.50, 3.42, TOP)); made = []
    def shoot(at, d, h, side=.22): look(cam, (at[0] + d * side, at[1] - d, at[2] + d * h), at); cam.data.lens = 50; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 9; cam.data.dof.focus_distance = (Vector(at) - cam.location).length * .97
    def dup(q, par):
        c = q.copy(); s.collection.objects.link(c); c.parent = par; made.append(c); c.hide_render = False; [dup(k, c) for k in q.children]; return c
    def undo():
        for o in made: bpy.data.objects.remove(o)
        made.clear()
    def cake(n):
        w, h, stand = CAKES[n]; z = TOP
        if stand: st = next(o for o in bpy.data.objects if o.name.startswith("cakestand")); c = dup(st, None); c.location = (spot[0], spot[1], z); c.scale = (1.12, 1.12, stand / .075); z += (.075 - .003) * stand / .075
        c = dup(bpy.data.objects[protos[n]], None); c.location = (spot[0], spot[1], z); c.rotation_euler = (0, 0, (-math.pi / 2 - .3) if n == "drip_slice" else 0); shoot((spot[0], spot[1], z + h * .5), max(w, h * 1.1) * 2.15, .42)
    def lay(n, kind):
        src = {"square": ["square1", "square0", "square2"], "croissant": ["Croissant"], "danish": ["danish", "danish_blue", "danish_apple"], "cupcakes": ["cupcake0", "cupcake1", "cupcake0"]}.get(n, [n]); L = [(0, -.012, 0), (-.052, .045, .5), (.055, .040, -.6)] if kind == 1 else [(0, 0, 0)] if kind == 2 else [(-.01, .02, 1.12)] if kind in (4, 5) else [(-.05, .0, 0), (.055, .03, 1)]; z = TOP
        if n == "napoleon": L = [(-.028, -.012, .25), (.034, .036, .1)]
        if n == "eclair": L = [(0, -.032, .12), (.004, .018, -.06)]
        if n == "cannoli": L = [(-.030, -.012, 1.05), (.030, .010, .85)]  # turned so the filled ends show
        if kind == 1: q = plate(); q.location = (*spot[:2], TOP); made.append(q); z = TOP + .0035 + (.0005 if n != "croissant" else .003)
        for i, (x, y, r) in enumerate(L):
            m = src[i % len(src)]; bun = m == "Croissant"; root = next(o for o in s.objects if o.type == "MESH" and (o.name + o.data.name).lower().startswith("croissant")) if bun else bpy.data.objects[protos[m]]; c = dup(root, None)
            if bun: c.matrix_world = Matrix.Translation((spot[0] + x, spot[1] + y, z)) @ Matrix.Rotation(r, 4, "Z") @ root.matrix_world.to_3x3().normalized().to_4x4() @ Matrix.Scale(.85, 4)
            else: c.location = (spot[0] + x, spot[1] + y, z); c.rotation_euler = (0, 0, r)
        at = (spot[0], spot[1], TOP + {1: .022, 2: .03, 3: .055, 4: .06, 5: .04}[kind]); shoot(at, {1: .36, 2: .52, 3: .42, 4: .56, 5: .46}[kind], .62 if kind == 2 else .46)
    for n in CAKES: yield n, (lambda n=n: cake(n)), undo
    for n, kind in PIECES.items(): yield n, (lambda n=n, kind=kind: lay(n, kind)), undo


def manifest(out, fps):
    s = bpy.context.scene; B = json.loads(s["spots"]); d = lambda p, q: [round(v, 4) for v in (Vector(q) - Vector(p)).normalized()]
    B.update(doorway=[-1.26, 0, 1.07, .46, .06, 1.03], bell=[-1.06, -.13, 2.24, .06, .07, .10], sandwich=[-2.75, -1.0, .52, .33, .25, .55], table=[1.42, -.72, .42, .42, .32, .45], neon=[2.21, .02, 1.5, .55, .06, .56], window=[.97, .02, 1.5, .55, .06, .56], card=[-.245, 0, 1.47, .14, .05, .19], board0=[-1.55, 4.96, 1.78, .33, .06, .48], board1=[.05, 4.96, 1.78, .33, .06, .48], board2=[1.65, 4.96, 1.78, .33, .06, .48])
    json.dump(dict(fov=round(math.degrees(2 * math.atan(36 * 9 / 16 / 2 / LENS)), 3), fps=fps, stops={n: dict(at=list(v[0]), look=d(v[0], v[1])) for n, v in STOPS.items()}, legs={n: dict(a=v[0], b=v[1], sec=v[2]) for n, v in LEGS.items()}, items={n: [round(x, 3) for x in v] for n, v in B.items()}), open(os.path.join(out, "tour.json"), "w"))


CLOCK = dict(name="", start=0.0, said=0.0)


def progress(*a):
    """Says every 20 seconds how far the current picture is"""
    now = time.time(); text = next((x for x in a if isinstance(x, str)), "")
    if CLOCK["name"] and now - CLOCK["said"] >= 20: CLOCK["said"] = now; print(f"   working on {CLOCK['name']}, {now - CLOCK['start']:.0f}s so far   {text.split('|')[-1].strip()}", flush=True)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if a[0].endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.pop(0)))
    out, q = os.path.abspath(a[0]), a[1]; rest = a[2:]; part, parts = (int(rest.pop(-3)), int(rest.pop(-1))) if "of" in rest else (0, 1); rest = [r for r in rest if r != "of"]; trial = "try" in rest; rest = [r for r in rest if r != "try"]; what = rest or ["pano", "leg", "close"]
    PW, LEG, CL, sp, sl, sc, fps = QUALITY[q]; s = bpy.context.scene; c = s.cycles; r = s.render; cam = s.camera; os.makedirs(out, exist_ok=True); g = gpu(); manifest(out, fps)
    if os.environ.get("WALK_THREADS"): r.threads_mode = "FIXED"; r.threads = int(os.environ["WALK_THREADS"])
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = dict(best=.012, final=.03).get(q, .05); c.max_bounces = 9; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 5; r.use_persistent_data = True; r.image_settings.file_format = "PNG"; r.resolution_percentage = 100
    if g:
        try: c.denoising_use_gpu = True
        except Exception: pass
    jobs = []
    for n, (pos, at, ex, dr) in STOPS.items():
        if "pano" in what: jobs.append((f"pano/{n}", "pano", n, 0))
    for n, L in LEGS.items():
        k = round(L[2] * fps)
        if "leg" in what: jobs += [(f"leg/{n}/{i:04d}", "leg", n, i / k) for i in range(k + 1)]
    if q == "look":
        what = []; jobs = [(f"{i + 1}_{n}", "view", v, 0) for i, (n, v) in enumerate([*STOPS.items(), *[(n, (*v, IN, 0)) for n, v in VIEWS.items()]])]
    closes = list(close_jobs(cam)) if "close" in what else []; jobs += [(f"close/{n}" if q != "look" else f"close_{n}", "close", (f, u), 0) for n, f, u in closes]
    cost = {"view": LEG[0] * LEG[1] * sl, "pano": PW * PW / 2 * sp, "leg": LEG[0] * LEG[1] * sl, "close": CL[0] * CL[1] * sc}; whole = sum(cost[j[1]] for j in jobs)
    if trial: jobs = [j for j in jobs if j[0] in ("leg/shop_case/0000", "leg/case_counter/0000", "close/eclair")]
    if q != "look": jobs.sort(key=lambda j: ("close", "leg", "pano").index(j[1]))  # quick pictures first
    bpy.app.handlers.render_stats.append(progress)
    jobs = jobs[part::parts]; todo = [j for j in jobs if not os.path.exists(os.path.join(out, j[0] + ".png"))]; print(f"{len(jobs) - len(todo)} done already, {len(todo)} to render", flush=True); T = time.time(); did = 0
    for i, (path, kind, n, u) in enumerate(todo):
        p = os.path.join(out, *path.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True); cam.data.dof.use_dof = False; undo = None
        if kind == "pano":
            pos, at, ex, dr = STOPS[n]; cam.data.type = "PANO"
            try: cam.data.panorama_type = "EQUIRECTANGULAR"
            except Exception: cam.data.cycles.panorama_type = "EQUIRECTANGULAR"
            cam.location = pos; cam.rotation_euler = (math.pi / 2, 0, 0); door(dr); s.view_settings.exposure = ex; size = (PW, PW // 2); c.samples = sp
        elif kind == "view": pos, at, ex, dr = n; cam.data.type = "PERSP"; cam.data.lens = LENS; look(cam, pos, at); door(dr); s.view_settings.exposure = ex; size = LEG; c.samples = sl
        elif kind == "leg": cam.data.type = "PERSP"; cam.data.lens = LENS; pose_leg(cam, n, u); size = LEG; c.samples = sl
        else: cam.data.type = "PERSP"; door(0); s.view_settings.exposure = .40; n[0](); undo = n[1]; size = CL; c.samples = sc
        r.resolution_x, r.resolution_y = size; r.filepath = p + ".part.png"; t = time.time(); CLOCK.update(name=path, start=t, said=t)
        try: bpy.ops.render.render(write_still=True)
        except RuntimeError as e:
            if c.device != "GPU": raise
            print("The graphics card could not do this one, using the processor:", e, flush=True); c.device = "CPU"; bpy.ops.render.render(write_still=True); c.device = "GPU"
        os.replace(p + ".part.png", p + ".png")
        if undo: undo()
        did += cost[kind]; left = (time.time() - T) / did * sum(cost[j[1]] for j in todo[i + 1:]); print(f"DONE {i + 1}/{len(todo)} {path} {time.time() - t:.0f}s, about {left / 60:.0f} min left", flush=True)
    if trial and did: print(f"THE WHOLE WALK WILL TAKE ABOUT {(time.time() - T) / did * whole / 3600:.1f} HOURS ON THIS PC", flush=True)
    print("ALL FINISHED", flush=True)


if __name__ == "__main__": main()
