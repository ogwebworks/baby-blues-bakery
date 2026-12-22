# Shop interior: Blender source

The scene the shop tour uses, built entirely by script. Assets are fetched, not committed.

| Step | Command |
|---|---|
| 1. Fetch assets (about 100 MB, CC0) | `python scripts/fetch_polyhaven.py` |
| 2. Draw the menu board and sign | `python scripts/gen_textures.py` |
| 3. Render stills | `blender -b --factory-startup --python scripts/render_all.py -- --quality preview` |
| 4. Bake for the website | see the notes at the top of `scripts/export_web.py`; one stage per group |
| 5. Pack into `site/public/shop/shop.glb` | `cd ../site && node tools/build-shop-model.mjs <bake folder>` |

Step 3 also saves `bakery.blend`, which step 4 reads. `RANGE` in `export_web.py` must match `RANGE` in
`site/src/scripts/shop/baked.ts`, and fixture positions must match `site/src/scripts/shop/layout.ts`.

## Asset credits
All from Poly Haven under CC0 (no credit required, given anyway):

- [Croissant](https://polyhaven.com/a/croissant): Greg Zaal, Dario Barresi
- [Carrot Cake](https://polyhaven.com/a/carrot_cake): Greg Zaal, James Ray Cock
- [Hamburger Buns](https://polyhaven.com/a/hamburger_buns): Alexander Shulha
- [Strawberry Chocolate Cake](https://polyhaven.com/a/strawberry_chocolate_cake): Kuutti Siitonen (stills only)
- [Potted Plant 02](https://polyhaven.com/a/potted_plant_02): Rico Cilliers
- [Oak Veneer 01](https://polyhaven.com/a/oak_veneer_01): Jenelle van Heerden
- [Overcast Soil (Pure Sky)](https://polyhaven.com/a/overcast_soil_puresky): Jarod Guest, Sergej Majboroda (lighting)

Everything else is modelled by the scripts here.
