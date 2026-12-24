"""Turns the cake designer renders into small web pictures: python designer_pack.py <renders> <site folder>"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image


def load(p):
    b = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgba64le", "-"], capture_output=True, check=True).stdout, np.uint16).astype(np.float32) / 65535
    n = int(round((b.size / 4) ** .5)); return b.reshape(n, n, 4)


def bleed(a):
    """Runs colour out past the edge, so soft edges do not pick up black"""
    c, w = a[..., :3] * a[..., 3:], a[..., 3:].copy(); out, have = c.copy(), w.copy()
    for k in (1, 2, 4, 8):
        sc, sw = out.copy(), have.copy()
        for ax in (0, 1):
            for d in (-k, k): sc += np.roll(out, d, ax); sw += np.roll(have, d, ax)
        m = have < .02; out = np.where(m, sc, out); have = np.where(m, sw, have)
    return np.concatenate([np.where(have > 0, out / np.maximum(have, 1e-4), 0), a[..., 3:]], -1).clip(0, 1)


def save(a, p, q=84):
    im = Image.fromarray((a * 255 + .5).astype(np.uint8)); im.save(p, "WEBP", quality=q, alpha_quality=90, method=5, exact=True)


def main():
    src, dst = sys.argv[1:3]; info = {}
    for shape in sorted(os.listdir(src)):
        d = f"{src}/{shape}"; o = f"{dst}/public/cake/{shape}"; os.makedirs(o, exist_ok=True); info[shape] = json.load(open(d + "/info.json"))
        names = [f[:-4] for f in sorted(os.listdir(d)) if f.endswith(".png")]; base = load(d + "/base_half.png") if "base_half" in names else None
        for n in names:
            if n == "base_half": continue
            a = load(f"{d}/{n}.png")
            if n.endswith("_shadow"): r = np.where(base[..., 3] > .97, ((a[..., :3].mean(-1) + .004) / (base[..., :3].mean(-1) + .004)).clip(0, 1), 1); save(np.repeat(r[..., None], 3, -1), f"{o}/{n}.webp", 80)
            elif n == "drip_gloss": save((a[..., :3] * a[..., 3:]).clip(0, 1), f"{o}/{n}.webp", 80)
            elif shape == "slice" and n != "stage": save(np.concatenate([bleed(a)[..., :3], a[..., 3:]], -1), f"{o}/{n}.webp")
            elif n == "stage":  # the floor shadow fades out before the edge of the picture
                N = len(a); g = np.linspace(-1, 1, N); t = np.clip((1 - np.hypot(g[None], g[:, None] * .9)) / .34, 0, 1); t = t * t * (3 - 2 * t); f = np.where(a[..., :3].max(-1) < .12, np.minimum(t, 1), 1); a[..., 3] = np.where(a[..., 3] < .004, 0, a[..., 3] * f); e = np.clip((1 - np.maximum(np.abs(g[None]), np.abs(g[:, None]))) / .03 - .3, 0, 1); a[..., 3] *= e; save(bleed(a), f"{o}/{n}.webp")
            else: save(bleed(a), f"{o}/{n}.webp")
    json.dump(info, open(f"{dst}/src/data/cake.json", "w"), separators=(",", ":"))


main()
