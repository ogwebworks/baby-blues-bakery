"""Turns the finished renders into the files the page loads (needs ffmpeg and Pillow).
    python pack.py <renders folder> <page folder>
"""
import json, os, shutil, subprocess, sys
from PIL import Image

src, dst = sys.argv[1:3]; T = json.load(open(f"{src}/tour.json")); fps = T.get("fps", 30)
for d in "pmc": os.makedirs(f"{dst}/{d}", exist_ok=True)
big = False
for f in sorted(os.listdir(f"{src}/pano")):
    im = Image.open(f"{src}/pano/{f}").convert("RGB"); n = f.rsplit(".", 1)[0]; im.save(f"{dst}/p/{n}.webp", quality=86, method=6)
    if im.width > 4096: big = True; im.resize((4096, 2048), Image.LANCZOS).save(f"{dst}/p/{n}-s.webp", quality=84, method=6)
def lift(im, g=1.9):
    """Brightens a close-up: more light in the middle tones, whites still held"""
    lin = [(v / 255 / 12.92) if v < 11 else ((v / 255 + .055) / 1.055) ** 2.4 for v in range(256)]; out = [x * g / (1 + x * (g - 1)) for x in lin]
    return im.point([round(255 * (12.92 * x if x < .0031308 else 1.055 * x ** (1 / 2.4) - .055)) for x in out] * 3)


for f in sorted(os.listdir(f"{src}/close")): lift(Image.open(f"{src}/close/{f}").convert("RGB")).save(f"{dst}/c/{f.rsplit(".", 1)[0]}.webp", quality=86, method=6)
for n, L in T["legs"].items():  # scrolling steps through these, so: 48 frames a second, and a full picture every 6
    d = f"{src}/leg/{n}"; film = os.path.exists(d + ".mp4")  # already a video when it comes from finish.py
    if film: rate, count = 24, int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", d + ".mp4"], capture_output=True, text=True, check=True).stdout.strip(" ,\n"))
    else: count = len(os.listdir(d)); rate = (count - 1) / L["sec"]
    source = ["-i", d + ".mp4"] if film else ["-framerate", f"{rate}", "-i", f"{d}/%04d.png"]; first = round(2 * 48 / rate); last = first + round((count - 1) * 48 / rate)
    between = "tpad=start_mode=clone:start=2:stop_mode=clone:stop=4,minterpolate=fps=48:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *source, "-vf", f"{between},trim=start_frame={first}:end_frame={last + 1},setpts=PTS-STARTPTS,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-g", "6", "-keyint_min", "6", "-sc_threshold", "0", "-bf", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "-an", f"{dst}/m/{n}.mp4"], check=True)
T["small"] = big; json.dump(T, open(f"{dst}/tour.json", "w"))
here = os.path.dirname(os.path.abspath(__file__)); shutil.copy(f"{here}/preview/index.html", f"{dst}/index.html"); print("packed", dst)
