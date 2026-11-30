"""Лист сравнения: концепт (обрезан по предмету) + рендеры из Blender в ряд.

    python -I Tools/Blender/furniture/compare.py <concept.jpg> <out.jpg> <render0.png> [<render1.png> ...]
"""
import sys

import numpy as np
from PIL import Image

H = 1000


def crop_object(im, white=235, pad=30):
    a = np.asarray(im.convert('L'))
    ys, xs = np.nonzero(a < white)
    if len(xs) == 0:
        return im
    return im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, im.width), min(ys.max() + pad, im.height)))


def fit(im):
    im = im.convert('RGB')
    im.thumbnail((int(H * 0.9), H))
    return im


if __name__ == '__main__':
    concept, out, renders = sys.argv[1], sys.argv[2], sys.argv[3:]
    tiles = [fit(crop_object(Image.open(concept)))] + [fit(crop_object(Image.open(r), white=200)) for r in renders]
    sheet = Image.new('RGB', (sum(t.width for t in tiles) + 20 * len(tiles), H), 'white')
    x = 0
    for t in tiles:
        sheet.paste(t, (x, (H - t.height) // 2))
        x += t.width + 20
    sheet.save(out, quality=85)
    print(out)
