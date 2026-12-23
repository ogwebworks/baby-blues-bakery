# Walkthrough scene

The photoreal bakery for the homepage walk. Design: `docs/superpowers/specs/2026-12-23-bakery-walkthrough-design.md`.

1. `python ../scripts/fetch_polyhaven.py` downloads the scans.
2. `python signs.py <assets>/signs <serif.ttf> <script.ttf> <sans.ttf>` draws the signs. The scene also needs `Caveat-Bold.ttf` in the assets folder.
3. `python storefront.py store.blend` builds the street side (needs the `bpy` module; set `WALK_ASSETS` if the assets are elsewhere).

4. `python walk.py store.blend frames 960 540 14` renders the walk (124 frames). It skips finished frames, so it can be stopped and restarted. `python walk.py store.blend close 1280 800 40 close` renders each cake up close.
5. `python sounds.py <out>` makes the bell, door and background sounds from scratch (needs `numpy` and `ffmpeg`).

`surfaces.py` holds the materials and `cakes.py` the cakes (needs `numpy` and `matplotlib`).

## Credits
All scans are from Poly Haven under CC0. Fonts (Young Serif, Figtree, Caveat) are under the SIL Open Font License.

- [Croissant](https://polyhaven.com/a/croissant): Greg Zaal, Dario Barresi
- [Carrot Cake](https://polyhaven.com/a/carrot_cake): Greg Zaal, James Ray Cock
- [Hamburger Buns](https://polyhaven.com/a/hamburger_buns): Alexander Shulha
- [Strawberry Chocolate Cake](https://polyhaven.com/a/strawberry_chocolate_cake): Kuutti Siitonen
- [Potted Plant 02](https://polyhaven.com/a/potted_plant_02): Rico Cilliers
- [Potted Plant 04](https://polyhaven.com/a/potted_plant_04): James Ray Cock
- [Planter Box 01](https://polyhaven.com/a/planter_box_01): James Ray Cock
- [Shrub 02](https://polyhaven.com/a/shrub_02): Rico Cilliers
- [Grass Medium 01](https://polyhaven.com/a/grass_medium_01): Rob Tuytel, Rico Cilliers
- [Security Camera 01](https://polyhaven.com/a/security_camera_01): Alexander Otterbeck, Yann Kervran
- [Standing Chalkboard 01](https://polyhaven.com/a/standing_chalkboard_01): ParzivalCG
- [Oak Veneer 01](https://polyhaven.com/a/oak_veneer_01): Jenelle van Heerden
- [Rough Wood](https://polyhaven.com/a/rough_wood): Rob Tuytel
- [Fine Grained Wood](https://polyhaven.com/a/fine_grained_wood): Rob Tuytel
- [Concrete Floor 02](https://polyhaven.com/a/concrete_floor_02): Rob Tuytel
- [Asphalt 02](https://polyhaven.com/a/asphalt_02): Rob Tuytel
- [Gravel Concrete 03](https://polyhaven.com/a/gravel_concrete_03): Charlotte Baglioni
- [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall): Amal Kumar
- [Comfy Café](https://polyhaven.com/a/comfy_cafe): Sergej Majboroda
- [Overcast Soil (Pure Sky)](https://polyhaven.com/a/overcast_soil_puresky): Jarod Guest, Sergej Majboroda
- [Suburban Garden](https://polyhaven.com/a/suburban_garden): Dimitrios Savva, Jarod Guest

## Preview page

`preview/` holds the interactive page and the on-screen positions of the door and cakes (`walk.json`). The pictures and sounds are not in the repo: frames go in `sheets/`, eight to a sheet (two across, four down), the walk first and then the in-between door frames from `walk.py ... door`; cake close-ups go in `c/`; sounds go in `s/`.
