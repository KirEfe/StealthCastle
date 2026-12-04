"""Зарубка на дубе (02 В4, К5): затёс — кора срезана овалом, под ней светлое выветренное дерево, по краю наплыв
коры. На дереве вырезаны знак Земляники (тройной земляничный лист и ягода) и имя «БОРОВИК» — угловатыми
резами ножом (ровный шрифт выглядел бы надписью, а не резьбой). Резы: тёмный желоб + светлая грань снизу справа
(свет сверху слева). Вне затёса — прозрачно (материал с отсечкой альфы).
Только цвет, без запечённого света (06_ART §1). Запуск: python -I oak_notch.py <out.png>"""
import math
import sys

import numpy as np
from PIL import Image

W, H = 512, 640
WOOD = np.array((0.76, 0.65, 0.47))       # свежий срез, тёплый
WOOD_OLD = np.array((0.60, 0.57, 0.50))   # выветренный, сероватый к краям
RIM = np.array((0.27, 0.21, 0.16))        # наплыв коры
RIM_HI = np.array((0.42, 0.34, 0.25))
GROOVE = np.array((0.30, 0.19, 0.11))
EDGE_HI = np.array((0.90, 0.82, 0.63))

y, x = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = x / W, y / H                        # v — вниз

# --- затёс: неровный овал ---
cx, cy, rx, ry = 0.5, 0.52, 0.44, 0.45
ang = np.arctan2((v - cy) / ry, (u - cx) / rx)
wob = 1 + 0.035 * np.sin(ang * 3 + 0.4) + 0.02 * np.sin(ang * 7 + 1.3) + 0.012 * np.sin(ang * 13)
r = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2) / wob
rim_w = 0.13
alpha = np.clip((1.0 - r) / 0.01, 0, 1)

rng = np.random.default_rng(5)
grain = np.zeros_like(u)
for k in range(1, 9):                      # волокна вдоль ствола (по v), неровные поперёк
    grain += np.sin(u * W * (0.06 * k + rng.uniform(0, 0.05)) + np.sin(v * 9 * k * 0.3) * 1.5 + rng.uniform(0, 6)) / k
grain = grain / 3.0
age = np.clip((r - 0.35) / 0.5, 0, 1)      # к краю — серее
wood = WOOD[None, None] * (1 - age[..., None]) + WOOD_OLD[None, None] * age[..., None]
wood = wood * (1 + 0.07 * grain[..., None])
rim_t = np.clip((r - (1 - rim_w)) / rim_w, 0, 1)            # 0 — внутри, 1 — край
rim_hi = np.clip(-(np.cos(ang + 0.8)), 0, 1) * np.sin(rim_t * math.pi)   # наплыв светлее сверху слева
rim = RIM[None, None] * (1 - rim_hi[..., None]) + RIM_HI[None, None] * rim_hi[..., None]
inner_shadow = np.exp(-((r - (1 - rim_w)) / 0.025) ** 2) * 0.35            # тень наплыва на срез
img = np.where((rim_t > 0)[..., None], rim, wood * (1 - inner_shadow[..., None]))


def seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy)), t


def carve(paths, width):
    """Резы ножом: каждая линия — желоб, сужается к концам. Возвращает (желоб, светлая грань)"""
    gro = np.zeros_like(u)
    hi = np.zeros_like(u)
    off = width * 0.55
    for path in paths:
        for a, b in zip(path[:-1], path[1:]):
            d, t = seg_dist(x, y, a, b)
            wt = width * (0.75 + 0.25 * np.sin(t * math.pi))
            gro = np.maximum(gro, np.clip((wt - d) / 1.2, 0, 1))
            d2, t2 = seg_dist(x - off, y - off, a, b)
            hi = np.maximum(hi, np.clip((wt * 0.9 - d2) / 1.2, 0, 1))
    return gro, hi


def apply(gro, hi):
    global img
    img = img * (1 - hi[..., None] * 0.8) + EDGE_HI[None, None] * hi[..., None] * 0.8
    img = img * (1 - gro[..., None]) + GROOVE[None, None] * gro[..., None]


def to_px(pts, ox, oy, s, sx=None):
    sx = s if sx is None else sx
    return [(ox + px * sx, oy + py * s) for px, py in pts]


# --- знак Земляники: три листочка с зубчиками, черешок, ягода ---
paths = []
LX, LY, LS = W * 0.46, H * 0.32, W * 0.15
for k, deg in enumerate((-90, -25, -155)):  # средний вверх, боковые в стороны
    a = math.radians(deg)
    L = 1.0 if k == 0 else 0.82
    tip = (math.cos(a) * L, math.sin(a) * L)
    nrm = (-math.sin(a), math.cos(a))
    side = []
    for sgn in (1, -1):                     # контур листочка: зубчатый край
        pts = [(0.0, 0.0)]
        for i in range(1, 10):
            t = i / 10
            w = 0.44 * L * math.sin(t * math.pi) ** 0.6 * (1.0 if i % 2 else 0.86)
            pts.append((tip[0] * t + nrm[0] * w * sgn, tip[1] * t + nrm[1] * w * sgn))
        pts.append(tip)
        side.append(pts)
    paths += side
    paths.append([(0.0, 0.0), (tip[0] * 0.8, tip[1] * 0.8)])   # жилка
paths.append([(0.0, 0.0), (0.05, 0.5), (0.3, 0.85)])           # черешок
paths = [to_px(p, LX, LY, LS) for p in paths]
berry_c = (LX + LS * 0.55, LY + LS * 1.25)                        # ягода-сердечко у черешка
berry = []
for i in range(0, 13):
    t = i / 12 * 2 * math.pi
    bx = 16 * math.sin(t) ** 3
    by = (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
    berry.append((berry_c[0] + bx * LS * 0.026, berry_c[1] - by * LS * 0.028))
paths.append(berry)
g, h = carve(paths, 5.0)
apply(g, h)
seeds = np.zeros_like(u)                                          # точки-семечки ягоды
for sx_, sy_ in ((-0.08, -0.05), (0.08, -0.04), (0.0, 0.08), (-0.1, 0.12), (0.1, 0.13)):
    seeds = np.maximum(seeds, np.clip((3.2 - np.hypot(x - berry_c[0] - sx_ * LS, y - berry_c[1] - sy_ * LS)) / 1.2, 0, 1))
apply(seeds, np.zeros_like(u))

# --- имя: БОРОВИК, угловато ---
G = {
    'Б': [[(1, 0), (0, 0), (0, 1), (0.72, 1), (1, 0.84), (1, 0.66), (0.72, 0.5), (0, 0.5)]],
    'О': [[(0.3, 0), (0.7, 0), (1, 0.3), (1, 0.7), (0.7, 1), (0.3, 1), (0, 0.7), (0, 0.3), (0.3, 0)]],
    'Р': [[(0, 1), (0, 0), (0.72, 0), (1, 0.18), (1, 0.32), (0.72, 0.5), (0, 0.5)]],
    'В': [[(0, 0), (0, 1), (0.74, 1), (1, 0.8), (1, 0.66), (0.72, 0.48), (0, 0.48)],
          [(0, 0), (0.66, 0), (0.92, 0.16), (0.92, 0.3), (0.72, 0.48)]],
    'И': [[(0, 0), (0, 1), (1, 0), (1, 1)]],
    'К': [[(0, 0), (0, 1)], [(1, 0), (0, 0.56)], [(0.32, 0.38), (1, 1)]],
}
name = "БОРОВИК"
lh, lw, gap = H * 0.12, W * 0.068, W * 0.026
total = len(name) * lw + (len(name) - 1) * gap
ox, oy = (W - total) / 2, H * 0.62
paths = []
for i, ch in enumerate(name):
    jx, jy, rot = rng.uniform(-2, 2), rng.uniform(-4, 4), rng.uniform(-0.06, 0.06)   # рука, не линейка
    for p in G[ch]:
        pts = []
        for gx, gy in p:
            gx2, gy2 = gx - 0.5, gy - 0.5
            gx2, gy2 = gx2 * math.cos(rot) - gy2 * math.sin(rot), gx2 * math.sin(rot) + gy2 * math.cos(rot)
            pts.append((ox + i * (lw + gap) + (gx2 + 0.5) * lw + jx, oy + (gy2 + 0.5) * lh + jy))
        paths.append(pts)
g, h = carve(paths, 5.5)
apply(g, h)

out = np.dstack([np.clip(img, 0, 1), alpha])
Image.fromarray((out * 255).astype(np.uint8), "RGBA").save(sys.argv[1])
print("ok", sys.argv[1])
