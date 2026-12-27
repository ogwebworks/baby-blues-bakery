"""Turns what hero.py rendered into the files of the page's opening (needs ffmpeg, Pillow and numpy).
    python hero_pack.py <renders> <site/public/hero> [front] [way] [way-s] [cakes]
    python hero_pack.py <films of the walk> <site/public/hero> stroll stroll-s      the way in, made from the walk that is there already
"""
import os, subprocess, sys, threading
import numpy as np
from PIL import Image, ImageFilter

src, dst = sys.argv[1:3]; only = sys.argv[3:] or ["front", "way", "way-s", "cakes"]; os.makedirs(dst, exist_ok=True)
DOOR = (.34792, .39219, .06875, .23385)  # left, top, width, height of the door in the storefront picture; the same numbers as in site/src/data/hero.js
FIELD = dict(drip_slice="#ffb3c7", rose_tiers="#7fd0dc", moon="#ffcb47")  # the colour behind each cake, and their order in the film
AIM = ((0, .335), (.75, .235), (1.5, .25), (2.25, .335), (3, .46), (3.75, .47), (6.9, .50))  # where a phone looks during the walk: second, share of the width
REEL, WAY = 2.7, 6.9  # seconds for one cake, seconds for the way in
BT = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-an"]; FF = ["ffmpeg", "-y", "-v", "error"]
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def film(path, frames, size, sec, move, look=""):
    """Seven pictures worked out between every two rendered ones; `move` says which moment of the way is shown when. Kept without loss, for `press`"""
    W, H = size; n = len(frames); w, h = frames[0].size; k = 8; last = (n - 1) * k; M = round(sec * 60); want = [round(move(j / (M - 1)) * last) for j in range(M)]
    p = subprocess.Popen([*FF, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "24", "-i", "-", "-vf", f"tpad=start_mode=clone:start=2:stop_mode=clone:stop=4,minterpolate=fps={24 * k}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,trim=start_frame={2 * k}:end_frame={2 * k + last + 1},setpts=PTS-STARTPTS,scale={W}:{H}:flags=lanczos:out_color_matrix=bt709:out_range=tv{look}", "-fps_mode", "passthrough", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    threading.Thread(target=lambda: ([p.stdin.write(f.tobytes()) for f in frames], p.stdin.close()), daemon=True).start()
    e = subprocess.Popen([*FF, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", "60", "-color_range", "tv", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", *BT, path], stdin=subprocess.PIPE); at, im = -1, None
    for i in want:
        while at < i:
            b = p.stdout.read(W * H * 3 // 2); im = b if len(b) == W * H * 3 // 2 else im; at += 1
        e.stdin.write(im)
    while p.stdout.read(1 << 20): pass
    e.stdin.close(); e.wait(); p.wait()


def press(path, parts, vf, fps, crf):
    """The parts one after the other, made small enough to send"""
    x = "".join(f"[{i}:v]" for i in range(len(parts))); subprocess.run([*FF, *sum((["-i", q] for q in parts), []), "-filter_complex", f"{x}concat=n={len(parts)}:v=1[a];[a]{vf}[v]", "-map", "[v]", "-r", str(fps), "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-g", str(fps), "-profile:v", "high", *BT, "-movflags", "+faststart", path], check=True); print(os.path.basename(path), round(os.path.getsize(path) / 1e6, 2), "MB", flush=True)


def shots(d): return [Image.open(f"{src}/{d}/{f}") for f in sorted(os.listdir(f"{src}/{d}")) if f.endswith(".png") and "part" not in f]


if "front" in only:
    im = Image.open(f"{src}/front.png").convert("RGBA"); W, H = im.size; x, y, w, h = DOOR; b = (round(x * W), round(y * H), round((x + w) * W), round((y + h) * H)); im.crop(b).convert("RGB").save(f"{dst}/door.webp", quality=88, method=6)
    a = np.array(im); under = np.cumsum(a[..., 3] > 200, axis=0) > 2; k = a[..., 3:] / 255; full = a[..., :3] * k + np.array((38, 32, 29)) * (1 - k); a[under, :3] = full[under]; a[under, 3] = 255  # the sky shines through the gaps between the shingles: close them
    a[b[1]:b[3], b[0]:b[2], 3] = 0; a[a[..., 3] == 0] = 0; im = Image.fromarray(a); im.save(f"{dst}/front.webp", quality=84, method=6, alpha_quality=92)
    a[:, :round(.30 * W)] = 0; a[:, round(.79 * W):] = 0; Image.fromarray(a).resize((min(W, 2400), min(H, 1600)), Image.LANCZOS).save(f"{dst}/front-s.webp", quality=80, method=6, alpha_quality=90); print("storefront", [round(os.path.getsize(f"{dst}/{f}") / 1e3) for f in ("front.webp", "front-s.webp", "door.webp")], "kB", flush=True)
glide = lambda x: .13 * x + .87 * (1 - (1 - x) ** 2.3)
for name, d, size, still in (("way", "wide", (1920, 1200), "in"), ("way-s", "tall", (720, 1440), "in-s")):
    if name not in only or not os.path.isdir(f"{src}/{d}"): continue
    F = [f.convert("RGB") for f in shots(d)]; F[0].resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2)).save(f"{dst}/{still}.webp", quality=80, method=6)
    film(f"{src}/{name}.mkv", F, size, WAY, glide, ",cas=0.35"); press(f"{dst}/{name}.mp4", [f"{src}/{name}.mkv"], "null", 60, 21)
if "cakes" in only:
    def pair(im, field, n):
        """The cake on its colour, and under it the same outline in white on black"""
        im = im.convert("RGBA").resize((n, n), Image.LANCZOS); out = Image.new("RGB", (n, 2 * n)); on = Image.new("RGB", (n, n), rgb(field)); on.paste(im, (0, 0), im); out.paste(on, (0, 0)); out.paste(im.getchannel("A").convert("RGB"), (0, n)); return out
    turn = lambda x: .2 * x + .8 * (1 - (1 - x) ** 3); sets = {n: shots(f"cakes/{n}") for n in FIELD if os.path.isdir(f"{src}/cakes/{n}")}; N = 1080
    for n, F in sets.items(): F[-1].convert("RGBA").save(f"{dst}/{n}.webp", quality=84, method=6, alpha_quality=90)
    jobs = [threading.Thread(target=film, args=(f"{src}/{k}.mkv", [pair(f, FIELD[k], N) for f in F], (N, 2 * N), REEL, turn)) for k, F in sets.items()]; [j.start() for j in jobs]; [j.join() for j in jobs]
    parts = [f"{src}/{k}.mkv" for k in sets]; press(f"{dst}/cakes.mp4", parts, "null", 60, 22); press(f"{dst}/cakes-s.mp4", parts, "scale=720:1440:flags=lanczos,fps=30", 30, 23)

W, H, w, K = 1920, 1080, 648, 4; raw = ["-f", "rawvideo", "-pix_fmt", "yuv420p"]; mkv = lambda c, path: subprocess.Popen([*FF, *raw, "-s", f"{c}x{H}", "-r", "60", "-color_range", "tv", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", *BT, path], stdin=subprocess.PIPE)


def still(n, name): subprocess.run([*FF, "-i", f"{src}/{n}.mkv", "-frames:v", "1", f"{src}/{n}.png"], check=True); Image.open(f"{src}/{n}.png").convert("RGB").save(f"{dst}/{name}.webp", quality=82, method=6); press(f"{dst}/{n}.mp4", [f"{src}/{n}.mkv"], "null", 60, 21)


if "stroll" in only:  # in through the door, past the cakes and up to the cinnamon rolls, at one unbroken pace
    ease = lambda u: .75 * u * u * u * (u * (u * 6 - 15) + 10) + .25 * u * u * (3 - 2 * u); M = round(WAY * 60)
    LEGS = (("door_shop", 3.70, 2.86), ("shop_case", 1.39, 0), ("case_counter", 1.38, 0)); total = sum(l - a for _, l, a in LEGS); go = lambda x: total * (.35 * x + .65 * (1 - (1 - x) ** 2))  # length of each stretch and where to come in
    e = mkv(W, f"{src}/way.mkv"); j, base, last = 0, 0, None
    for name, length, start in LEGS:
        n = int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", f"{src}/{name}_hd.mp4"], capture_output=True, text=True).stdout.strip(" ,\n")); at = [length * ease(i / K / (n - 1)) for i in range((n - 1) * K + 1)]; first = max(0, next(i for i, d in enumerate(at) if d >= start) // K * K - K)
        p = subprocess.Popen([*FF, "-ss", str(first / K / 48), "-i", f"{src}/{name}_hd.mp4", "-vf", f"setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=4,minterpolate=fps={48 * K}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", "-fps_mode", "passthrough", *raw, "-"], stdout=subprocess.PIPE)
        for i in range(first, len(at)):
            b = p.stdout.read(W * H * 3 // 2)
            if len(b) < W * H * 3 // 2: break
            last = b
            while j < M and go(j / (M - 1)) <= base + max(0, at[i] - start) and at[i] >= start: e.stdin.write(b); j += 1
        p.stdout.close(); p.wait(); base += length - start
    while j < M: e.stdin.write(last); j += 1
    e.stdin.close(); e.wait(); still("way", "in")

if "stroll-s" in only:  # the same walk on a phone held upright: a tall window that stays on the lit cakes, then on the rolls
    M = round(WAY * 60); t = np.arange(M + 240) / 60 - 2; x = np.interp(t, *zip(*AIM)); g = np.exp(-(np.arange(-90, 91) / 60 / .38) ** 2 / 2); x = np.convolve(np.pad(x, 90, "edge"), g / g.sum(), "valid")[120:120 + M]
    p = subprocess.Popen([*FF, "-i", f"{src}/way.mkv", *raw, "-"], stdout=subprocess.PIPE); e = mkv(w, f"{src}/way-s.mkv")
    for m in x:
        a = np.frombuffer(p.stdout.read(W * H * 3 // 2), np.uint8); q = int(round((m * W - w / 2) / 2)) * 2; y, u, v = a[:W * H].reshape(H, W), a[W * H:W * H * 5 // 4].reshape(H // 2, W // 2), a[W * H * 5 // 4:].reshape(H // 2, W // 2)
        e.stdin.write(b"".join(c.tobytes() for c in (y[:, q:q + w], u[:, q // 2:(q + w) // 2], v[:, q // 2:(q + w) // 2])))
    e.stdin.close(); e.wait(); p.wait(); still("way-s", "in-s")
