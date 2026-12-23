"""Draws the printed pieces: window poster, chalkboard, door decal. Invented brand only.
    python signs.py <assets folder> <serif.ttf> <script.ttf> <sans.ttf>"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

out, SERIF, SCRIPT, SANS = sys.argv[1], *sys.argv[2:5]
os.makedirs(out, exist_ok=True)
F = lambda p, s: ImageFont.truetype(p, s)
INK, BERRY, CREAM = (62, 38, 28), (176, 45, 86), (250, 243, 229)


def cake(d, x, y, s, c=INK, w=7):
    """Line drawing of a two-tier cake, centred on x with its board at y"""
    r = random.Random(3)
    for hw, top, bot in ((1.0, -0.75, 0.0), (0.62, -1.4, -0.75)):
        d.line([(x - hw * s, y + bot * s), (x - hw * s, y + top * s), (x + hw * s, y + top * s), (x + hw * s, y + bot * s)], fill=c, width=w, joint="curve")
        n = int(9 * hw) + 1
        for i in range(n):
            a = x - hw * s + 2 * hw * s * i / n; b = a + 2 * hw * s / n
            d.arc([a, y + top * s - s * 0.02, b, y + top * s + s * 0.28], 0, 180, fill=c, width=w - 2)
    d.line([(x - 1.35 * s, y), (x + 1.35 * s, y)], fill=c, width=w + 3)
    d.ellipse([x - 0.13 * s, y - 1.68 * s, x + 0.13 * s, y - 1.42 * s], fill=BERRY)
    d.arc([x - 0.02 * s, y - 1.95 * s, x + 0.3 * s, y - 1.55 * s], 180, 260, fill=c, width=w - 2)


def poster():
    W, H = 1600, 1200
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im); r = random.Random(8)
    placed = []
    for i in range(4000):  # doodle border: cookies, cupcakes and sprinkles, none touching
        side = r.choice("tblr"); t = r.random()
        x, y = {"t": (t * W, r.uniform(20, 150)), "b": (t * W, H - r.uniform(20, 150)), "l": (r.uniform(20, 170), t * H), "r": (W - r.uniform(20, 170), t * H)}[side]
        k, s, c = r.random(), r.uniform(26, 46), r.choice([(196, 158, 120), (214, 178, 140), (188, 140, 108)])
        s = 14 if k >= 0.7 else s
        if any(math.hypot(x - a, y - b) < s * 1.05 + q + 9 for a, b, q in placed) or not (s < x < W - s and s < y < H - s): continue
        placed.append((x, y, s * 1.05))
        if k < 0.4:
            d.ellipse([x - s, y - s, x + s, y + s], outline=c, width=4)
            for _ in range(6): a, q = r.random() * 6.28, r.random() * s * .7; d.ellipse([x + math.cos(a) * q - 4, y + math.sin(a) * q - 4, x + math.cos(a) * q + 4, y + math.sin(a) * q + 4], fill=c)
        elif k < 0.7:
            d.polygon([(x - s * .6, y), (x + s * .6, y), (x + s * .4, y + s), (x - s * .4, y + s)], outline=c, width=4); d.arc([x - s * .8, y - s, x + s * .8, y + s * .4], 180, 360, fill=c, width=4)
        else:
            a = r.random() * 3.14; d.line([x - math.cos(a) * 12, y - math.sin(a) * 12, x + math.cos(a) * 12, y + math.sin(a) * 12], fill=c, width=7)
    d.rounded_rectangle([215, 190, W - 215, H - 190], 60, fill=CREAM)
    cake(d, W / 2, 545, 130)
    d.text((W / 2, 700), "Palatka", font=F(SERIF, 200), fill=INK, anchor="mm")
    d.text((W / 2, 845), "CUSTOM CAKES", font=F(SANS, 78), fill=BERRY, anchor="mm")
    d.text((W / 2, 945), "made to order", font=F(SCRIPT, 88), fill=INK, anchor="mm")
    im.save(f"{out}/poster.png")


def chalk(name, rows):
    W, H = 900, 1400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = (240, 238, 230, 255); p = (244, 168, 190, 255); y = (247, 220, 140, 255)
    for t, yy, s, c in ((t, yy, s, dict(w=w, p=p, y=y)[c]) for t, yy, s, c in rows):
        d.text((W / 2, yy), t, font=F(SCRIPT, s), fill=c, anchor="mm")
    d.line([(170, 425), (730, 418)], fill=w, width=7); d.line([(200, 1090), (700, 1096)], fill=w, width=6)
    r = random.Random(4); px = im.load()  # chalk skips over the board's grain
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(1.2)); n = Image.effect_noise((W, H), 120).filter(ImageFilter.GaussianBlur(0.8))
    a = Image.composite(a, a.point(lambda v: int(v * 0.35)), n.point(lambda v: 255 if v > 112 else 0)); im.putalpha(a)
    im.save(f"{out}/{name}.png")


def card(name, lines, size, bg, fg):
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
    d.rounded_rectangle([18, 18, size[0] - 18, size[1] - 18], 26, outline=fg, width=8)
    for t, y, s, f in lines: d.text((size[0] / 2, y), t, font=F(f, s), fill=fg, anchor="mm")
    im.save(f"{out}/{name}.png")


poster()
chalk("chalk", (("Today's", 170, 150, "w"), ("Bakes", 310, 190, "p"), ("cream puffs", 540, 112, "w"), ("cinnamon rolls", 670, 112, "w"), ("key lime pie", 800, 112, "w"), ("custom cakes", 985, 130, "y"), ("come on in!", 1230, 120, "p")))
chalk("chalk_cakes", (("Cakes", 180, 190, "y"), ("made to order", 325, 110, "w"), ("birthdays", 530, 118, "w"), ("weddings", 665, 118, "p"), ("baby showers", 800, 112, "w"), ("just because", 955, 118, "y"), ("tell us your idea", 1230, 104, "w")))
chalk("chalk_pies", (("Pies", 180, 200, "p"), ("& breads", 325, 130, "w"), ("dutch apple", 530, 116, "w"), ("coconut cream", 665, 110, "w"), ("blueberry crumb", 800, 104, "w"), ("fresh loaves", 955, 124, "y"), ("ask for a slice", 1230, 112, "p")))
card("comein", [("Come in", 130, 150, SCRIPT), ("WE'RE OPEN", 270, 84, SANS)], (700, 380), (34, 30, 30), (246, 240, 228))
def tag(name, text):
    """Chalk lettering for the little scalloped boards"""
    im = Image.new("RGBA", (640, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im); L = text.split("|"); s = 190
    while max(d.textlength(t, font=F(SCRIPT, s)) for t in L) > 610 or (len(L) > 1 and s > 168): s -= 4
    for i, t in enumerate(L): d.text((320, 200 + (i - (len(L) - 1) / 2) * 150), t, font=F(SCRIPT, s), fill=(243, 240, 232, 255), anchor="mm")
    im.save(f"{out}/tag_{name}.png")


def white(name, text):
    """Printed card, black on white, as on the trays"""
    im = Image.new("RGB", (640, 300), (250, 249, 245)); d = ImageDraw.Draw(im); L = text.upper().split("|"); s = 100
    while max(d.textlength(t, font=F(SANS, s)) for t in L) > 570: s -= 3
    for i, t in enumerate(L): d.text((320, 150 + (i - (len(L) - 1) / 2) * s * 1.12), t, font=F(SANS, s), fill=(18, 18, 20), anchor="mm")
    im.save(f"{out}/white_{name}.png")


for n, t in dict(cakes="Custom|cakes", napoleon="Napoleon", cream_puff="Cream puffs", eclair="Eclair", cupcakes="Pecan|cupcakes", muffin="Strawberry|cupcakes", cannoli="Cannoli", square="Fudge|and bars", cookie0="Chocolate chip|cookies", cookie1="Oatmeal raisin|cookies", cookie2="Snickerdoodle|cookies", cookie3="Peanut butter|cookies", cookie4="Raspberry|thumbprints", pie0="Chocolate|drizzle pie", pie1="Coconut|cream pie", pie2="Blueberry|crumb pie", pie3="Apple|crumb pie", pie4="Cherry pie", pie5="Key lime pie", loaf0="White bread", loaf1="Dark rye|bread", loaf2="Honey wheat|bread", pound0="Lemon blueberry|pound cake", pound1="Cinnamon|bread", pound2="Orange cranberry|pound cake").items(): white(n, t)


def lace():
    """Crocheted runner: scalloped edge, mesh and flower medallions"""
    W, H = 2400, 700; im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); r = 50
    for x in range(r, W, r * 2): d.ellipse((x - r, 0, x + r, 2 * r), fill=255); d.ellipse((x - r, H - 2 * r, x + r, H), fill=255); [d.ellipse((x - 12 + q, yy - 12, x + 12 + q, yy + 12), fill=0) for q in (-24, 24, 0) for yy in ((r - (22 if q == 0 else 2)), H - r + (22 if q == 0 else 2))]
    d.rectangle((0, r, W, H - r), fill=255)
    for x in range(14, W, 26):
        for y in range(r + 24, H - r - 10, 26): d.rectangle((x - 9, y - 9, x + 9, y + 9), fill=0)
    for i, x in enumerate(range(150, W, 300)):
        y = H // 2; d.ellipse((x - 118, y - 118, x + 118, y + 118), fill=255)
        for k in range(12): a = math.tau * k / 12; d.ellipse((x + 84 * math.cos(a) - 15, y + 84 * math.sin(a) - 15, x + 84 * math.cos(a) + 15, y + 84 * math.sin(a) + 15), fill=0)
        for k in range(8): a = math.tau * k / 8; d.ellipse((x + 44 * math.cos(a) - 11, y + 44 * math.sin(a) - 11, x + 44 * math.cos(a) + 11, y + 44 * math.sin(a) + 11), fill=0)
    o = Image.new("RGBA", (W, H), (246, 243, 235, 255)); o.putalpha(im); o.save(f"{out}/lace.png")


lace(); card("love", (("Baked with", 175, 130, SERIF), ("love", 330, 170, SCRIPT)), (1100, 480), (247, 236, 212), (196, 72, 98))
card("welcome", (("Welcome", 200, 150, SCRIPT), ("please order", 390, 74, SERIF), ("your cake here", 490, 74, SERIF)), (700, 640), (28, 30, 29), (240, 237, 228))


def tag_dark(name, text):
    im = Image.new("RGBA", (640, 400), (0, 0, 0, 0)); ImageDraw.Draw(im).text((320, 200), text, font=F(SERIF, 190), fill=INK + (255,), anchor="mm"); im.save(f"{out}/tag_{name}.png")


tag_dark("pies", "Pies")
for n, t in dict(cream_puff="Cream|puffs", napoleon="Napoleons", eclair="Eclairs", cannoli="Cannoli", cinnamon_roll="Cinnamon|rolls", danish="Fruit|danishes", square="Fudge &|bars", croissant="Croissants", muffin="Strawberry|cupcakes", cookie0="Chocolate|chip", cookie1="Oatmeal|raisin", cookie2="Snicker-|doodle", cookie3="Peanut|butter", cookie4="Raspberry|thumbprint", loaf0="White|bread", loaf1="Dark rye", loaf2="Honey|oat").items(): tag(n, t)
card("pull", [("PULL", 75, 84, SANS)], (300, 150), (246, 244, 238), (30, 30, 30))
card("order", [("Custom cakes", 150, 96, SCRIPT), ("BIRTHDAYS", 300, 50, SANS), ("WEDDINGS", 380, 50, SANS), ("CUPCAKES", 460, 50, SANS), ("PIES", 540, 50, SANS), ("Ask inside", 690, 92, SCRIPT)], (560, 820), (243, 196, 208), (96, 32, 54))
