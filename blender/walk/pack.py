"""Turns the finished renders into the files the page loads (needs ffmpeg and Pillow).
    python pack.py <renders folder> <page folder>
"""
import json, os, shutil, subprocess, sys
from PIL import Image

src, dst = sys.argv[1:3]; T = json.load(open(f"{src}/tour.json")); fps = T.get("fps", 30)
for d in "pmc": os.makedirs(f"{dst}/{d}", exist_ok=True)
big = False
ls = lambda d: sorted(os.listdir(f"{src}/{d}")) if os.path.isdir(f"{src}/{d}") else []  # the full HD walk brings no close-ups
for f in ls("pano"):
    im = Image.open(f"{src}/pano/{f}").convert("RGB"); n = f.rsplit(".", 1)[0]; im.save(f"{dst}/p/{n}.webp", quality=86, method=6)
    if im.width > 4096: big = True; im.resize((4096, 2048), Image.LANCZOS).save(f"{dst}/p/{n}-s.webp", quality=84, method=6)
for f in ls("front"): Image.open(f"{src}/front/{f}").convert("RGB").save(f"{dst}/p/{f.rsplit(".", 1)[0]}-f.webp", quality=86, method=6)  # the view ahead, sharper; tour.json says where it goes


def lift(im, g=1.9):
    """Brightens a close-up: more light in the middle tones, whites still held"""
    lin = [(v / 255 / 12.92) if v < 11 else ((v / 255 + .055) / 1.055) ** 2.4 for v in range(256)]; out = [x * g / (1 + x * (g - 1)) for x in lin]
    return im.point([round(255 * (12.92 * x if x < .0031308 else 1.055 * x ** (1 / 2.4) - .055)) for x in out] * 3)


for f in ls("close"): lift(Image.open(f"{src}/close/{f}").convert("RGB")).save(f"{dst}/c/{f.rsplit(".", 1)[0]}.webp", quality=86, method=6)
for n, L in T["legs"].items():  # scrolling steps through these, so: 48 frames a second, and a full picture every 6
    d = f"{src}/leg/{n}"; film = os.path.exists(d + ".mp4")  # already a video when it comes from finish.py
    if film: rate, count = L.get("fps", 24), int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", d + ".mp4"], capture_output=True, text=True, check=True).stdout.strip(" ,\n"))
    else: count = len(os.listdir(d)); rate = 48 if count - 1 == L.get("steps") else (count - 1) / L["sec"]
    source = ["-i", d + ".mp4"] if film else ["-framerate", f"{rate}", "-i", f"{d}/%04d.png"]; first = 0 if rate == 48 else round(2 * 48 / rate); last = first + round((count - 1) * 48 / rate)
    between = "null" if rate == 48 else "tpad=start_mode=clone:start=2:stop_mode=clone:stop=4,minterpolate=fps=48:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
    # one nearly lossless full HD master, then: AV1 for most browsers (a), HEVC for iPhones (h), H.264 for the rest; m = the walk in full, l = light copies to start with
    tall = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=height", "-of", "csv=p=0", source[-1] if film else f"{d}/{sorted(os.listdir(d))[0]}"], capture_output=True, text=True, check=True).stdout.strip(" ,\n") or 720)
    crisp = "" if tall >= 1080 else ",cas=0.55,unsharp=5:5:0.55:5:5:0"; master = f"{dst}/{n}.master.mp4"; ff = ["ffmpeg", "-y", "-v", "error"]
    bt = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "-an"]
    subprocess.run([*ff, *source, "-vf", f"{between},trim=start_frame={first}:end_frame={last + 1},setpts=PTS-STARTPTS,scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv{crisp}", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "6", *bt, master], check=True)
    half = r"select=not(mod(n\,2)),setpts=N/24/TB,scale=1280:720:flags=lanczos"; x265 = "keyint=12:min-keyint=12:scenecut=0:bframes=0:log-level=error"
    for k, look, codec in (
        ("ma", [], ["-c:v", "libsvtav1", "-preset", "6", "-crf", "40", "-g", "12", "-svtav1-params", "scd=0:tune=0"]),
        ("la", ["-vf", half, "-r", "24"], ["-c:v", "libsvtav1", "-preset", "5", "-crf", "52", "-g", "12", "-svtav1-params", "scd=0:tune=0"]),
        ("mh", [], ["-c:v", "libx265", "-preset", "medium", "-crf", "28", "-tag:v", "hvc1", "-x265-params", x265]),
        ("lh", ["-vf", half, "-r", "24"], ["-c:v", "libx265", "-preset", "medium", "-crf", "34", "-tag:v", "hvc1", "-x265-params", x265]),
        ("m", ["-vf", "scale=1280:720:flags=lanczos"], ["-c:v", "libx264", "-preset", "slow", "-crf", "22", "-g", "6", "-keyint_min", "6", "-sc_threshold", "0", "-bf", "0"]),
        ("l", ["-vf", half.replace("1280:720", "768:432"), "-r", "24"], ["-c:v", "libx264", "-preset", "slow", "-crf", "30", "-g", "6", "-bf", "0"])):
        os.makedirs(f"{dst}/{k}", exist_ok=True); subprocess.run([*ff, "-i", master, *look, *codec, *bt, f"{dst}/{k}/{n}.mp4"], check=True)
    os.remove(master)
if ls("pano"): T["small"] = big
json.dump(T, open(f"{dst}/tour.json", "w"))
here = os.path.dirname(os.path.abspath(__file__)); shutil.copy(f"{here}/preview/index.html", f"{dst}/index.html"); print("packed", dst)
