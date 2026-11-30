"""Туман из генератора картинок (белое на чёрном) → текстуры с прозрачностью для частиц FogParticle3D.

    python -I Tools/Concepts/prep_fog.py <папка_картинок> <папка_вывода>

fog_wisps.jpg   → FogPuffs_2x2.png   — 4 клочка в атласе 2×2 (частица берёт случайный кадр)
fog_ribbons.jpg → FogRibbons_1x4.png — 4 вытянутые полосы, атлас 1 столбец × 4 строки
fog_mist_tile.jpg → FogMist_Tile.png — бесшовный слой (сшивка как у земли)
Шейдер берёт только альфу: цвет — белый, альфа = яркость (чёрный уровень и гамма — ниже), у краёв кадра альфа гаснет,
чтобы клочок не обрезался прямой линией.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from prep_nature_2d import make_tile  # noqa: E402

BLACK, WHITE = 14, 235     # яркость фона и плотного тумана (0…255)
GAMMA = 1.15               # >1 — края клочка прозрачнее, середина плотнее
CELL_FADE = 0.06           # доля кадра у края, где альфа уходит в ноль
OUT_PX = 1024


def alpha_of(rgb):
    lum = rgb.astype(np.float32).mean(2)
    return np.clip((lum - BLACK) / (WHITE - BLACK), 0, 1) ** GAMMA


def edge_fade(h, w):
    def f(n):
        t = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * CELL_FADE)
        t = np.clip(t, 0, 1)
        return t * t * (3 - 2 * t)
    return f(h)[:, None] * f(w)[None, :]


def atlas(src, dst, cols, rows):
    im = np.asarray(Image.open(src).convert('RGB'))
    h, w = im.shape[0] // rows, im.shape[1] // cols
    a = np.zeros(im.shape[:2], np.float32)
    for r in range(rows):
        for c in range(cols):
            cell = im[r * h:(r + 1) * h, c * w:(c + 1) * w]
            a[r * h:(r + 1) * h, c * w:(c + 1) * w] = alpha_of(cell) * edge_fade(h, w)
    out = np.dstack([np.full(a.shape + (3,), 255, np.uint8), (a * 255).astype(np.uint8)])
    Image.fromarray(out, 'RGBA').resize((OUT_PX, OUT_PX), Image.LANCZOS).save(dst)
    return f'{os.path.basename(dst)}: {cols}×{rows}, средняя плотность {a.mean():.2f}'


def mist(src, dst):
    tmp = dst + '.seam.jpg'
    log = make_tile(src, tmp)
    a = alpha_of(np.asarray(Image.open(tmp).convert('RGB')))
    os.remove(tmp)
    out = np.dstack([np.full(a.shape + (3,), 255, np.uint8), (a * 255).astype(np.uint8)])
    Image.fromarray(out, 'RGBA').resize((OUT_PX, OUT_PX), Image.LANCZOS).save(dst)
    return f'{os.path.basename(dst)}: {log.split(": ", 1)[1]}, плотность {a.mean():.2f}'


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    print(atlas(os.path.join(src, 'fog_wisps.jpg'), os.path.join(out, 'FogPuffs_2x2.png'), 2, 2))
    print(atlas(os.path.join(src, 'fog_ribbons.jpg'), os.path.join(out, 'FogRibbons_1x4.png'), 1, 4))
    print(mist(os.path.join(src, 'fog_mist_tile.jpg'), os.path.join(out, 'FogMist_Tile.png')))
