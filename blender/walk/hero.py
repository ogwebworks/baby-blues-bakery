"""The pictures and turning cakes for the opening of the page.
    python hero.py <store.blend> <out> front              the storefront on its own, with nothing where the sky is
    python hero.py <store.blend> <out> wide | tall        the way in, for computers and for phones
    python hero.py <store.blend> <out> peek [name ...]    a few of them small and rough, to check the framing
    python hero.py - <out> cakes [name ...]               the cakes on nothing, a picture every 5.5 degrees (EVERY=1: twice as many)
    python hero.py - <out> turns [name ...]               their films, 60 frames a second, worked out from those pictures
Finished files are skipped, so it can be stopped and started again. WALK_THREADS limits the processor cores.
"""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector

IN = .40  # exposure inside, as in tour.py
FRONT = dict(pos=(.30, -7.5, 1.55), at=(.30, 0, 1.55), lens=20.4, size=(2880, 1920), shift=-.03, samples=72, ex=.12)
# the way in, in one go: from the door across the shop and up to the cinnamon rolls. Position, looking at, lens, sharp at, aperture
GLIDE = [((-1.22, .12, 1.50), (.05, 3.20, 1.12), 22, 2.9, 5.6), ((-1.02, 1.10, 1.47), (.08, 3.30, 1.16), 27, 2.2, 4), ((-.78, 1.95, 1.44), (.10, 3.42, 1.24), 36, 1.55, 3.2), ((-.62, 2.52, 1.42), (.08, 3.46, 1.31), 45, 1.08, 2.8)]
ASIDE = [-.55, -.40, -.12, 0]  # a phone sees less to the sides, so there it starts by looking more towards the cakes
FRAMES, WIDE, TALL = 56, (1600, 1000), (600, 1200)
CAKES = dict(drip_slice=-65, rose_tiers=19, moon=-12)  # which way each one faces at the end of its turn, in degrees: slice open, roses in front, moon as a crescent
FIELD, REEL = dict(drip_slice="#ffb3c7", rose_tiers="#7fd0dc", moon="#ffcb47"), 2.7  # the colour behind each cake and the seconds it gets; the same as in site/src/data/hero.js
EL = math.radians(17)  # how far you look down on the cakes
TURN, STEPS, SIZE = 110, 41, 1080  # degrees each cake turns, pictures it takes, width of a picture


def arg(n, d): return type(d)(os.environ.get(n, d))


def ready(s, samples, alpha=False):
    c, r = s.cycles, s.render; r.engine = "CYCLES"; c.device = "CPU"; c.samples = samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .025
    c.max_bounces = 7; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 5; r.use_persistent_data = True; r.resolution_percentage = 100; r.film_transparent = alpha
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA" if alpha else "RGB"; r.image_settings.color_depth = "8"
    if os.environ.get("WALK_THREADS"): r.threads_mode = "FIXED"; r.threads = int(os.environ["WALK_THREADS"])


def look(cam, pos, at): cam.location = pos; cam.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def shoot(path):
    if os.path.exists(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True); t = time.time(); bpy.context.scene.render.filepath = path + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(path + ".part.png", path); print("MADE", os.path.basename(path), f"{time.time() - t:.0f}s", flush=True)


def front(s, cam, path, k=1.0, samples=None):
    F = FRONT; ready(s, samples or F["samples"], True); d = cam.data; d.type = "PERSP"; d.lens = F["lens"]; d.shift_y = F["shift"]; d.dof.use_dof = False; look(cam, F["pos"], F["at"]); s.view_settings.exposure = F["ex"]
    s.render.resolution_x, s.render.resolution_y = [round(v * k) for v in F["size"]]; shoot(path); d.shift_y = 0


def along(P, u):
    """A smooth line through any number of points"""
    n = len(P) - 1; i = min(n - 1, int(u * n)); t = u * n - i; q = lambda k: P[max(0, min(n, k))]; a, b, c, d = q(i - 1), q(i), q(i + 1), q(i + 2)
    f = lambda a, b, c, d: .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
    return tuple(map(f, a, b, c, d)) if isinstance(a, tuple) else f(a, b, c, d)


def glide(s, cam, u, size, path, k=1.0, samples=24):
    pos, at, lens, sharp, f = [along([g[j] for g in GLIDE], u) for j in range(5)]; tall = size[1] > size[0]; at = (at[0] + (along(ASIDE, u) if tall else 0), at[1], at[2]); ready(s, samples); d = cam.data; d.type = "PERSP"; d.sensor_fit = "VERTICAL" if tall else "HORIZONTAL"; d.sensor_width = 36; d.sensor_height = 35
    d.lens = lens; d.shift_y = 0; d.dof.use_dof = True; d.dof.focus_object = None; d.dof.focus_distance = sharp; d.dof.aperture_fstop = f; look(cam, pos, at); s.view_settings.exposure = IN; s.render.resolution_x, s.render.resolution_y = [round(v * k) for v in size]; shoot(path); d.sensor_fit = "HORIZONTAL"


def stage(name, size, samples):
    """One cake alone in the light, as large as the picture allows. Returns the scene and the thing to turn"""
    import film as fm, cakes as ck, numpy as np
    ck.FINE = True; bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); roots = fm.one(name); lo, hi, P = fm.bounds(roots); mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)); g = bpy.data.objects.new("spin", None); bpy.context.scene.collection.objects.link(g)
    D, half = .10 * 2.12 * 85 / 36, 18 / 85; r, z = np.hypot(P[:, 0] - mid[0], P[:, 1] - mid[1]), P[:, 2] - mid[2]; c, e = math.cos(EL), math.sin(EL)
    def seen(k):  # lowest and highest point in the picture during the whole turn, and the widest
        a, b = r * k, z * k; v = np.r_[(b * c - a * e) / (D - a * c - b * e), (b * c + a * e) / (D + a * c - b * e)]; return v.min(), v.max(), (a / (D - b * e)).max()
    k, step = 0.0, 2.0
    for _ in range(40):  # as large as fits, with a little air
        step /= 2; q = seen(k + step) if (np.abs(z) + r).max() * (k + step) < D * .8 else None
        if q and max((q[1] - q[0]) / 2, q[2]) < half * .965: k += step
    low, high, _ = seen(k)
    for o in roots: o.parent = g; o.matrix_parent_inverse = Matrix.Translation(-mid)
    g.scale = (k, k, k); s = fm.lights(size, samples); s.camera.data.lens = 85; s.camera.data.shift_y = float(low + high) / 2 * 85 / 36; fm.aim(s.camera, (0, 0, 0), EL, D); s.render.image_settings.color_mode = "RGBA"
    return s, g


def turned(name, x): return (0, 0, math.radians(CAKES[name] - TURN + TURN * x))  # x: how much of the turn is done


def cakes(out, names):
    n, size, samples = arg("STEPS", STEPS), arg("SIZE", SIZE), arg("SAMPLES", 18)
    for name in names or CAKES:
        todo = [i for i in range(0, n, arg("EVERY", 2)) if not os.path.exists(f"{out}/cakes/{name}/{i:03d}.png") and ("ONLY" not in os.environ or str(i) in os.environ["ONLY"].split(","))]
        if not todo: continue
        s, g = stage(name, size, samples)
        for i in todo: g.rotation_euler = turned(name, i / (n - 1)); shoot(f"{out}/cakes/{name}/{i:03d}.png")


def turns(out, names):
    """The films of the turning cakes: every frame worked out from the two nearest pictures, see between.py. The upper half is the cake on its colour, the lower half its outline"""
    import cv2, subprocess, time, numpy as np, between as bw
    M, n, size, F = round(REEL * 60), arg("STEPS", STEPS), arg("SIZE", SIZE), 2; w = size * F; ease = lambda x: .2 * x + .8 * (1 - (1 - x) ** 3); os.makedirs(f"{out}/turn", exist_ok=True)
    for name in names or CAKES:
        path = f"{out}/turn/{name}.mkv"; at = sorted(int(f[:3]) for f in os.listdir(f"{out}/cakes/{name}") if f.endswith(".png") and "part" not in f); at = [i for i in at if i % 2 == 0]; field = np.array([int(FIELD[name][i:i + 2], 16) for i in (5, 3, 1)], np.float32)
        if os.path.exists(path): continue
        s, g = stage(name, size, 1); bw.ghost(()); s.render.film_transparent = False; s.render.resolution_x = s.render.resolution_y = w; s.render.resolution_percentage = 100; T = time.time()
        for o in s.objects: o.pass_index = 0 if o.name.startswith("cake_board") else 1  # the board stays where it is, and the shadow on it with it
        f = 85 / 36 * w; drop = s.camera.data.shift_y * w; X, Y = bw.rays(w, w, f, drop); bpy.context.view_layer.update(); cam = np.array(s.camera.matrix_world); back = np.linalg.inv(cam); have = {}; tmp = f"{out}/turn/_{name}.exr"
        def see(x): g.rotation_euler = turned(name, x); z, part = bw.shot(tmp); return np.where(z > 100, 0, z).astype(np.float32), part, np.array(g.matrix_world)
        def key(i):
            if i not in have:
                for q in [q for q in have if q < i - 2]: del have[q]
                im = cv2.imread(f"{out}/cakes/{name}/{i:03d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32); im[..., :3] *= im[..., 3:] / 255; z, part, m = see(i / (n - 1)); near, edge = bw.edges(z); have[i] = (im, near, edge(.004), m)
            return have[i]
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size}x{2 * size}", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", path + ".part.mkv"], stdin=subprocess.PIPE)
        for j in range(M):
            x = ease(j / (M - 1)); k = min(len(at) - 2, next((q for q in range(len(at) - 1) if at[q + 1] >= x * (n - 1)), len(at) - 2)); a, b = at[k], at[k + 1]; t = min(1, max(0, (x * (n - 1) - a) / (b - a))); A, B = key(a), key(b); z, part, m = see(x)
            q = bw.lookup(X, Y, f, drop, z, part, [(im, zk, edge, share, [np.eye(4), back @ mk @ np.linalg.inv(m) @ cam]) for (im, zk, edge, mk), share in ((A, 1 - t), (B, t))], (.0016, 0)); on = (z > 0)[..., None].astype(np.float32); q = np.clip(q[..., :3] / np.maximum(q[..., 3:] / 255, .05), 0, 255) * on
            q = cv2.resize(np.concatenate([q, on], -1), (size, size), interpolation=cv2.INTER_AREA); mask = q[..., 3:]; p.stdin.write(np.round(np.concatenate([q[..., :3] + field * (1 - mask), np.repeat(mask * 255, 3, -1)])).clip(0, 255).astype(np.uint8).tobytes())
            if j % 20 == 0: print(f"TURN {name} {j}/{M} {time.time() - T:.0f}s", flush=True)
        p.stdin.close(); p.wait(); os.replace(path + ".part.mkv", path); os.remove(tmp); print("TURNED", name, f"{time.time() - T:.0f}s", flush=True)


def main():
    store, out, what, *names = sys.argv[1:]; out = os.path.abspath(out)
    if what in ("cakes", "turns"): return dict(cakes=cakes, turns=turns)[what](out, names)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(store)); s = bpy.context.scene; cam = s.camera; import tour; tour.door(0)
    if what == "front": front(s, cam, f"{out}/front.png")
    if what in ("wide", "tall"):  # every fourth picture first, so there is something to look at early
        size = WIDE if what == "wide" else TALL
        for i in sorted(range(FRAMES), key=lambda i: (i % 4 != 0 and i != FRAMES - 1, i % 2, i)): glide(s, cam, i / (FRAMES - 1), size, f"{out}/{what}/{i:03d}.png", samples=arg("SAMPLES", 24))
    if what == "peek":
        for n in names or ["front", "wide", "tall"]:
            if n == "front": front(s, cam, f"{out}/peek/front.png", .25, 10); continue
            for u in (0, .33, .66, 1): glide(s, cam, u, WIDE if n == "wide" else TALL, f"{out}/peek/{n}_{u}.png", .3, 8)


if __name__ == "__main__": main()
