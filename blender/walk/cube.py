"""Turns the 360 pictures into the six sides of a cube, which is what a graphics card reads fastest.
    python cube.py <out folder> <360 picture> ...
Side 4 looks north (into the shop), 0 east, 5 south, 1 west, 2 up, 3 down. For each place: 0-5.webp for computers, s0-s5.webp for phones,
and low.webp, all six in one small strip, so there is something to turn the moment you touch it.
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import map_coordinates

BIG, SMALL, LOW = 2048, 1280, 384


def rays(side, n):
    s, t = np.meshgrid((np.arange(n) + .5) / n * 2 - 1, (np.arange(n) + .5) / n * 2 - 1); o = np.ones_like(s)
    return {0: (o, -s, -t), 1: (-o, s, -t), 2: (s, t, o), 3: (s, -t, -o), 4: (s, o, -t), 5: (-s, -o, -t)}[side]  # east, north, up


def sides(job):
    out, f = job; n = os.path.splitext(os.path.basename(f))[0]; im = np.asarray(Image.open(f).convert("RGB")).astype(np.float32); h, w = im.shape[:2]; im = np.pad(im, ((4, 4), (4, 4), (0, 0)), mode="wrap"); im[:4] = im[4]; im[-4:] = im[-5]
    os.makedirs(f"{out}/{n}", exist_ok=True); strip = Image.new("RGB", (LOW, LOW * 6))
    for k in range(6):
        x, y, z = rays(k, BIG); u = (np.arctan2(x, y) / (2 * np.pi) + .5) * w - .5 + 4; v = (.5 - np.arctan2(z, np.hypot(x, y)) / np.pi) * h - .5 + 4
        a = np.stack([map_coordinates(im[..., c], [v, u], order=3, mode="nearest", output=np.float32) for c in range(3)], -1); im8 = Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8))
        im8.filter(ImageFilter.UnsharpMask(1.1, 70, 1)).save(f"{out}/{n}/{k}.webp", quality=84, method=5)
        im8.resize((SMALL, SMALL), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.8, 45, 1)).save(f"{out}/{n}/s{k}.webp", quality=82, method=5); strip.paste(im8.resize((LOW, LOW), Image.LANCZOS), (0, k * LOW))
    strip.save(f"{out}/{n}/low.webp", quality=74, method=5); print(n, flush=True)


if __name__ == "__main__":
    jobs = [(sys.argv[1], f) for f in sys.argv[2:]]
    if os.name == "posix":
        with ProcessPoolExecutor(min(3, len(jobs))) as pool: list(pool.map(sides, jobs))
    else: [sides(j) for j in jobs]
