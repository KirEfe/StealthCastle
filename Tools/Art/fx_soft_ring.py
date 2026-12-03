"""Мягкое кольцо для подсветки «здесь можно действовать» (FX_InteractGlint): светлое кольцо с мягкими краями
и лёгкой неровностью (мазок, не циркуль), внутри — слабое свечение. Белое на чёрном -> RGBA (альфа = яркость),
цвет задаёт частица. Запуск: python -I fx_soft_ring.py <out.png>"""
import math, sys
import numpy as np
from PIL import Image
S = 512
y, x = np.mgrid[0:S, 0:S].astype(np.float32)
c = (S - 1) / 2
dx, dy = (x - c) / (S / 2), (y - c) / (S / 2)
r = np.sqrt(dx * dx + dy * dy)
a = np.arctan2(dy, dx)
R = 0.78 * (1 + 0.012 * np.sin(a * 5 + 0.7) + 0.008 * np.sin(a * 11 + 2.1))   # неровный радиус
width = 0.115 * (1 + 0.35 * np.sin(a * 3 + 1.1))                                # мазок толще/тоньше
ring = np.exp(-((r - R) / width) ** 2)
inner = 0.22 * np.clip(1 - r / R, 0, 1) ** 1.5                                    # тёплая середина
v = np.clip(ring + inner, 0, 1) * np.clip((1 - r) / 0.06, 0, 1)                  # к краю текстуры — ноль
v8 = (v * 255).astype(np.uint8)
Image.fromarray(np.dstack([np.full_like(v8, 255)] * 3 + [v8])).save(sys.argv[1])
print("ok", sys.argv[1])
