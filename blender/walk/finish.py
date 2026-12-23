"""Packs the finished renders into a small `send` folder: pictures as WebP, walking stretches as video.
    blender -b --factory-startup -P finish.py -- <renders folder> <send folder>
"""
import json, os, shutil, sys
import bpy

src, dst = [os.path.abspath(p) for p in sys.argv[-2:]]; FPS = json.load(open(os.path.join(src, "tour.json")))["fps"]; s = bpy.context.scene
s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.render.image_settings.file_format = "WEBP"; s.render.image_settings.color_mode = "RGB"
for kind, q in (("pano", 93), ("close", 92)):
    os.makedirs(os.path.join(dst, kind), exist_ok=True)
    for f in sorted(os.listdir(os.path.join(src, kind))):
        if not f.endswith(".png") or ".part" in f: continue
        im = bpy.data.images.load(os.path.join(src, kind, f)); s.render.image_settings.quality = q; im.save_render(os.path.join(dst, kind, f[:-4] + ".webp"), scene=s); bpy.data.images.remove(im); print("packed", kind, f, flush=True)
os.makedirs(os.path.join(dst, "leg"), exist_ok=True); r = s.render; s.sequencer_colorspace_settings.name = "sRGB"
for n in sorted(os.listdir(os.path.join(src, "leg"))):
    d = os.path.join(src, "leg", n); F = sorted(f for f in os.listdir(d) if f.endswith(".png") and ".part" not in f); ed = s.sequence_editor_create()
    st = ed.strips.new_image("leg", os.path.join(d, F[0]), 1, 1); [st.elements.append(f) for f in F[1:]]; st.frame_final_duration = len(F)
    im = bpy.data.images.load(os.path.join(d, F[0])); r.resolution_x, r.resolution_y = im.size; r.resolution_percentage = 100; r.fps = FPS; s.frame_start, s.frame_end = 1, len(F)
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.audio_codec = "NONE"; r.filepath = os.path.join(dst, "leg", n + ".mp4"); r.use_file_extension = False
    bpy.ops.render.render(animation=True); ed.strips.remove(st); print("packed leg", n, len(F), "frames", flush=True)
shutil.copy(os.path.join(src, "tour.json"), dst); print("PACKED", dst)
