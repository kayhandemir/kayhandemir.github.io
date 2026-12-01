"""Gathers the ZigZag Mix and Color Blocks press kit sources into PressKit/_sources/<game>/.

Inputs: the Google Play listing images (downloaded at original size into PressKit/_play/<game>/NN.bin,
00 = icon), the trailers downloaded from YouTube Studio (PressKit/_sources/<game>/trailer.mp4) and the
Color Blocks art in D:/GitHubProjeler/TetrisKlasor. Writes the generated covers and sections.json.
"""
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

KIT = Path(r"D:/GitHubProjeler/BumperBrawl/Builds/PressKit")
PLAY = KIT / "_play"
SRC = KIT / "_sources"
FONT = r"C:/Windows/Fonts/seguibl.ttf"   # Segoe UI Black
FONT2 = r"C:/Windows/Fonts/segoeuib.ttf"  # Segoe UI Bold


def font(path, size):
    return ImageFont.truetype(path, size)


def shadow_text(img, xy, text, fnt, fill, anchor="la", blur=10, offset=(0, 6)):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((xy[0] + offset[0], xy[1] + offset[1]), text, font=fnt, fill=(0, 0, 0, 170),
                               anchor=anchor)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=fill, anchor=anchor)


def rounded(im, radius):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *im.size), radius, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def gradient(size, top, bottom):
    w, h = size
    g = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / (h - 1)
        g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    return g.resize(size)


def save_rgb(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path, optimize=True)


def zigzag():
    play, out = PLAY / "zigzag-mix", SRC / "zigzag-mix"
    icon = Image.open(play / "00.bin").convert("RGBA")
    save_rgb(icon, out / "img/icon_512.png")

    # Landscape cover: sky gradient, a zigzag path drawn as stepped blocks, the icon and the title.
    W, H = 1920, 1080
    im = gradient((W, H), (40, 150, 255), (150, 215, 255))
    d = ImageDraw.Draw(im)
    # A zigzag path of isometric tiles running up from the bottom right, drawn far to near.
    s = 56
    x, y, tiles = 1600, 1110, []
    for run, dx in ((4, 1), (3, -1), (4, 1), (3, -1), (4, 1), (3, -1)):
        for _ in range(run):
            tiles.append((x, y))
            x, y = x + dx * s, y - s // 2
    for cx, cy in reversed(tiles):
        d.polygon([(cx, cy - s // 2), (cx + s, cy), (cx, cy + s // 2), (cx - s, cy)], fill=(214, 196, 92))
        d.polygon([(cx - s, cy), (cx, cy + s // 2), (cx, cy + s // 2 + 2 * s), (cx - s, cy + 2 * s)],
                  fill=(160, 140, 52))
        d.polygon([(cx + s, cy), (cx, cy + s // 2), (cx, cy + s // 2 + 2 * s), (cx + s, cy + 2 * s)],
                  fill=(124, 106, 36))
    art = rounded(icon.resize((440, 440), Image.LANCZOS), 70)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((150, 330, 590, 770), 70, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), (0, 12))
    im.alpha_composite(art, (150, 320))
    shadow_text(im, (650, 470), "ZigZag Mix", font(FONT, 150), (255, 255, 255), anchor="ls")
    shadow_text(im, (656, 560), "Tap. Turn. Don't fall.", font(FONT2, 64), (255, 240, 120), anchor="ls", blur=6)
    shadow_text(im, (656, 640), "Free on Google Play", font(FONT2, 44), (235, 245, 255), anchor="ls", blur=6)
    save_rgb(im, out / "img/cover_landscape_1920x1080.png")

    (out / "img/screenshots").mkdir(parents=True, exist_ok=True)
    for i in range(1, 9):
        shutil.copy2(play / f"{i:02d}.bin", out / f"img/screenshots/screenshot_{i:02d}.jpg")
    shutil.copy2(play / "09.bin", out / "img/promo_1080x607.jpg")
    shutil.copy2(play / "10.bin", out / "img/promo_1088x612.jpg")
    labels = ["Main menu", "Settings", "Difficulty", "Cloud save", "Game over", "Running at night",
              "Characters", "On the path"]
    sections = [
        ["Key art and covers", [
            ["img/cover_landscape_1920x1080.png", "img/cover_landscape_1920x1080.png", "Cover, landscape"],
            ["img/promo_1088x612.jpg", "img/promo_1088x612.jpg", "Promo art"],
            ["img/promo_1080x607.jpg", "img/promo_1080x607.jpg", "Promo art 2"],
        ]],
        ["Screenshots", [[f"img/screenshots/screenshot_{i:02d}.jpg", f"img/screenshots/screenshot_{i:02d}.jpg",
                          labels[i - 1]] for i in range(1, 9)]],
        ["Logo and icon", [["img/icon_512.png", "img/icon_512.png", "App icon"]]],
    ]
    (out / "sections.json").write_text(json.dumps(sections, indent=1), encoding="utf-8")


def color_blocks():
    play, out = PLAY / "color-blocks", SRC / "color-blocks"
    art_dir = Path(r"D:/GitHubProjeler/TetrisKlasor/TetrisEkranAlintisi")
    icon = Image.open(play / "00.bin").convert("RGBA")
    save_rgb(icon, out / "img/icon_512.png")
    art = Image.open(art_dir / "Tetris.png").convert("RGBA")
    save_rgb(art, out / "img/key_art_2048x2048.png")

    # Landscape cover: the key art cropped to 16:9 with a dark band and the title.
    W, H = 1920, 1080
    crop = art.crop((0, 448, 2048, 448 + 1152)).resize((W, H), Image.LANCZOS)
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for x in range(W):
        a = max(0, 215 - int(x * 0.22))
        bd.line([(x, 0), (x, H)], fill=(8, 10, 16, a))
    crop.alpha_composite(band)
    shadow_text(crop, (110, 520), "COLOR", font(FONT, 190), (255, 255, 255), anchor="ls")
    shadow_text(crop, (110, 700), "BLOCKS", font(FONT, 190), (255, 200, 60), anchor="ls")
    shadow_text(crop, (118, 800), "The classic brick game, offline", font(FONT2, 56), (230, 236, 245), anchor="ls",
                blur=6)
    save_rgb(crop, out / "img/cover_landscape_1920x1080.png")

    (out / "img/screenshots").mkdir(parents=True, exist_ok=True)
    for i in range(1, 4):
        shutil.copy2(play / f"{i:02d}.bin", out / f"img/screenshots/screenshot_{i:02d}.jpg")
    labels = ["Ready to play", "Clearing lines", "Saved game"]
    sections = [
        ["Key art and covers", [
            ["img/key_art_2048x2048.png", "img/key_art_2048x2048.png", "Key art"],
            ["img/cover_landscape_1920x1080.png", "img/cover_landscape_1920x1080.png", "Cover, landscape"],
        ]],
        ["Screenshots", [[f"img/screenshots/screenshot_{i:02d}.jpg", f"img/screenshots/screenshot_{i:02d}.jpg",
                          labels[i - 1]] for i in range(1, 4)]],
        ["Logo and icon", [["img/icon_512.png", "img/icon_512.png", "App icon"]]],
    ]
    (out / "sections.json").write_text(json.dumps(sections, indent=1), encoding="utf-8")


if __name__ == "__main__":
    zigzag()
    color_blocks()
