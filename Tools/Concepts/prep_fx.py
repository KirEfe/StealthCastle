"""Эффекты из генератора картинок (свет на чёрном) → атласы с прозрачностью для частиц.

    python -I Tools/Concepts/prep_fx.py <папка_картинок> <папка_вывода>

fx_fire_flames.jpg   → FireFlames_4x4.png   — 16 языков пламени (алтарь, костёр, огненная искра)
fx_candle_flames.jpg → CandleFlames_2x2.png — 4 пламени свечи
fx_guide_motes.jpg   → GuideMotes_4x4.png   — искорки нити светлячка
fx_guide_thread.jpg  → GuideThread_Strip.png — нить светлячка: полоса, повтор по длине (LineRenderer, Tile)
Альфа = яркость (BLACK…WHITE, гамма), цвет «раскрашен обратно» (делится на альфу) — годится и для обычного
смешивания, и для сложения света (additive). У краёв кадра альфа гаснет — пламя не обрезается прямой.
"""
import os
import sys

import numpy as np
from PIL import Image

BLACK, WHITE = 12, 240
GAMMA = 0.9          # < 1 — мягкое свечение вокруг ярче
CELL_FADE = 0.05
THREAD_H = 256       # высота полосы нити, px
THREAD_W = 1024


def rgba_of(rgb):
    f = rgb.astype(np.float32)
    a = np.clip((f.max(2) - BLACK) / (WHITE - BLACK), 0, 1) ** GAMMA
    col = np.clip(f / np.maximum(a[..., None], 0.02), 0, 255)  # цвет без чёрной примеси
    return col, a


def fade(n):
    t = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * CELL_FADE), 0, 1)
    return t * t * (3 - 2 * t)


def atlas(src, dst, cols, rows, px):
    im = np.asarray(Image.open(src).convert('RGB'))
    s = min(im.shape[:2]); im = im[:s, :s]
    col, a = rgba_of(im)
    h, w = s // rows, s // cols
    for r in range(rows):
        for c in range(cols):
            a[r * h:(r + 1) * h, c * w:(c + 1) * w] *= fade(h)[:, None] * fade(w)[None, :]
    out = np.dstack([col, a * 255]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').resize((px, px), Image.LANCZOS).save(dst)
    return f'{os.path.basename(dst)}: {cols}×{rows}, {px}px, свечение {a.mean():.2f}'


def thread(src, dst):
    im = np.asarray(Image.open(src).convert('RGB'))
    col, a = rgba_of(im)
    rows = a.mean(1)
    lit = np.nonzero(rows > rows.max() * 0.08)[0]               # где нить
    c = (lit.min() + lit.max()) // 2
    half = max(int((lit.max() - lit.min()) * 0.75), 40)
    y0, y1 = max(0, c - half), min(im.shape[0], c + half)
    col, a = col[y0:y1], a[y0:y1]
    a *= fade(a.shape[0])[:, None]                               # сверху и снизу — в ноль
    # Шов по длине: края нити — гладкое смешивание со сдвинутой на полдлины копией
    w = a.shape[1]
    t = np.abs(np.linspace(-1, 1, w)); k = np.clip((t - 0.7) / 0.3, 0, 1); k = (k * k * (3 - 2 * k))[None, :]
    a = a * (1 - k) + np.roll(a, w // 2, 1) * k
    col = col * (1 - k[..., None]) + np.roll(col, w // 2, 1) * k[..., None]
    out = np.dstack([col, a * 255]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').resize((THREAD_W, THREAD_H), Image.LANCZOS).save(dst)
    ea, eb = a[:, 0].mean(), a[:, -1].mean()
    return f'{os.path.basename(dst)}: полоса y {y0}–{y1}, края {ea:.3f}/{eb:.3f}'


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    print(atlas(os.path.join(src, 'fx_fire_flames.jpg'), os.path.join(out, 'FireFlames_4x4.png'), 4, 4, 1024))
    print(atlas(os.path.join(src, 'fx_candle_flames.jpg'), os.path.join(out, 'CandleFlames_2x2.png'), 2, 2, 512))
    print(atlas(os.path.join(src, 'fx_guide_motes.jpg'), os.path.join(out, 'GuideMotes_4x4.png'), 4, 4, 512))
    print(thread(os.path.join(src, 'fx_guide_thread.jpg'), os.path.join(out, 'GuideThread_Strip.png')))
