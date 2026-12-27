# Walkthrough scene

The photoreal bakery for the homepage walk. Design: `docs/superpowers/specs/2026-12-23-bakery-walkthrough-design.md`.

1. `python ../scripts/fetch_polyhaven.py` downloads the scans.
2. `python signs.py <assets>/signs <serif.ttf> <script.ttf> <sans.ttf>` draws the signs. The scene also needs `Caveat-Bold.ttf` in the assets folder.
3. `python storefront.py store.blend` builds the street side (needs the `bpy` module; set `WALK_ASSETS` if the assets are elsewhere).

4. `python tour.py store.blend out preview` renders the 360 pictures, the walking stretches and a close-up of every item (`final` for full quality, `test` for a quick look). It skips finished files, so it can be stopped and restarted.
5. `python sounds.py <out>` makes the bell, door and background sounds from scratch (needs `numpy` and `ffmpeg`).

6. `python pack.py out ../../site/public/walk` makes the page's files (needs `ffmpeg`, Pillow, `numpy` and `scipy`): `p/` the 360 pictures, each as the six sides of a cube (`cube.py`: `0-5.webp` for computers, `s0-s5.webp` for phones, `low.webp` to show at once), `c/` the close-ups, and the walks of the tour as films of 60 frames a second, each forwards and as `<name>-back`: `t/` for every device, `ta/` (AV1) where the graphics card reads that, `tl/` small copies for slow lines. `tour.json` says where everything stands. Add names (`enter case counter deli fridge`) to make only those walks.

On Windows, `render.ps1` does steps 1, 3 and 4 at full quality with an installed Blender and packs the result; `-Preview` renders ten quick pictures to check the layout and `-Best` renders larger, cleaner pictures. `kit/` holds the finished signs and the lettering font it needs.

`render.ps1 -FullHD -Upload <GitHub user>` renders only the walk, at 1920x1080, with the camera moving the same distance between any two frames and turning gradually round the stops. It works in parts, and each part is packed into `out/send-hd` and pushed to the branch `renders-hd`:

- `first`: three frames, to check the look before the long part starts.
- `one`: every second frame, plus the view ahead at each stop (`front/`, a piece of an 8192 x 4096 picture; `tour.json` says which piece). This is a complete walk at 24 frames a second.
- `two`: the frames in between, for 48 frames a second. Until a stretch has all of them, `pack.py` makes them up.

`tour.json` then has `"even": true`, and `pack.py` gives each walk its slow start and stop.

`kit/signs/poster.png` is the window sign, the same picture as `window-sign.webp`. Change both together.

`between.py` makes the same walk on a computer without a graphics card. It renders about 100 pictures at 2560x1440 (`python between.py store.blend out-key keys`) and then works out all 60 frames a second from them (`... films`): for every frame it knows how far away each point is, and looks up where that point was in the two nearest pictures, so lettering and edges stay exact. Then `... glass` renders the glass of the shop's door for every frame and lays it over the finished films: through the slats of its blind there is always something that neither picture has seen. `pack.py out-key ../../site/public/walk` takes the result as it is. `films way` makes the inside shot of the page's opening the same way. Needs `opencv-python-headless` as well.

`film.py` renders the moving pieces for the sections under the walk: the cake that builds itself, the cake going into its box, each item of the menu turning, the words made of food and the icing dollop. `python film_pack.py <renders> ../../site` turns them into the files in `site/public/film/` (`turn/` holds the menu's pictures, `turn/s/` the small ones for phones). The words need `WORD_FONT`, a `.ttf` of Bagel Fat One.

`hero.py` renders the opening of the page: `front` is the storefront seen square on, with nothing where the sky is, so the page can put its own sky and the name behind the roof; `cakes` are three cakes on nothing, a picture every 5.5 degrees, and `turns` their films at 60 frames a second, worked out from those pictures like the walk (see `between.py`); `wide` and `tall` are a slow move from the door to the cinnamon rolls, for computers and phones. Finished pictures are skipped. `python hero_pack.py <renders> ../../site/public/hero` cuts the door out of the storefront so it can swing open, and makes the films. `python hero_pack.py <films of the walk> ../../site/public/hero stroll` makes the move from the door out of the walk instead (`door_shop_hd.mp4`, `shop_case_hd.mp4` and `case_counter_hd.mp4`), and `stroll-s` cuts the phone version out of that. When things happen in the opening is in `site/src/data/hero.js`.

`surfaces.py` holds the materials, `cakes.py` the cakes, `pastries.py` the pastries, cookies, pies and bread, and `fixtures.py` the case, fridge, stand and racks. They need `numpy`.

## Credits
All scans are from Poly Haven under CC0. Fonts (Young Serif, Figtree, Caveat, Bagel Fat One) are under the SIL Open Font License. The page's animation uses [GSAP](https://gsap.com) under its standard no-charge licence.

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
