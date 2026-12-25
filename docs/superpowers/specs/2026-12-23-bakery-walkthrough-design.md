# Bakery walkthrough: design

**Intent.** The homepage is a full-screen walk through a small-town bakery that looks like real life. It starts on the street, goes in at the door, and ends at the cake counter, where a visitor starts a custom cake order. It exists to bring in cake enquiries.

**Failure would be** anything that looks like a video game or a plastic model, or a picture sitting beside text.

## Approaches
| | Trade-off |
|---|---|
| **A. Blender-rendered walk (chosen by the client)** | Closest to real life and light on phones. Fixed path, long renders, scene changes need re-rendering. |
| B. Live 3D, free roam | Walk anywhere, quick to change. Looks like a game; heavy on phones. |

## What the visitor gets
The scene fills the screen. Only a small logo, a menu and an order button sit on top. Scrolling walks the path. At each stop, dragging looks around and items can be opened up close.

| Stop | What is there |
|---|---|
| 1 Street | Turquoise board front, cedar door frame, two windows, table and stools, morning sun |
| 2 Door | Opens; the walk goes through it |
| 3 Shop | Checkered floor, pale blue walls, chalkboard menus on shutters |
| 4 Lit black case | Flat glass, warm light, steel top. Pastries and cupcakes on the wire shelf, decorated cakes on trays below. Clear cookie case and loaves on top |
| 5 Steel counter | Clear case of croissants, danishes and cinnamon rolls with chalk tags. The order starts here |
| 6 Curved black case | Bagged loaves and boxed pound cakes. Lace, boxed pies, fudge and ivy on top |
| 7 Glass-door fridge | Boxed pies, dessert cups, cannoli, in line with the cases |
| Left wall | Dark wood and black metal shelf: bagged loaves, cake boxes |

All food is behind glass or wrapped, as in the reference photos. No photo shows the whole room, so the order of the cases is a best guess.

## How it is made
- One Blender scene built by scripts in `blender/walk/`, path-traced in Cycles.
- **Between stops:** frames rendered along the path, scrubbed by scroll.
- **At stops:** a 360° render to look around in, with hotspots on items.
- **Items up close:** their own high-detail renders.
- **Phones:** the same walk in a portrait crop at a lower size. **Reduced motion, or no video:** still pictures of each stop with ordinary links.
- Order choices use a normal form, so it works with a keyboard and a screen reader.

## Rules
- Reference photos stay private.
- Changed December 25, 2026: the site is now Baby Blues Bakery's own, with its agreement, so its name, sign, phone number and address appear. No invented opening hours, prices or reviews.
- Models and scans are free for commercial use, and credited.
- Food must show variation: torn edges, crumbs, uneven piping. No smooth stand-ins and no flat cut-outs.

## Order of work
1. Storefront still, for approval.
2. Interior, one stop at a time, each with a still.
3. Rough low-size moving preview, to settle the path and pace.
4. Speed test, then the final render, in a script that can stop and resume.
5. The website around it, tested on desktop and phone.

## The page around it (24 December 2026)
One page, three full-width parts, coloured from the shop itself (painted teal, dark counter, strawberry red).
1. **Walk**, opening on the clean storefront picture.
2. **Cake studio**: shape, icing, piping, top, writing, flavour and filling, or cupcakes. The picture is stacked from white parts rendered with the same Blender kit (`blender/walk/designer.py`), coloured in the browser. The choices become a plain sentence in the order request. Chalkboards inside the shop lead here.
3. **The case**: every item as one long counter of close-ups.

## My calls, open to change
Morning light; about 600 path frames; the current shop tour stays live until this replaces it.
