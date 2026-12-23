"""Downloads every Poly Haven (CC0) asset the scene uses. Files already on disk are skipped.
Run with normal Python, not Blender. After this finishes, rendering needs no internet."""
import hashlib
import json
import os
import time
import urllib.request

ASSET_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "polyhaven"))
MODELS = ["croissant", "carrot_cake", "hamburger_buns", "strawberry_chocolate_cake", "potted_plant_02",
          "potted_plant_04", "planter_box_01", "shrub_02", "grass_medium_01", "security_camera_01", "standing_chalkboard_01"]
TEXTURES = ["oak_veneer_01", "rough_wood", "fine_grained_wood", "concrete_floor_02", "asphalt_02", "gravel_concrete_03", "painted_plaster_wall"]
HDRIS = [("comfy_cafe", "4k"), ("overcast_soil_puresky", "2k"), ("suburban_garden", "4k")]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) asset-fetch/1.0"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except OSError as e:
            if attempt == 4:
                raise
            print("  connection dropped, retrying:", e)
            time.sleep(2 ** (attempt + 1))


def get_json(url):
    return json.loads(fetch(url))


def download(entry, path):
    md5 = entry.get("md5")
    if os.path.exists(path):
        with open(path, "rb") as f:
            if md5 is None or hashlib.md5(f.read()).hexdigest() == md5:
                print("  have", os.path.relpath(path, ASSET_DIR))
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = fetch(entry["url"])
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise SystemExit(f"Corrupt download, run again: {path}")
    with open(path, "wb") as f:
        f.write(data)
    print("  saved", os.path.relpath(path, ASSET_DIR), len(data) // 1024, "KB")


def main():
    credits = []

    def credit(name, kind):
        info = get_json(f"https://api.polyhaven.com/info/{name}")
        credits.append({"name": info.get("name", name), "id": name, "type": kind,
                        "authors": info.get("authors"),
                        "source": f"https://polyhaven.com/a/{name}", "license": "CC0"})

    for name in MODELS:
        g = get_json(f"https://api.polyhaven.com/files/{name}")["gltf"]["2k"]["gltf"]
        out = os.path.join(ASSET_DIR, name)
        download(g, os.path.join(out, os.path.basename(g["url"])))
        for rel, inc in g.get("include", {}).items():
            download(inc, os.path.join(out, rel))
        credit(name, "model")
    for name in TEXTURES:
        files = get_json(f"https://api.polyhaven.com/files/{name}")
        for src, short in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
            download(files[src]["2k"]["jpg"], os.path.join(ASSET_DIR, name, f"{short}.jpg"))
        credit(name, "texture")
    for name, res in HDRIS:
        h = get_json(f"https://api.polyhaven.com/files/{name}")["hdri"][res]["hdr"]
        download(h, os.path.join(ASSET_DIR, name, f"{name}_{res}.hdr"))
        credit(name, "hdri")

    with open(os.path.join(ASSET_DIR, "credits.json"), "w", encoding="utf-8") as f:
        json.dump(credits, f, indent=2)
    print("ALL ASSETS READY - no internet needed from here on")


if __name__ == "__main__":
    main()
