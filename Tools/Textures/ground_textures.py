"""Тайлящиеся стилизованные текстуры земли для мира (Unity Terrain, слои WorldGround3D).

Запуск:  python -I Tools/Textures/ground_textures.py
Пишет:   Assets/Art/Generated/Textures/Ground/T_Ground_{Meadow,Forest,Dirt,Yard}.png (512×512)

Стиль — под Quaternius: мягкие пятна цвета без фотодеталей, редкие мазки-травинки, листья, камешки.
Света в текстурах нет (ни бликов, ни теней) — освещение даёт цикл дня и ночи.
Всё периодично по краям (шум с заворотом, мазки рисуются с переносом), поэтому плитка не видна по швам.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

SIZE = 512
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Assets", "Art", "Generated", "Textures", "Ground")


def periodic_noise(rng, cells, size=SIZE):
    """Сглаженный шум значений с заворотом: сетка cells×cells, косинусная интерполяция"""
    grid = rng.random((cells, cells))
    coords = np.arange(size) * cells / size
    i0 = np.floor(coords).astype(int)
    t = coords - i0
    t = (1 - np.cos(t * np.pi)) * 0.5
    i1 = (i0 + 1) % cells
    i0 %= cells
    a = grid[np.ix_(i0, i0)]
    b = grid[np.ix_(i0, i1)]
    c = grid[np.ix_(i1, i0)]
    d = grid[np.ix_(i1, i1)]
    ty = t[:, None]
    tx = t[None, :]
    top = a * (1 - tx) + b * tx
    bottom = c * (1 - tx) + d * tx
    return top * (1 - ty) + bottom * ty


def fbm(rng, octaves=(4, 8, 16, 32), weights=(0.5, 0.25, 0.15, 0.1)):
    n = sum(w * periodic_noise(rng, o) for o, w in zip(octaves, weights))
    return (n - n.min()) / (n.max() - n.min() + 1e-9)


def blend(colors, t):
    """Градиент по нескольким цветам, t 0..1 → RGB float"""
    colors = np.array(colors, dtype=float) / 255.0
    seg = len(colors) - 1
    x = np.clip(t, 0, 1) * seg
    i = np.minimum(x.astype(int), seg - 1)
    f = (x - i)[..., None]
    return colors[i] * (1 - f) + colors[i + 1] * f


def base(rng, colors, contrast=1.0):
    n = fbm(rng)
    n = 0.5 + (n - 0.5) * contrast
    return blend(colors, n)


def to_image(rgb):
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB")


def wrapped(draw_fn, img, rng, count):
    """Рисовать мелочь с переносом через края (бесшовно)"""
    draw = ImageDraw.Draw(img)
    for _ in range(count):
        x, y = rng.random() * SIZE, rng.random() * SIZE
        params = draw_fn(rng)
        for dx in (-SIZE, 0, SIZE):
            for dy in (-SIZE, 0, SIZE):
                params["paint"](draw, x + dx, y + dy)


def stroke(color_choices, length=(6, 14), width=2, angle_spread=0.6):
    """Мазок-травинка: короткая линия, почти вертикальная (вид сверху — пучок)"""
    def make(rng):
        color = color_choices[rng.integers(len(color_choices))]
        ln = rng.uniform(*length)
        ang = -np.pi / 2 + rng.uniform(-angle_spread, angle_spread) + (np.pi if rng.random() < 0.5 else 0)
        dx, dy = np.cos(ang) * ln, np.sin(ang) * ln

        def paint(draw, x, y):
            draw.line([(x, y), (x + dx, y + dy)], fill=color, width=width)
        return {"paint": paint}
    return make


def blob(color_choices, radius=(2, 5), squash=(0.5, 1.0)):
    """Пятно-эллипс: лист, камешек"""
    def make(rng):
        color = color_choices[rng.integers(len(color_choices))]
        rx = rng.uniform(*radius)
        ry = rx * rng.uniform(*squash)

        def paint(draw, x, y):
            draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=color)
        return {"paint": paint}
    return make


def pebble(rng_colors, radius=(2.5, 5.5)):
    """Камешек: тёмный низ + светлая шапка (читается как объём без запечённого света сбоку)"""
    def make(rng):
        dark, light = rng_colors[rng.integers(len(rng_colors))]
        r = rng.uniform(*radius)
        sq = rng.uniform(0.6, 0.9)

        def paint(draw, x, y):
            draw.ellipse([x - r, y - r * sq, x + r, y + r * sq], fill=dark)
            draw.ellipse([x - r * 0.75, y - r * sq * 0.85, x + r * 0.7, y + r * sq * 0.45], fill=light)
        return {"paint": paint}
    return make


def soften(img, rng, strength=0.35):
    """Подмешать крупный шум яркости поверх мелочи — мазки не выглядят наклейками"""
    arr = np.asarray(img).astype(float) / 255.0
    n = fbm(rng, octaves=(2, 4, 8), weights=(0.5, 0.3, 0.2))
    arr *= (1 - strength * 0.5) + strength * n[..., None]
    return to_image(arr)


def meadow(rng):
    img = to_image(base(rng, [(78, 104, 52), (92, 122, 60), (108, 138, 66), (122, 146, 70)]))
    wrapped(stroke([(70, 98, 46), (84, 112, 52), (128, 156, 76), (140, 166, 84)]), img, rng, 1400)
    wrapped(blob([(150, 160, 78), (96, 120, 56)], radius=(2, 4)), img, rng, 120)
    return soften(img, rng)


def yard(rng):
    img = to_image(base(rng, [(98, 128, 64), (112, 142, 70), (126, 154, 76)], contrast=0.7))
    wrapped(stroke([(92, 122, 60), (134, 162, 80), (146, 172, 88)], length=(4, 9)), img, rng, 1600)
    return soften(img, rng, 0.2)


def forest(rng):
    img = to_image(base(rng, [(44, 54, 32), (58, 66, 36), (72, 70, 42), (64, 80, 44)]))
    wrapped(blob([(92, 66, 38), (110, 78, 42), (124, 94, 48), (78, 58, 34), (138, 104, 52)], radius=(3, 6), squash=(0.35, 0.7)), img, rng, 900)
    wrapped(stroke([(56, 76, 40), (70, 92, 46)], length=(5, 10)), img, rng, 500)
    wrapped(blob([(52, 80, 42), (60, 92, 46)], radius=(6, 12), squash=(0.6, 1.0)), img, rng, 70)  # Мох
    return soften(img, rng, 0.4)


def dirt(rng):
    img = to_image(base(rng, [(104, 84, 60), (120, 98, 70), (134, 112, 80), (126, 108, 82)]))
    wrapped(blob([(96, 78, 56), (142, 120, 88)], radius=(2, 4)), img, rng, 500)
    wrapped(pebble([((92, 88, 82), (150, 146, 138)), ((86, 78, 66), (138, 128, 110))]), img, rng, 160)
    return soften(img, rng, 0.3)


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(20261118)
    for name, fn in (("Meadow", meadow), ("Yard", yard), ("Forest", forest), ("Dirt", dirt)):
        path = os.path.join(OUT, f"T_Ground_{name}.png")
        fn(rng).save(path)
        print("wrote", os.path.normpath(path))


if __name__ == "__main__":
    sys.exit(main())
