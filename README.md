# Baby Blues Bakery website (Palatka, FL)

The site is in `site/` (Astro). Name, address, phone, hours and links are all in `site/src/config.ts`; the menu is in
`site/src/data/menu.js` and the stops of the tour in `site/src/data/tour.js`. The bakery agreed to a site in its name in December 2026. Set `PUBLIC_ORDER_ENDPOINT` to a form service
address and the order form sends by itself; until then it writes the order out for a phone call. Set `SITE_URL` to the final web address.

# Asset collection

Research date: **2026-12-20**. The bakery whose products are being matched is Baby Blues Bakery,
111 S 10th St, Palatka, FL 32177.

| File | What it is |
|---|---|
| `product-list.csv` | Step 1. Verified product list, with status `confirmed`, `mentioned` or `not found`, plus sources and dates |
| `assets.csv` | Steps 2–3. Every 3D model and image, in the requested columns, with licence and attribution read from each asset's own record |
| `licences/ATTRIBUTIONS.md` | Ready-to-paste credit lines for every asset in `assets.csv` |
| `reference-private/` | Steps 4–5. Private: bakery photo links and business/pitch notes. **Gitignored, because this repository is public** |

## Suggested folder structure
```
/3d-models/<category>/<item>/      e.g. 3d-models/pastry/cinnamon-rolls/glazed-cinnamon-rolls.glb
/images/<category>/<item>/         e.g. images/cookie/thumbprint-cookies/thumbprint-cookies-7712226646.jpg
/reference-private/                links only, never published (gitignored)
/licences/                         ATTRIBUTIONS.md, plus a saved copy of each asset page or licence as PDF/HTML
```
Categories: cupcake, cake, cheesecake, pie, pastry, savory, candy, cookie, doughnut, bread, general.
Keep each asset's original filename and record its source URL. Next to each downloaded file, save a screenshot or PDF of the
asset page as it was on the download day, as proof of the licence at that time.

## Summary

### 1. Your starting product list mostly could not be verified
Of the 13 starting items, only "cookies", "whole pies and cakes" and "custom cakes" have any support, and only as
reviews or Yelp categories. **Quiche, banana pudding cupcakes, strawberry-filled cupcakes, key lime cheesecake,
chocolate-ganache cake, chocolate PB cheesecake, cream puffs, fudge and muffins were found in no accessible source.**
The items that did turn up are:
- **On the DoorDash menu (`confirmed`):** cinnamon rolls ($4.75), cannoli ($5.25), cookies (3 for $5) and "pastries".
- **In reviews (`mentioned`):** banana pudding cookies, thumbprint cookies, pineapple coconut bread, lemon/blueberry pound cake, pies and cakes.

The starting list may have mixed in reviews of another bakery. Assets for the unverified items are still listed,
with status `not found`, in case the bakery confirms them.

### 2. Items with no accurate 3D model (a base model to edit is suggested in `assets.csv`)
| Item | Suggested base |
|---|---|
| Banana pudding cookies | plain cookie scan |
| Thumbprint cookies | assorted cookie scan |
| Pineapple coconut bread | banana-bread loaf scan |
| Banana pudding cupcakes | frosted cupcake scan |
| Strawberry-filled cupcakes | cupcake scan |
| Key lime cheesecake | key lime **pie** scan, or plain cheesecake scan |
| Chocolate PB cheesecake | plain cheesecake scan |
| Fudge | low-poly brownies only |
| Bakery counter / display case | only a cartoon/clay-style model allows commercial use |

### 3. Items with weak image coverage (fewer than 3 close matches)
| Item | Coverage |
|---|---|
| Banana pudding cookies | **none** |
| Chocolate PB cheesecake | **none** |
| Cream puffs | **none** |
| Pineapple coconut bread | banana-bread stand-ins only (score 2) |
| Strawberry-filled cupcakes | 1 generic cupcake |
| Banana pudding cupcakes | 1 banana-cupcake stand-in |
| Lemon/blueberry pound cake | plain pound cake only (score 3) |
| Chocolate cake with ganache | generic chocolate cakes (score 3) |
| Bakery counter, cake decorating (general shots) | 2 each |

Every confirmed DoorDash item (cinnamon rolls, cannoli, cookies, pastries) has 3 or more images and 3 models.

### 4. Total cost
**$0.** Every asset selected is free: CC0, public domain, or CC BY / CC BY-SA. Paid libraries (Adobe Stock, Shutterstock,
iStock, Fab, CGTrader, TurboSquid) and Unsplash, Pexels and Pixabay were **not checked**. This session's network blocked them,
or they refused automated access, so no prices are quoted.

### 5. Licence risks
1. **Attribution is mandatory** for every CC BY / BY-SA asset: 50 of the 52 3D rows, and most images. Add a credits page and paste
   lines from `licences/ATTRIBUTIONS.md`. If you modify an asset, say so in its credit line.
2. **ShareAlike (BY-SA).** If you adapt a BY-SA file (crop it, add text, retexture it), you must release the adaptation under BY-SA.
   That is harmless for a single photo, but keep it in mind before turning a BY-SA model into a branded asset.
   Prefer the CC0 or CC BY alternatives in the same item group where you can.
3. **Images were chosen from their Commons metadata, not visually checked.** Preview each one before use and reject any with
   logos, visible brand packaging, legible names piped on cakes, or identifiable people. CC licences don't cover personality
   or trademark rights.
4. **Possibly AI-generated:**
   - The two "Brian Trepanier" tiered and birthday cake models have AI-style descriptions; they are flagged, but their creation method is unverified.
   - The "Frosted Cupcake [RapidAssets]" model is made with an AI tool, so it was excluded.
   - Commons uploads by "Shixart1985" read as AI-written and show children, so they were excluded.
5. **"noai" tags** on some Sketchfab models are the author asking that the model not be used for AI training. They don't
   restrict use on a website.
6. **Facts with weaker sourcing.** Many business facts (DoorDash prices, reviews) come from the search engine's copy of pages
   that refused automated access, not from the live pages. Check prices and hours in a browser before publishing.
7. **Never put the bakery's own photos on the site.** They are in `reference-private/` for style matching and the pitch only.

### How licences were checked
- **Sketchfab:** licence, download flag and face count come from each model's API record (`/v3/models/<uid>`); GLB size and texture size come from the search API.
- **Poly Haven:** asset data comes from the API. The site-wide CC0 licence is stated at polyhaven.com/license.
- **Wikimedia Commons:** the `LicenseShortName`, `Artist`, dimensions and `Restrictions` fields come from each file's metadata.

Only CC0, public domain, CC BY and CC BY-SA were accepted. NC, ND and unclear licences were excluded automatically.

