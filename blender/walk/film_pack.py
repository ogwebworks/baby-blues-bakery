"""Turns the renders from film.py into the files the page loads.
    python film_pack.py <renders> <site folder>
"""
import os, sys, glob
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from blue import turn

src, site = sys.argv[1:3]; out = f"{site}/public/film"


def save(im, path, q): os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path, quality=q, method=4, alpha_quality=100)


def soft(im, floor=.80):
    """Rounds off the floor shadow (pure black, see-through) before the picture's edge, and gives cut-out edges the color of what they belong to instead of a dark fringe"""
    a = np.array(im.convert("RGBA")).astype(np.float32); h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x / w - .5) / .47, np.where(y / h > floor, (y / h - floor) / (.97 - floor), (floor - y / h) / .36)); k = np.clip((1 - r) / .55, 0, 1); k = k * k * (3 - 2 * k)
    A = a[..., 3]; shadow = np.clip(1 - a[..., :3].max(-1) / 26, 0, 1) * (A < 200); A *= 1 - shadow * (1 - k); A[A < 4] = 0; solid = (A > 250).astype(np.float32); C = np.zeros_like(a[..., :3]); W = np.zeros((h, w), np.float32); low = A.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): q = np.roll(solid, (dy, dx), (0, 1)); C += np.roll(a[..., :3] * solid[..., None], (dy, dx), (0, 1)); W += q; low = np.minimum(low, np.roll(A, (dy, dx), (0, 1)))
    rim = (A <= 250) & (W > 0) & (low < 14); a[rim, :3] = np.maximum(a[rim, :3], (C[rim] / W[rim][:, None])); high = A.copy()
    for d in ((0, 1), (1, 0), (0, -1), (-1, 0)): high = np.maximum(high, np.roll(A, d, (0, 1)))
    blur = lambda q, ax: (np.roll(q, 1, ax) + 2 * q + np.roll(q, -1, ax)) / 4; edge = (high > 250) & (low < 14); A[edge] = blur(blur(A, 0), 1)[edge]; A[:2] = A[-2:] = 0; A[:, :2] = A[:, -2:] = 0; return Image.fromarray(a.round().astype(np.uint8), "RGBA")


def fade(im, n=56):
    """Pieces that fly in or out dissolve at the picture's edge instead of being cut off"""
    a = np.array(im).astype(np.float32); h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; k = np.clip(np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / n, 0, 1); a[..., 3] *= k * k * (3 - 2 * k); return Image.fromarray(a.round().astype(np.uint8), "RGBA")


def frame(f):
    kind = os.path.basename(os.path.dirname(f)); p = f"{out}/{kind}/{os.path.basename(f)[:-4]}.webp"
    if os.path.exists(p) and os.path.getmtime(p) > max(os.path.getmtime(f), os.path.getmtime(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blue.py"))): return
    im = soft(turn(Image.open(f))); save(fade(im) if kind == "cake" else im, p, 80)


frames = sorted(glob.glob(f"{src}/cake/*.png") + glob.glob(f"{src}/box/*.png"))
if os.name == "posix":
    with ProcessPoolExecutor(4) as pool: list(pool.map(frame, frames, chunksize=4))
else: [frame(f) for f in frames]
for f in sorted(glob.glob(f"{src}/turn/*_11.png")):
    n = os.path.basename(f)[:-7]; p = f"{out}/turn/{n}.webp"
    if os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(f): continue
    T = [soft(Image.open(f"{src}/turn/{n}_{i:02d}.png")) for i in range(12)]; w = T[0].width; sheet = Image.new("RGBA", (w * 4, w * 3)); [sheet.paste(t, (i % 4 * w, i // 4 * w)) for i, t in enumerate(T)]; save(sheet, p, 80); save(sheet.resize((1120, 840), Image.LANCZOS), f"{out}/turn/s/{n}.webp", 80)  # the small ones are for phones
for f in glob.glob(f"{src}/words/*.png"): im = Image.open(f).convert("RGBA"); im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox()); save(im, f"{out}/words/{os.path.basename(f)[:-4]}.webp", 84); print(os.path.basename(f), im.size)
if os.path.exists(f"{src}/dollop.png"): save(Image.open(f"{src}/dollop.png").convert("RGBA").resize((112, 112), Image.LANCZOS), f"{out}/dollop.webp", 90)

# little pictures for the choices, made from the designer's own parts
C = f"{site}/public/cake"; op = lambda n: Image.open(f"{C}/{n}.webp").convert("RGBA")
def tint(im, c): c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]; r, g, b, a = im.split(); return Image.merge("RGBA", [q.point(lambda v, k=k: min(255, int(v * k * 1.08))) for q, k in zip((r, g, b), c)] + [a])
def shade(im, n): s = Image.open(f"{C}/{n}.webp").convert("RGB").resize(im.size); r, g, b, a = im.split(); from PIL import ImageChops as K; S = s.split()[0]; return Image.merge("RGBA", [K.multiply(q, S) for q in (r, g, b)] + [a])
def pick(name, layers, box): im = layers[0].copy(); [im.alpha_composite(l) for l in layers[1:]]; w = im.width; save(im.crop([int(v * w) for v in box]).resize((144, 144), Image.LANCZOS), f"{out}/pick/{name}.webp", 84)
P, W, K, R = "#a9d3f0", "#fdf8ef", "#f48aae", "round1"; full = (.03, .03, .97, .97); rim = (.08, .10, .50, .52); top = (.20, .06, .80, .66)
for s in ("round1", "round2", "round3", "heart", "square", "sheet"): pick(f"shape-{s}", [op(f"{s}/stage"), tint(shade(op(f"{s}/smooth"), f"{s}/b_shell_shadow"), P), tint(op(f"{s}/b_shell"), W)], full)
for f in ("smooth", "rustic"): pick(f"finish-{f}", [op(f"{R}/stage"), tint(op(f"{R}/{f}"), P)], (.12, .28, .70, .86))
om = op(f"{R}/smooth"); w = om.width; g = np.linspace(0, 1, w)[:, None, None]; k = np.clip((g - .35) / .45, 0, 1); a = np.array(om).astype(float); a[..., :3] *= (np.array([240, 248, 255]) * (1 - k) + np.array([98, 160, 215]) * k) / 255; pick("finish-ombre", [op(f"{R}/stage"), Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")], (.12, .28, .70, .86))
for b in ("shell", "bead", "rosette"): pick(f"border-{b}", [tint(shade(op(f"{R}/smooth"), f"{R}/b_{b}_shadow"), P), tint(op(f"{R}/b_{b}"), W)], rim)
pick("border-none", [tint(op(f"{R}/smooth"), P)], rim)
for d in ("rosettes", "roses", "flowers", "berries", "sprinkles"): fx = f"{R}/d_{d}"; pick(f"top-{d}", [tint(shade(op(f"{R}/smooth"), fx + "_shadow"), P)] + ([tint(op(fx), K)] if os.path.exists(f"{C}/{fx}.webp") else []) + [op(fx + "_fixed")], top)
pick("top-none", [tint(op(f"{R}/smooth"), P)], top)
cup = lambda s: [op("cups/stage"), op("cups/liner"), tint(op("cups/crumb"), "#efcf92"), tint(op(f"cups/f_{s}"), P)]; one = (.30, .30, .70, .70)
for s in ("swirl", "rose"): pick(f"pipe-{s}", cup(s), one)
for t in ("sprinkles", "berry", "pearls", "crumbs"): pick(f"cuptop-{t}", cup("swirl") + [op(f"cups/t_{t}_swirl")], one)
pick("cuptop-none", cup("swirl"), one); print("PACKED")
