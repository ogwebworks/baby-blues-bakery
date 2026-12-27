"""The pictures and turning cakes for the opening of the page.
    python hero.py <store.blend> <out> front              the storefront on its own, with nothing where the sky is
    python hero.py <store.blend> <out> wide | tall        the way in, for computers and for phones
    python hero.py <store.blend> <out> peek [name ...]    a few of them small and rough, to check the framing
    python hero.py - <out> cakes [name ...]               the cakes turning, on nothing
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


def cakes(out, names):
    import film as fm, cakes as ck; ck.FINE = True
    n, size, samples = arg("STEPS", STEPS), arg("SIZE", SIZE), arg("SAMPLES", 18)
    for name in names or CAKES:
        todo = [i for i in range(n) if not os.path.exists(f"{out}/cakes/{name}/{i:03d}.png")]
        if not todo: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); ck._mats.clear(); roots = fm.one(name); lo, hi, P = fm.bounds(roots); mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)); g = bpy.data.objects.new("spin", None); bpy.context.scene.collection.objects.link(g)
        import numpy as np; D, half = .10 * 2.12 * 85 / 36, 18 / 85; r, z = np.hypot(P[:, 0] - mid[0], P[:, 1] - mid[1]), P[:, 2] - mid[2]; c, e = math.cos(EL), math.sin(EL)
        def seen(k):  # lowest and highest point in the picture during the whole turn, and the widest
            a, b = r * k, z * k; v = np.r_[(b * c - a * e) / (D - a * c - b * e), (b * c + a * e) / (D + a * c - b * e)]; return v.min(), v.max(), (a / (D - b * e)).max()
        k, step = 0.0, 2.0
        for _ in range(40):  # as large as fits, with a little air
            step /= 2; q = seen(k + step) if (np.abs(z) + r).max() * (k + step) < D * .8 else None
            if q and max((q[1] - q[0]) / 2, q[2]) < half * .965: k += step
        low, high, _ = seen(k)
        for o in roots: o.parent = g; o.matrix_parent_inverse = Matrix.Translation(-mid)
        g.scale = (k, k, k); s = fm.lights(size, samples); s.camera.data.lens = 85; s.camera.data.shift_y = float(low + high) / 2 * 85 / 36; fm.aim(s.camera, (0, 0, 0), EL, D); s.render.image_settings.color_mode = "RGBA"
        for i in sorted(todo, key=lambda i: (i % 2, i)):
            if "ONLY" in os.environ and str(i) not in os.environ["ONLY"].split(","): continue
            g.rotation_euler = (0, 0, math.radians(CAKES[name] - TURN + TURN * i / (n - 1))); shoot(f"{out}/cakes/{name}/{i:03d}.png")


def main():
    store, out, what, *names = sys.argv[1:]; out = os.path.abspath(out)
    if what == "cakes": return cakes(out, names)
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
