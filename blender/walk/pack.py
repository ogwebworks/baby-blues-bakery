"""Turns the finished renders into the files the page loads (needs ffmpeg and Pillow).
    python pack.py <renders folder> <page folder> [walk ...]
"""
import json, os, subprocess, sys
from PIL import Image

src, dst = sys.argv[1:3]; T = json.load(open(f"{src}/tour.json"))
for d in "pc": os.makedirs(f"{dst}/{d}", exist_ok=True)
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
# The tour plays these as ordinary films, 60 frames a second: from one place to the next, and the same way back.
WALKS = {"enter": ["street_door", "open", "door_shop"], "case": ["shop_case"], "counter": ["case_counter"], "deli": ["counter_deli"], "fridge": ["deli_fridge"]}
ff = ["ffmpeg", "-y", "-v", "error"]; ease = lambda u: .75 * u * u * u * (u * (u * 6 - 15) + 10) + .25 * u * u * (3 - 2 * u); W, H = 1920, 1080
probe = lambda f, what, *more: subprocess.run(["ffprobe", "-v", "error", *more, "-select_streams", "v", "-show_entries", f"stream={what}", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout.strip(" ,\n")


def leg(n):
    """The frames of one stretch in full HD, slowing down at both ends. Between two rendered frames comes one worked out from its neighbours"""
    L = T["legs"][n]; d = f"{src}/leg/{n}"; film = os.path.exists(d + ".mp4"); one = d + ".mp4" if film else f"{d}/{sorted(os.listdir(d))[0]}"
    count = int(probe(one, "nb_read_packets", "-count_packets")) if film else len(os.listdir(d)); source = ["-i", one] if film else ["-framerate", "24", "-i", f"{d}/%04d.png"]; even = T.get("even")
    k = (8 if count - 1 < L.get("steps", 0) else 4) if even else 2; crisp = "" if int(probe(one, "height") or 720) >= 1080 else ",cas=0.55,unsharp=5:5:0.55:5:5:0"
    between = f"setpts=N/24/TB,tpad=start_mode=clone:start=2:stop_mode=clone:stop=4,minterpolate=fps={24 * k}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,trim=start_frame={2 * k}:end_frame={2 * k + (count - 1) * k + 1}"
    p = subprocess.Popen([*ff, "-r", "24", *source, "-vf", f"{between},setpts=PTS-STARTPTS,scale={W}:{H}:flags=lanczos:out_color_matrix=bt709:out_range=tv{crisp}", "-fps_mode", "passthrough", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    last = (count - 1) * k; M = round(L["sec"] * 48); pick = [round(ease(j / M) * last) for j in range(M + 1)] if even else range(last + 1); at = -1; im = None  # frames taken at even distances get their slow start and stop here
    for i in pick:
        while at < i: im = p.stdout.read(W * H * 3 // 2); at += 1
        yield im
    p.stdout.close(); p.wait()


def walk(name):
    raw = ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", "60"]; bt = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "-an"]; master = f"{dst}/{name}.master.mp4"
    p = subprocess.Popen([*ff, *raw, "-color_range", "tv", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "5", *bt, master], stdin=subprocess.PIPE); marks = []; n = 0
    for k, l in enumerate(WALKS[name]):
        marks.append(round(n / 60, 3))
        for i, im in enumerate(leg(l)):
            if i or not k: p.stdin.write(im); n += 1  # a stretch starts on the frame the last one ended with
    p.stdin.close(); p.wait(); T.setdefault("films", {})[name] = dict(sec=round(n / 60, 3), **(dict(marks=marks) if len(marks) > 1 else {}))
    for way, turn in (("", []), ("-back", ["reverse"])):
        for d, look, codec in (  # t for every device, ta where the graphics card reads AV1, tl to start with on a slow line
            ("t", [], ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", "18M", "-bufsize", "18M", "-g", "60", "-profile:v", "high", "-refs", "4", "-level", "4.2"]),
            ("ta", [], ["-c:v", "libsvtav1", "-preset", "5", "-crf", "33", "-g", "120", "-svtav1-params", "tune=0"]),
            ("tl", [r"select=not(mod(n\,2))", "scale=960:540:flags=lanczos"], ["-r", "30", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-g", "60"])):
            os.makedirs(f"{dst}/{d}", exist_ok=True); vf = ",".join(turn + look); subprocess.run([*ff, "-i", master, *(["-vf", vf] if vf else []), *codec, *bt, f"{dst}/{d}/{name}{way}.mp4"], check=True)
    os.remove(master); print("packed", name, n, "frames", flush=True)


only = sys.argv[3:]  # names of walks, to make just those
for n in only or WALKS: walk(n)
if ls("pano"): T["small"] = big
json.dump(T, open(f"{dst}/tour.json", "w"))
print("packed", dst)
