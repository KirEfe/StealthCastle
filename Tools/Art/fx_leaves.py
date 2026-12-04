"""Атлас листьев 4x4 для кружения Лешего (FX_LoopWhirl, 02 В2): дуб, берёза, осина, клён — гуашью:
плоская заливка, темнее к краю, тёмная жилка, светлый мазок-блик. Цвет — в текстуре (осень и тусклая зелень),
частица только чуть тонирует. Запуск: python -I fx_leaves.py <out.png>"""
import math
import sys

import numpy as np
from PIL import Image

CELL, N = 128, 4
COLORS = [  # приглушённая палитра 06_ART: мох, охра, ржавчина, сухой
    (0.42, 0.47, 0.22), (0.55, 0.52, 0.22), (0.72, 0.54, 0.22), (0.66, 0.36, 0.17),
    (0.50, 0.36, 0.22), (0.38, 0.40, 0.20), (0.76, 0.60, 0.28), (0.58, 0.30, 0.16),
]


def width(kind, u):
    """Полуширина листа на доле длины u (0 — черешок, 1 — кончик)"""
    base = np.maximum(np.sin(np.clip(u, 0, 1) * math.pi), 0) ** 0.8
    if kind == 0:   # дуб: лопасти
        return 0.42 * base * (0.72 + 0.28 * np.abs(np.sin(u * math.pi * 4.5)))
    if kind == 1:   # берёза: яйцо с острым кончиком, мелкие зубчики
        return 0.40 * np.sin(np.clip(u, 0, 1) ** 0.75 * math.pi) * (1 + 0.04 * np.sin(u * 60))
    if kind == 2:   # осина: почти круглый
        return 0.62 * np.maximum(np.sin(np.clip(u, 0, 1) ** 0.85 * math.pi), 0) ** 0.6
    return 0.32 * base   # узкий (ива, сухой скрученный)


def leaf(kind, color, angle, seed):
    rnd = np.random.default_rng(seed)
    y, x = np.mgrid[0:CELL, 0:CELL].astype(np.float32)
    px, py = (x - CELL / 2) / (CELL * 0.42), (y - CELL / 2) / (CELL * 0.42)
    ca, sa = math.cos(angle), math.sin(angle)
    u = (px * ca + py * sa) * 0.5 + 0.5          # вдоль листа 0..1
    v = -px * sa + py * ca                        # поперёк
    v = v - 0.05 * np.sin(u * math.pi) * rnd.uniform(-1, 1)   # лёгкий изгиб
    w = width(kind, u)
    inside = (u > 0) & (u < 1) & (np.abs(v) < w)
    d = np.where(inside, (w - np.abs(v)) / np.maximum(w, 1e-3), 0)   # 0 у края, 1 на жилке
    a = np.clip((w - np.abs(v)) * CELL * 0.42 / 1.2, 0, 1) * ((u > 0) & (u < 1))
    col = np.array(color, np.float32)
    shade = 0.62 + 0.38 * np.clip(d * 3.0, 0, 1)              # темнее к краю
    rgb = col[None, None, :] * shade[..., None]
    rib = np.exp(-(v / 0.018) ** 2) * (u > 0.02) * (u < 0.92)  # жилка
    rgb = rgb * (1 - 0.45 * rib[..., None])
    for k in range(5 if kind != 2 else 3):                     # боковые жилки
        uk = 0.2 + 0.15 * k
        side = np.exp(-(((u - uk) - np.abs(v) * 0.9) / 0.02) ** 2) * (np.abs(v) < w * 0.85)
        rgb = rgb * (1 - 0.22 * side[..., None])
    hl = np.exp(-(((u - 0.45) / 0.22) ** 2 + ((v + w * 0.4) / 0.08) ** 2))   # мазок-блик с одной стороны
    rgb = rgb + 0.12 * hl[..., None]
    stem = (u > -0.14) & (u <= 0.02) & (np.abs(v) < 0.022)      # черешок
    a = np.maximum(a, stem.astype(np.float32))
    rgb = np.where(stem[..., None], col * 0.5, rgb)
    return np.dstack([np.clip(rgb, 0, 1), a])


def main(out):
    atlas = np.zeros((CELL * N, CELL * N, 4), np.float32)
    rnd = np.random.default_rng(3)
    for i in range(N * N):
        kind = i % 4
        color = COLORS[(i * 3 + i // 4) % len(COLORS)]
        tile = leaf(kind, color, rnd.uniform(0, 2 * math.pi), 100 + i)
        r, c = divmod(i, N)
        atlas[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = tile
    img = (atlas * 255).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(out)
    print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1])
