"""Лист сверки: концепт | снимок из Unity (новая модель слева, старая Hunyuan справа), по строке на предмет.

    python -I Tools/Blender/furniture/sheet_unity.py <out.jpg> <Имя>=<папка_концепта> [...] [--shot close|game]
Снимки — ArtSource/Generated/Props/_furniture_<Имя>_<shot>.png (FurnitureProps3D.Preview).
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import crop_object  # noqa: E402

ROOT = "C:/Unity_Projects/StealthCastle/ArtSource/Generated"
H = 360


def concept_path(folder):
    for p in (f"{ROOT}/Props/{folder}/concept.jpg", f"{ROOT}/{folder}/concept.jpg"):
        if os.path.exists(p):
            return p
    return None


def tile(im, h=H):
    im = im.convert('RGB')
    im.thumbnail((int(h * 1.6), h))
    return im


if __name__ == '__main__':
    args = [a for a in sys.argv[1:]]
    shot = "close"
    if "--shot" in args:
        i = args.index("--shot")
        shot = args[i + 1]
        del args[i:i + 2]
    out, items = args[0], args[1:]
    rows = []
    for it in items:
        name, folder = it.split("=")
        cp = concept_path(folder)
        c = tile(crop_object(Image.open(cp))) if cp else Image.new('RGB', (H, H), 'white')
        u = tile(Image.open(f"{ROOT}/Props/_furniture_{name}_{shot}.png"), H)
        rows.append((name, c, u))
    W = max(r[1].width for r in rows) + max(r[2].width for r in rows) + 60
    sheet = Image.new('RGB', (W, (H + 10) * len(rows)), 'white')
    d = ImageDraw.Draw(sheet)
    cw = max(r[1].width for r in rows)
    for k, (name, c, u) in enumerate(rows):
        y = k * (H + 10)
        sheet.paste(c, (0, y))
        sheet.paste(u, (cw + 40, y))
        d.text((4, y + 4), name, fill=(200, 0, 0))
    sheet.save(out, quality=85)
    print(out)
