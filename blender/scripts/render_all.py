"""Builds the bakery and renders the six reference views. Needs no internet.

  blender.exe -b --factory-startup --python-exit-code 1 --python render_all.py -- --quality preview
  options: --quality preview|final   --cams 1,3   --samples N   --cpu   --redo
"""
import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
import build_scene as bs

ROOT = os.path.dirname(HERE)
QUALITY = {"test": (640, 400, 32), "preview": (960, 600, 96), "final": (1920, 1200, 400)}


def say(*a):
    print(">>>", *a, flush=True)


def pick_device(force_cpu):
    if not force_cpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type == kind]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == kind
                say("Rendering on GPU:", gpus[0].name, kind)
                return "GPU"
    say("Rendering on CPU")
    return "CPU"


def configure(scene, device):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = device
    c.use_adaptive_sampling = True
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.caustics_reflective = c.caustics_refractive = False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 10, 5, 4
    c.transmission_bounces, c.transparent_max_bounces = 6, 40
    c.sample_clamp_indirect = 6.0
    c.blur_glossy = 0.5
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def meter(scene, out_dir):
    """Exposes each shot the way a photographer would: a tiny linear render sets the exposure."""
    r, img_set = scene.render, scene.render.image_settings
    scene.view_settings.exposure = 0
    r.resolution_x, r.resolution_y = 160, 100
    scene.cycles.samples, scene.cycles.adaptive_threshold = 48, 0.05
    img_set.file_format, img_set.color_depth = "OPEN_EXR", "32"
    r.filepath = os.path.join(out_dir, "_meter.exr")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    os.remove(r.filepath)
    px = px.reshape(-1, 4)
    lum = px[:, 0] * 0.2126 + px[:, 1] * 0.7152 + px[:, 2] * 0.0722
    mid = float(np.exp(np.log(lum + 1e-4).mean()))
    high = float(np.percentile(lum, 97))
    stops = min(math.log2(0.28 / mid), math.log2(2.2 / max(high, 1e-4)))
    return max(-4.0, min(5.0, stops)), mid, high


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--quality", choices=QUALITY, default="preview")
    p.add_argument("--cams", default="0,1,2,3,4,5")
    p.add_argument("--samples", type=int)
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--redo", action="store_true", help="render again even if the image exists")
    a = p.parse_args(argv)
    w, h, samples = QUALITY[a.quality]
    out_dir = os.path.join(ROOT, "renders", a.quality)
    os.makedirs(out_dir, exist_ok=True)

    wanted = [bs.CAMERAS[int(i)][0] for i in a.cams.split(",")]
    todo = [n for n in wanted if a.redo or not os.path.exists(os.path.join(out_dir, n + ".jpg"))]
    if not todo:
        say("All requested images already exist in", out_dir, "- add --redo to render them again")
        return

    needed = ["croissant/croissant_2k.gltf", "carrot_cake/carrot_cake_2k.gltf", "hamburger_buns/hamburger_buns_2k.gltf",
              "strawberry_chocolate_cake/strawberry_chocolate_cake_2k.gltf", "potted_plant_02/potted_plant_02_2k.gltf",
              "oak_veneer_01/diff.jpg", "oak_veneer_01/rough.jpg", "overcast_soil_puresky/overcast_soil_puresky_2k.hdr"]
    missing = [n for n in needed if not os.path.exists(os.path.join(ROOT, "assets", "polyhaven", n))]
    if missing:
        raise SystemExit("Missing assets, run fetch_polyhaven.py first: " + ", ".join(missing))

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    device = pick_device(a.cpu)
    say("Building the scene...")
    bs.build_full_scene()
    cams = bs.build_all_cameras()
    scene = bpy.context.scene
    configure(scene, device)
    scene.camera = cams["CAM_0_room"]
    say(f"Scene built in {time.time() - t0:.0f}s")
    if a.quality != "test":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "bakery.blend"))

    for i, name in enumerate(todo, 1):
        t = time.time()
        say(f"[{i}/{len(todo)}] {name}: metering light, then rendering at {w}x{h}...")
        scene.camera = cams[name]
        stops, mid, high = meter(scene, out_dir)
        scene.view_settings.exposure = stops
        scene.render.resolution_x, scene.render.resolution_y = w, h
        scene.cycles.samples = a.samples or samples
        scene.cycles.adaptive_threshold = 0.012 if a.quality == "final" else 0.03
        s = scene.render.image_settings
        s.file_format, s.quality = "JPEG", 94
        scene.render.filepath = os.path.join(out_dir, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        say(f"    saved {scene.render.filepath} ({time.time() - t:.0f}s, exposure {stops:+.1f}, mid {mid:.3f}, high {high:.2f})")
    say(f"ALL DONE in {(time.time() - t0) / 60:.1f} minutes. Images are in {out_dir}")


main()
