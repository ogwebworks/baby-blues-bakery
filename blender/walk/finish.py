"""Packs the finished renders into a small `send` folder: pictures as WebP, walking stretches as video.
    blender -b --factory-startup -P finish.py -- <renders folder> <send folder> [first]
With `first` it only packs the few frames there are, as pictures.
"""
import json, os, shutil, sys
import bpy

args = sys.argv[sys.argv.index("--") + 1:]; src, dst = [os.path.abspath(p) for p in args[:2]]; T = json.load(open(os.path.join(src, "tour.json"))); FPS = T["fps"]; s = bpy.context.scene
s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.render.image_settings.file_format = "WEBP"; s.render.image_settings.color_mode = "RGB"
def fresh(to, *made): return os.path.exists(to) and os.path.getmtime(to) > max(os.path.getmtime(f) for f in made)  # packed before, and nothing new since


def picture(f, to, q):
    if fresh(to, f): return
    im = bpy.data.images.load(f); s.render.image_settings.quality = q; im.save_render(to, scene=s); bpy.data.images.remove(im); print("packed", os.path.basename(to), flush=True)


done = lambda d: sorted(f for f in os.listdir(d) if f.endswith(".png") and ".part" not in f)
first = "first" in args; old = os.path.join(dst, "tour.json"); was = json.load(open(old))["legs"] if os.path.exists(old) else {}
if first:
    os.makedirs(os.path.join(dst, "first"), exist_ok=True)
    for n in sorted(os.listdir(os.path.join(src, "leg"))):
        F = done(os.path.join(src, "leg", n))
        for f in F if len(F) == 1 else []: picture(os.path.join(src, "leg", n, f), os.path.join(dst, "first", f"{n}_{f[:-4]}.webp"), 95)
for kind, q in () if first else (("pano", 93), ("front", 95), ("close", 92)):
    if not os.path.isdir(os.path.join(src, kind)): continue
    os.makedirs(os.path.join(dst, kind), exist_ok=True)
    for f in done(os.path.join(src, kind)): picture(os.path.join(src, kind, f), os.path.join(dst, kind, f[:-4] + ".webp"), q)
os.makedirs(os.path.join(dst, "leg"), exist_ok=True); r = s.render; s.sequencer_colorspace_settings.name = "sRGB"
for n in [] if first else sorted(os.listdir(os.path.join(src, "leg"))):
    d = os.path.join(src, "leg", n); F = done(d); fps = FPS; steps = T["legs"][n].get("steps")
    if steps and len(F) < steps + 1:  # the in-between frames aren't all there yet: use every second one
        F = [f for f in F if int(f[:4]) % 2 == 0]; fps = FPS // 2
        if len(F) != steps // 2 + 1: print("NOT COMPLETE YET, left out:", n, flush=True); continue
    T["legs"][n]["fps"] = fps; film = os.path.join(dst, "leg", n + ".mp4")
    if fresh(film, *[os.path.join(d, f) for f in F]) and was.get(n, {}).get("fps") == fps: print("packed before", n, flush=True); continue
    ed = s.sequence_editor_create()
    st = ed.strips.new_image("leg", os.path.join(d, F[0]), 1, 1); [st.elements.append(f) for f in F[1:]]; st.frame_final_duration = len(F)
    im = bpy.data.images.load(os.path.join(d, F[0])); r.resolution_x, r.resolution_y = im.size; r.resolution_percentage = 100; r.fps = fps; s.frame_start, s.frame_end = 1, len(F)
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "PERC_LOSSLESS" if steps else "HIGH"; r.ffmpeg.audio_codec = "NONE"; r.filepath = film + ".part"; r.use_file_extension = False
    bpy.ops.render.render(animation=True); os.replace(film + ".part", film); ed.strips.remove(st); print("packed leg", n, len(F), "frames", flush=True)
if not first: json.dump(T, open(os.path.join(dst, "tour.json"), "w"))
print("PACKED", dst)
