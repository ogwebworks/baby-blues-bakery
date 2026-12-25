# Blender brief: photoreal bakery world, loaded live into the site

Paste everything below the line into your Blender assistant, for example Claude with a Blender MCP connection. It also works as a brief for a 3D artist.

**The goal:** rebuild this room and its products in Blender for real photoreal quality, then export them as glTF so the website loads them straight into its existing live scene. The site's interaction model doesn't change — the same scroll-driven camera tour, the same click-a-cake-to-zoom-while-it-stays-in-the-case cabinet, and the same drag-to-spin cake designer — only what's being rendered does: photoreal geometry and materials instead of procedurally-generated ones.

It produces three things the website loads directly:

1. The **room environment** — the shop itself and every fixture in it — as glTF.
2. The **21 display cakes** in the cabinet, as glTF plus a label manifest, each one individually clickable.
3. The **configurable parts** for the live cake/cupcake/pie/cookie/pastry designer, as glTF — unchanged from the earlier version of this brief.

A pre-rendered image sequence or a few hero stills are optional extras (see the end) — nice for a loading poster or a social clip, but not what the site runs on.

---

## Prompt

You are a senior 3D environment and product artist working in Blender 4.x with Cycles. Build a photoreal interior of a small-town Southern US bakery.
Everything you build gets exported as glTF and loaded into a live, already-working three.js scene — not just rendered as images — so follow the delivery specs at the end exactly, especially which objects must stay separate.

### Hard rules

- **The bakery's own brand.** Since December 2026 the signs carry Baby Blues Bakery's name and window sign, with its agreement. No other business's name, logo or photos. No trademarked products either: say "cookies & cream", not a brand name. Every sign and label uses only generic text such as "Cherry Cheesecake" or "Made to order".
- **Licensed assets only.**
  - Use only assets you model yourself, or assets licensed for commercial use: Poly Haven (CC0 textures, HDRIs and models), ambientCG (CC0), or Sketchfab models marked CC0 or CC-BY.
  - Keep `credits.csv` with: asset, author, source URL, licence, and the attribution text required.
  - Do not use anything marked NC (non-commercial) or "editorial".
- **Real-world scale.** 1 Blender unit = 1 metre. Example sizes: an 8-inch cake is 0.203 m across and about 0.10 m tall; a standard cupcake liner is 5 cm across the top.
- **No people, and no readable prices.**

### The room (about 7 m wide × 6.8 m deep × 3.2 m tall)

- **Walls and floor:**
  - Walls painted soft sky blue (about #A8D2E2), with white board-and-batten wainscot up to 1 m.
  - Floor of black and white checkerboard tiles (30 cm vinyl or ceramic). Slightly worn, with a gentle sheen and subtle roughness variation.
- **Light:**
  - Daylight comes from a storefront window, front left and out of shot. Use a Poly Haven daylight HDRI plus a sun lamp, warm (about 5200 K), giving soft-edged shadows.
  - Four white cone pendant lamps hang from the ceiling (about 2.55 m up), spread across the room above the fridge, the cake wall and the design counter. Use real emission and a warm 2700 K bulb colour.
- **Back wall:** a framed chalkboard reading "Made to order" with categories: Birthday cakes, Wedding tiers, Sheet cakes, Smash cakes, Cupcakes, Cheesecakes, Cookies, Pastries. Hand-lettered chalk look.

### Fixtures (positions are the centre of each base, in metres)

1. **Glass-door reach-in fridge** at (-2.05, 0, -2.85). It is 0.84 wide × 0.66 deep × 2.02 tall.
   - Black powder-coated frame, a single glass door slightly ajar, and white wire shelves at heights 0.42, 0.82, 1.22 and 1.62.
   - Cool LED strip light inside, with real glass (IOR 1.5, thin) and subtle reflections.
2. **Black refrigerated deli case — the main cake wall** at (0.3, 0, -2.75). It is **2.7 wide × 0.85 deep × 1.3 tall** (the big display piece the whole room is built around, so get its scale right before anything else).
   - Angled front glass, a light cream interior deck, a stainless steel top and a warm LED strip.
   - Two white wire shelves at 0.66 and 1.0, plus the floor at 0.33: **three display levels, 7 cakes across each, 21 cakes in all**. See Products for the variety.
   - On the stainless top, left to right: a small standing printed menu card (see Products), a clear acrylic three-step display holding cookies and pastries on parchment, a small chalkboard sign on a wooden stand reading "Cinnamon Rolls", and a tray of cannoli and eclairs.
3. **Design counter** at (2.55, 0, -2.6). It is 1.1 wide × 0.7 deep × 0.92 tall.
   - White batten front and a warm oak top.
   - On top, a white ceramic cake turntable, 38 cm plate on a pedestal.
4. **Black metal and oak wall shelving** on the right wall, centred about (3.25, 0, -1.2) and facing into the room, holding folded white bakery boxes, bagged bread loaves, a tray of fudge and bars, a 6-count cookie box, and a sheet pan of frosted cupcakes.
5. **Freestanding tiered cupcake stand** on the open floor near the cases, about (-1.3, 0, -1.55): a white pedestal about 0.9 m tall carrying three shrinking tiers, each ringed with cupcakes in mixed frosting styles (tall swirl, rose, dollop) and toppings (berries, sprinkles, pecans, sugar pearls).
6. **Three original wall paintings** — abstract, text-free soft colour-field art in simple wood frames with a white mat. No photos, no text, nothing resembling a real artwork or brand. About 0.5 × 0.64 m and 0.4 × 0.4 m on the back wall flanking the menu board, and 0.4 × 0.54 m on the left side wall.
7. **A round wall clock**, about 32 cm across: black rim, cream face, black hour/minute hands, simple tick marks. On the back wall above the fridge.
8. **A potted plant** in the back-left corner, near (-3.25, 0, -2.8): a terracotta pot, dark soil, and a leafy plant about 0.5–0.65 m tall.

### Products (model them carefully; this is where realism is won)

- **Detail:**
  - Buttercream needs piped detail with real star-tip ridges. Rosettes, shell borders and bead borders should be modelled geometry, not textures. A subtle subsurface scattering (SSS) look is fine.
  - Frosting gets slight spatula marks, a soft sheen and micro-imperfections: no perfect CG smoothness, and slight asymmetry everywhere.
  - Food surfaces:
    - Baked goods get crumb and pore detail from displacement or normal maps.
    - Glazes and fruit toppings are glossy, with clearcoat.
    - Chocolate is satin.
    - Powdered sugar is a particle dusting.
- **Fridge:**
  - Pies and cheesecakes in clear ribbed clamshells with white printed labels: cherry cheesecake, strawberry cheesecake, key lime, coconut cream, peanut-butter-cup pie, cookies & cream pie.
  - Layered pudding cups with dome lids: banana pudding, strawberry shortcake.
  - Glazed pound cakes in clamshells.
- **Deli case — the 21-cake wall:** round, square and heart cakes, 6 inches, smooth-frosted, with piped borders (shell, rosette or bead) across a wide mix of colours — white, chocolate, teal, navy, blush pink, mint, lavender, sky blue, butter yellow — topped with rosette sprays, drop flowers, sprinkles, polka dots, a gold moon-and-stars pair, or chocolate-dipped strawberries. No two cakes alike. A few to anchor the variety:
    - a white heart cake with chocolate-dipped strawberries and a red shell border;
    - a rustic chocolate cake with a caramel rosette border;
    - a teal cake with a bead border and sprinkles;
    - a navy cake with a gold moon and stars;
    - a blush-pink cake with a white drop-flower spray;
    - a mint cake with green polka dots.
- **On top of the deli case:** a small framed printed card reading "Today's Cakes" listing shapes and sizes only, no prices; the acrylic three-step display with assorted cookies (chocolate chip, peanut butter, snickerdoodle, oatmeal, thumbprint, sugar) on its lower two shelves and pastries (cinnamon rolls, cherry and blueberry turnovers, cream puffs) on top; a small chalkboard sign on a wooden stand reading "Cinnamon Rolls"; and a tray of cannoli and eclairs.
- **Design counter top:** a small stack of flat-packed white cake boxes and a jar of piping tips, for context around the turntable.

### Cameras (name them exactly; 35 mm sensor, horizontal fit, frame about 8:5)

| Name | Position | Looks at | Focal length |
|---|---|---|---|
| CAM_0_room | (0.5, 1.62, 2.9) | (0.1, 1.0, -2.6) | 26 mm |
| CAM_1_fridge_top | (-1.95, 1.55, -1.1) | (-2.05, 1.4, -2.85) | 35 mm |
| CAM_2_fridge_low | (-2.0, 0.98, -1.7) | (-2.05, 0.66, -2.85) | 33 mm |
| CAM_3_cakewall | (0.3, 1.05, -0.55) | (0.3, 0.78, -2.75) | 25 mm |
| CAM_4_menu | (-0.45, 1.47, -1.6) | (-0.45, 1.32, -2.9) | 42 mm |
| CAM_5_design | (2.59, 1.43, -1.62) | (2.61, 1.11, -2.6) | 39 mm |

These are reference framings, not a required export: the website's own camera (already built, already working) is what actually moves through the room at runtime, so you don't need to bake CAM_0…CAM_5 as literal Blender cameras unless it helps you check lighting and composition as you work. The position and look-at point are what must match the site; the focal length is just a starting point for framing. CAM_3_cakewall is deliberately wide and pulled back — it has to fit the full 2.7 m cake wall in frame. CAM_4_menu is a tight shot of the printed menu card at the case's left end, not a general "top of the case" shot.
Use depth of field as a lighting/composition check only: f/2.8 to f/4, focused on the products.

**Optional, only if you're also producing the bonus image-sequence tour below:** make one animated camera, **CAM_tour**, that glides through stops 0 → 5 over 300 frames at 30 fps:

- smooth Bezier ease;
- a 20-frame hold at each stop;
- no roll, and a slight handheld drift (noise modifier, very low amplitude).

### Render settings (for the optional pre-rendered extras only)

- Cycles, 512–1024 samples with OpenImageDenoise.
- Filmic or AgX colour management, "Medium High Contrast" look.
- Motion blur on for the tour.

The live glTF models carry no baked Cycles lighting — the website lights the scene itself in three.js (daylight plus warm case lights, already built). Bake ambient occlusion into each material's AO slot as noted below, but leave direct lighting out of the textures.

### Deliverables (export to a folder named `bakery-export/`)

1. **Room environment** as glTF (.glb) — the shop shell (walls, floor, ceiling, wainscot, menu board, order sign) and every fixture from the Fixtures list above **except** the 21 display cakes and the design counter's swappable design, which are deliverables 2 and 3 below: the fridge and its stock, the cabinet shell plus everything on top of it, the design counter body and turntable stand, the wall shelving and its stock, the cupcake stand, the three paintings, the clock, and the plant.
   - Real-world scale. One file is fine, or a couple of linked files if that's easier to manage (say `room.glb` plus `room-props.glb`). Y-up (glTF's default) — Blender's exporter converts from its own Z-up automatically, so just build at the metre positions given above and export normally.
   - Bake ambient occlusion into each material's AO slot; leave direct/Cycles lighting out of the textures (see Render settings above).
   - PBR textures, KTX2 (preferred) or WebP: around 2048 px for large surfaces (walls, floor, cabinet glass and metal), 1024 px for small props.
   - Budget: under about 8 MB total (geometry + textures) after compression, so the room appears within a few seconds on an ordinary connection. If the whole room doesn't fit that comfortably, split it into `room.glb` (walls, floor, ceiling, the big fixtures) and `room-props.glb` (paintings, clock, plant, shelving stock, cupcake stand) so the two can load in parallel.
2. **The 21 display cakes**, as glTF (.glb), already placed at their final positions inside the cabinet (the floor and two shelves, 7 across each) so the website doesn't have to re-place them.
   - **Keep every cake as its own separate object/node. Never join, merge or instance them together, even for optimization.** The website picks a cake by raycasting to its node, so merging any of them into one mesh breaks click-to-zoom for all 21. (Instancing repeated sub-details *within* a single cake, like identical piped dots, is fine.)
   - Name the 21 cake root objects `cake_01` … `cake_21`, numbered floor level left-to-right, then the middle shelf, then the top shelf.
   - Origin of each cake at its own base centre.
   - Alongside the glTF, write `cake-catalog.json`: an array of 21 `{ "node": "cake_01", "label": "…" }` entries, one per cake, with a short label in the style already used elsewhere in this brief (for example "Teal cake with a bead border and sprinkles") — this is the text the website shows when a visitor clicks that cake.
3. **Configurable parts** as glTF (.glb), for the live designer on the counter. Rules for every part:
   - Origin at the bottom centre.
   - PBR textures at 1024 px, with ambient occlusion baked into the AO slot. Default material colours white, where the website tints them.
   - Apply all modifiers.
   - Each file under 1.5 MB after this command:
     ```bash
     npx @gltf-transform/cli optimize in.glb out.glb --compress meshopt --texture-compress webp --texture-size 1024
     ```

   Parts to export:
   - **Cake bodies** for round, square, heart and sheet shapes, at 6", 8" and 10", 10 cm tall, smooth-frosted. Also tier-height variants, scaled 0.7× and 0.48× for upper tiers.
   - **Piping pieces:** one rosette, one shell, one bead, one star drop, one leaf, one five-petal drop flower, and a 20-segment shell-border ring and bead-border ring for each shape and size.
   - **Toppings:** a chocolate-dipped strawberry, a plain strawberry, a pecan half, a sprinkle (instanced on the web), a sugar pearl, a gold moon and a gold star.
   - A drip ring per shape and size.
   - A cake slice on a plate, with separate sponge and filling meshes so they can be recoloured.
   - **Cupcakes:** a liner, a cake dome, and frostings in tall swirl, rose and dollop styles.
   - **Pies:** a foil pan with crust, top surfaces for each pie topping, and a clamshell lid.
   - **Cookies and pastries:** each cookie type, a cinnamon roll, cannoli, eclair, cream puff, and a turnover in cherry and blueberry.
   - **Box:** an open white bakery box with 4, 6 and 12-count inserts.
   - Name meshes clearly, for example `cake_round_8in`, `border_shell_round_8in`, `rosette`. Keep every frostable surface in its own material named `frosting`.
4. **Records:**
   - `credits.csv`, as described above.
   - `README.txt`, listing anything you could not do and why.

### Optional extras (not required to launch this)

- **A handful of hero stills:** `stills/stop-0.webp` … `stop-5.webp` from the six reference cameras above, 2400 × 1500, Cycles-rendered. Good for a loading poster or sharing on social.
- **A tour image sequence:** `tour/frame_0001.webp` … `frame_0300.webp` at 1600 × 1000 (plus a portrait set at 900 × 1200 in `tour-portrait/`), using the animated `CAM_tour` described above. Only worth doing if you also want a fallback for devices too weak to run the live 3D scene.

### Quality bar

Every frame should pass for a photo of a real bakery on a sunny afternoon. If a product looks plastic, uniform or too clean, add imperfection: crumbs, slight smears on the glass, small variation between repeated items, and condensation on the inside of the fridge glass.
