"""The first picture of the site: the view from the street, cut out of its 360 picture so it lines up with the walk (needs Pillow, numpy and scipy).
    python poster.py <street.webp> <tour.json> <out folder>
"""
import json, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import map_coordinates

pano, tour, out = sys.argv[1:4]; T = json.load(open(tour)); im = Image.open(pano).convert("RGB"); PW, PH = im.size; src = np.asarray(im, np.float32)
d = np.array(T["stops"]["street"]["look"]); yaw, pitch = np.arctan2(d[0], d[1]), np.arcsin(d[2]); s, c = np.sin, np.cos
f = np.array([s(yaw) * c(pitch), c(yaw) * c(pitch), s(pitch)]); r = np.array([c(yaw), -s(yaw), 0]); u = np.array([-s(yaw) * s(pitch), -c(yaw) * s(pitch), c(pitch)])
for name, W, H, q in (("poster", 1920, 1080, 82), ("poster-phone", 1080, 2338, 80)):
    t = np.tan(np.radians(T["fov"] / 2)); a = W / H; kx, ky = t * a, t
    if a > 16 / 9: kx, ky = t * 16 / 9, t * 16 / 9 / a
    x = ((np.arange(W) + .5) / W * 2 - 1) * kx; y = (1 - (np.arange(H) + .5) / H * 2) * ky; X, Y = np.meshgrid(x, y)
    D = f + r * X[..., None] + u * Y[..., None]; D /= np.linalg.norm(D, axis=-1, keepdims=True)
    px = (.5 + np.arctan2(D[..., 0], D[..., 1]) / (2 * np.pi)) * PW - .5; py = (.5 - np.arcsin(D[..., 2]) / np.pi) * PH - .5
    x0, x1, y0, y1 = int(px.min()) - 8, int(px.max()) + 9, int(py.min()) - 8, int(py.max()) + 9
    pic = np.stack([map_coordinates(src[y0:y1, x0:x1, i], [py - y0, px - x0], order=3) for i in range(3)], -1)
    pic = Image.fromarray(np.clip(pic + .5, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(W / 1080 * 1.1 if a < 1 else 1.3, 90, 0)); pic.save(f"{out}/{name}.webp", quality=q, method=6); print(name, pic.size)
