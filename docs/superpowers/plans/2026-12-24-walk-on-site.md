# Putting the bakery walk on the site

## Ready
Everything the walk loads is in `site/public/walk/` (about 37 MB; a visitor only downloads the parts they walk through).

| Folder | What |
|---|---|
| `p/` | 8 look-around pictures, each with a smaller `-s` copy for phones |
| `m/` | 7 walking videos, each with a reversed `-r` copy |
| `c/` | 36 item close-ups, already brightened |
| `s/` | 7 sounds, made by `blender/walk/sounds.py` |
| `tour.json` | Standing points and clickable boxes |
| `poster.webp`, `poster-phone.webp` | Still storefront, shown at once while the walk loads |

`site/public/og/default.png` is the link preview picture the layout already asked for.
Working page to port: `blender/walk/preview/index.html`. The walk is not linked from any page yet.

## To do
1. Add a full-screen `Walk.astro` to the homepage with the poster as its first paint, loading files from `/walk/`.
2. Use the site's own fonts, brand, phone and order link from `src/config.ts`. Keep header links, footer and disclaimer below the walk.
3. Remove `Hero.astro`, `ShopTour.astro`, their scripts and `public/shop/` once nothing uses them, plus `three` if unused.
4. Add long-lived caching for `/walk/`.
5. Test on desktop and phone sizes, reduced motion, keyboard and no JavaScript. Show screenshots before it goes live.

## Open
- Cloudflare builds fail on nearly every push, although `npm run build` works in `site/`. One build passed (760bc9c). The reason is only in the Cloudflare log. `wrangler.jsonc` names the Worker `palatka-custom-cakes`; the project is called something else.
- Phone number for the site.
- Where order requests are sent.
