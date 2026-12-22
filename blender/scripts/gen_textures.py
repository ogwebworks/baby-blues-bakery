# Run with system python (needs Pillow). Generates baked image textures that bpy_room.py
# loads as image textures - things easier to do as 2D raster art than procedural shaders,
# namely the hand-lettered chalkboard menu board.
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "textures")
os.makedirs(OUT, exist_ok=True)

# SHOP_FONT (a .ttf path) replaces the Windows handwriting fonts; the website bake uses Caveat Bold
FONT_DIR = r"C:\Windows\Fonts"
SCRIPT_BOLD = os.path.join(FONT_DIR, "segoescb.ttf")
SCRIPT_REG = os.path.join(FONT_DIR, "segoesc.ttf")
if os.environ.get("SHOP_FONT"):
    SCRIPT_BOLD = SCRIPT_REG = os.environ["SHOP_FONT"]
SCALE = 1.38 if os.environ.get("SHOP_FONT") else 1.0  # Caveat draws smaller at the same point size


def chalk_speckle(img, amount=10):
    px = img.load()
    w, h = img.size
    rnd = random.Random(7)
    for _ in range(int(w * h * amount / 10000)):
        x, y = rnd.randrange(w), rnd.randrange(h)
        r, g, b, a = px[x, y]
        if a < 40:
            v = rnd.randint(40, 110)
            px[x, y] = (v, v, v, rnd.randint(15, 45))
    return img


def draw_jittered_text(draw, pos, text, font, fill, seed, jitter=2, spacing=0):
    rnd = random.Random(seed)
    x, y = pos
    for ch in text:
        dy = rnd.randint(-jitter, jitter)
        draw.text((x, y + dy), ch, font=font, fill=fill)
        w = draw.textlength(ch, font=font) + spacing
        x += w


def make_menu_board():
    W, H = 1536, 1020  # same shape as the board, so the lettering is not stretched
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # chalkboard panel with a soft vignette, slightly uneven slate-green
    board = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    bd = ImageDraw.Draw(board)
    base = (42, 58, 48, 255)
    bd.rectangle([0, 0, W, H], fill=base)
    noise = Image.effect_noise((W, H), 18).convert("L")
    board = Image.composite(Image.new("RGBA", (W, H), (58, 76, 64, 255)), board,
                             noise.point(lambda v: max(0, v - 210) * 12))
    img.alpha_composite(board)
    draw = ImageDraw.Draw(img)

    title_font = ImageFont.truetype(SCRIPT_BOLD, int(124 * SCALE))
    cat_font = ImageFont.truetype(SCRIPT_REG, int(70 * SCALE))
    cream = (250, 248, 240, 255)
    chalk_dim = (235, 232, 222, 235)

    title = "Made to order"
    tw = draw.textlength(title, font=title_font)
    draw_jittered_text(draw, ((W - tw) / 2, 70), title, title_font, cream, seed=1, jitter=3)
    uy = 262
    draw.line([(W / 2 - tw / 2 - 10, uy), (W / 2 + tw / 2 + 10, uy)], fill=chalk_dim, width=4)

    categories = ["Birthday cakes", "Wedding tiers", "Sheet cakes", "Smash cakes",
                  "Cupcakes", "Cheesecakes", "Cookies", "Pastries"]
    col_x = [W * 0.09, W * 0.54]
    start_y = 345
    row_h = 145
    for i, cat in enumerate(categories):
        col = i // 4
        row = i % 4
        x = col_x[col]
        y = start_y + row * row_h
        draw_jittered_text(draw, (x + 26, y), "- ", cat_font, chalk_dim, seed=100 + i, jitter=1)
        draw_jittered_text(draw, (x + 26 + draw.textlength("- ", font=cat_font), y), cat, cat_font,
                            chalk_dim, seed=200 + i, jitter=2)

    chalk_speckle(img, amount=14)
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    img.save(os.path.join(OUT, "menu_board.png"))
    print("wrote", os.path.join(OUT, "menu_board.png"))


def make_order_sign():
    W, H = 512, 256
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    board = Image.new("RGBA", (W, H), (250, 247, 238, 255))
    img.alpha_composite(board)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(SCRIPT_BOLD, int(58 * SCALE))
    text = "Custom Cakes"
    tw = draw.textlength(text, font=font)
    draw_jittered_text(draw, ((W - tw) / 2, 82 if SCALE == 1 else 72), text, font, (60, 40, 35, 255), seed=3, jitter=2)
    img.save(os.path.join(OUT, "order_sign.png"))
    print("wrote", os.path.join(OUT, "order_sign.png"))


if __name__ == "__main__":
    make_menu_board()
    make_order_sign()
