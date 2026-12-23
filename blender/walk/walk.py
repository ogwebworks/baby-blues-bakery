"""Poses the walk frame by frame and renders it. Frames that already exist are skipped, so it can be
stopped and started again.
    python walk.py <store.blend> <out folder> <width> <height> <samples> [first last step]"""
import math, os, sys, time
import bpy
from mathutils import Vector

APPROACH, OPEN, ENTER, GLIDE = 38, 24, 28, 34
TOTAL = APPROACH + OPEN + ENTER + GLIDE  # frame 0 is the street, the last one is at the cakes
A, B, C = APPROACH, APPROACH + OPEN, APPROACH + OPEN + ENTER
# frame: camera position, what it looks at, lens
KEYS = [(0, (-.10, -7.9, 1.55), (.25, 0, 1.62), 30), (A * .55, (-.72, -4.6, 1.55), (-.55, 0, 1.50), 29), (A, (-1.16, -2.85, 1.54), (-1.20, 0, 1.58), 25),
        (B, (-1.18, -2.45, 1.54), (-1.22, .6, 1.56), 25), (B + ENTER * .5, (-1.24, -.35, 1.54), (-1.20, 2.6, 1.22), 25), (C, (-1.30, 1.15, 1.52), (-1.32, 3.05, 1.08), 27),
        (C + GLIDE * .34, (-1.34, 2.02, 1.34), (-1.34, 3.06, 1.09), 31), (C + GLIDE * .68, (-.62, 1.98, 1.32), (-.60, 3.04, 1.04), 32), (TOTAL - 1, (.02, 2.02, 1.30), (-.02, 3.04, 1.01), 33)]


def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def curve(f, i):
    """Monotone-ish cubic through the keys, so the walk never jerks"""
    n = next((j for j in range(len(KEYS) - 1) if f <= KEYS[j + 1][0]), len(KEYS) - 2); k = KEYS; f0, f1 = k[n][0], k[n + 1][0]; t = (f - f0) / (f1 - f0)
    v = lambda j: Vector(k[j][i]) if i < 3 else Vector((k[j][i], 0, 0))
    def slope(j):
        if j in (0, len(k) - 1): return v(j) * 0
        a, b = (v(j) - v(j - 1)) / (k[j][0] - k[j - 1][0]), (v(j + 1) - v(j)) / (k[j + 1][0] - k[j][0])
        return Vector([0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(a, b)])
    h = f1 - f0; return v(n) * (2 * t ** 3 - 3 * t * t + 1) + slope(n) * h * (t ** 3 - 2 * t * t + t) + v(n + 1) * (3 * t * t - 2 * t ** 3) + slope(n + 1) * h * (t ** 3 - t * t)


def pose(f):
    s = bpy.context.scene; o = s.camera; ob = bpy.data.objects
    o.location = curve(f, 1); o.rotation_euler = (curve(f, 2) - o.location).to_track_quat("-Z", "Y").to_euler(); o.data.lens = curve(f, 3)[0]
    t = (f - A) / OPEN  # lever down, door swings out, lever springs back; shut again once we are well inside
    shut = smooth((f - C + 4) / 14); ob["DOOR_PIVOT"].rotation_euler = (0, 0, -math.radians(96) * smooth((t - .16) / .84) * (1 - shut))
    ob["LEVER"].rotation_euler = (0, math.radians(-38) * smooth(t / .14) * (1 - smooth((t - .3) / .15)), 0)
    hit = (t - .24) * OPEN / 12  # seconds after the door knocks the bell
    sw = 0 if hit < 0 else math.radians(34) * math.exp(-1.5 * hit) * math.sin(hit * 11.5); ob["BELL"].rotation_euler = (sw, 0, sw * .12); ob["CLAPPER"].rotation_euler = (-sw * 1.25, 0, 0)
    s.view_settings.exposure = .62 * smooth((f - B) / ENTER)  # eyes adjusting to the shop


# cake: where it stands on the counter, how far back the camera is, look-at height
CLOSE = dict(ruffled_chocolate=(-2.05, 3.05, 1.04, .46), rose_tiers=(-1.55, 3.10, 1.04, .72), drip_slice=(-1.08, 3.02, 1.085, .52), berry_heart=(-.62, 3.00, .955, .48), teal_garden=(-.18, 3.07, 1.095, .54), moon=(.30, 3.0, .945, .52), cupcakes=(.90, 3.0, .95, .50))


def closeups(out):
    s = bpy.context.scene; pose(TOTAL - 1); o = s.camera; o.data.lens = 50; o.data.dof.use_dof = True; o.data.dof.aperture_fstop = 7
    for n, (x, y, z, d) in CLOSE.items():
        p = os.path.join(out, n + ".png")
        if os.path.exists(p): continue
        o.location = (x + d * .22, y - d * 1.06, z + d * .42); t = Vector((x, y, z)); o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler(); o.data.dof.focus_distance = (t - o.location).length - .08
        s.render.filepath = p; bpy.ops.render.render(write_still=True); print("CLOSE", n, flush=True)


def main():
    a = sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); s = bpy.context.scene; c = s.cycles; out = os.path.abspath(a[1]); os.makedirs(out, exist_ok=True)
    s.render.resolution_x, s.render.resolution_y, c.samples = map(int, a[2:5]); s.render.resolution_percentage = 100; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.max_bounces = 7; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 5; s.render.use_persistent_data = True; s.render.image_settings.file_format = "PNG"
    if os.environ.get("WALK_THREADS"): s.render.threads_mode = "FIXED"; s.render.threads = int(os.environ["WALK_THREADS"])
    if a[5:6] == ["close"]: return closeups(out)
    if a[5:6] == ["door"]:  # the frames in between while the door swings, so it moves smoothly
        for i in range(int(a[6]), OPEN, int(a[7])):
            p = os.path.join(out, f"{i:02d}.png")
            if not os.path.exists(p): pose(A + i + .5); s.render.filepath = p[:-4] + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + ".part.png", p); print("DOOR", i, flush=True)
        return
    first, last, step = map(int, a[5:8]) if len(a) > 5 else (0, TOTAL - 1, 1)
    for f in range(first, last + 1, step):
        p = os.path.join(out, f"{f:04d}.png")
        if os.path.exists(p): continue
        t = time.time(); pose(f); s.render.filepath = p[:-4] + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + ".part.png", p); print("FRAME", f, round(time.time() - t, 1), flush=True)


if __name__ == "__main__": main()
