# Колба маны (02 §16 п. 1, 06 §7.1) — три слоя из одной вырезанной колбы Gemini (жидкость на 2/3):
#   UI_ManaFlask_Empty.png — рама и тёмное пустое стекло (основа);
#   UI_ManaLiquid.png      — бирюзовая жидкость на всю колбу (в Unity — Image Filled Vertical снизу, fillAmount = доля маны);
#   UI_ManaGlass.png       — блики стекла (поверх жидкости).
# Все три — одного размера, кладутся друг на друга один в один.
# Запуск: python -I ui_mana_layers.py <колба.png в полном размере> <папка> [--scale 0.5]
import argparse, os
import numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--scale", type=float, default=0.5)
ap.add_argument("--cx", type=float, default=0.0, help="центр стекла, px (0 — найти по жидкости)")
ap.add_argument("--cy", type=float, default=0.0)
ap.add_argument("--r", type=float, default=0.0)
a = ap.parse_args()

im = np.asarray(Image.open(a.src).convert("RGBA")).astype(np.float32)
H, W = im.shape[:2]
rgb, al = im[..., :3], im[..., 3]
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
liq = (g - r > 45) & (b - r > 30) & (al > 200)
liq &= np.arange(H)[:, None] < H * 0.8                       # без камня под колбой
ys, xs = np.where(liq)
cx = a.cx or (xs.min() + xs.max()) / 2
rad = a.r or (xs.max() - xs.min()) / 2 * 0.965
cy = a.cy or (ys.max() - rad / 0.965 + 6)
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
d = np.hypot(x - cx, y - cy)
inside = np.clip((rad - d) / 3.0, 0, 1)                      # мягкий край стекла
an = np.clip(al / 255, 0, 1)[..., None]
rgb = rgb * an + np.array([20, 42, 46], np.float32) * (1 - an)  # где вырезка выгрызла фон — мусорный цвет → тёмное стекло
lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
hi = np.clip((lum - 200) / 40, 0, 1) * inside                 # блики

# 1) Пустая: внутри стекла — тёмное стекло (оригинал притемнён к тёмно-бирюзовому), блики оставляем
dark = np.array([20, 42, 46], np.float32)
empty = rgb.copy()
mix = (inside * (1 - hi))[..., None]
empty = empty * (1 - mix) + (rgb * 0.12 + dark * 0.88) * mix
out_empty = np.dstack([empty, np.maximum(al, inside * 255)])  # стекло непрозрачное: вырезка выгрызла серый фон сквозь стекло

# 2) Жидкость: цвет по высоте — средний цвет строк жидкости, растянутый на всю колбу, + детали мазков из оригинала
body = liq & (y > cy) & (y < cy + rad * 0.9)
rows = np.unique(ys[ys > cy])
row_mean = {int(yy): rgb[int(yy)][liq[int(yy)]].mean(0) for yy in rows if liq[int(yy)].sum() > 20}
ky = np.array(sorted(row_mean)); kc = np.array([row_mean[k] for k in ky])
top, bot = cy - rad, cy + rad
t = np.clip((y - top) / (bot - top), 0, 1)                   # 0 верх стекла, 1 низ
src_y = ky.min() + t * (ky.max() - ky.min())
col = np.stack([np.interp(src_y, ky, kc[:, i]) for i in range(3)], -1)
# детали: разница пикселя и среднего строки внутри тела жидкости, повторённая по высоте
detail = np.zeros_like(rgb)
band0, band1 = int(cy + rad * 0.15), int(cy + rad * 0.8)
for yy in range(H):
    sy = band0 + (yy % max(1, band1 - band0))
    m = liq[sy]
    if m.sum() < 5: continue
    detail[yy] = np.where(m[:, None], rgb[sy] - rgb[sy][m].mean(0), 0)
# мазки: горизонтальный шум (без повторов строк — они дают полосы)
rng = np.random.default_rng(3)
n = rng.random((H // 5 + 2, W // 60 + 2)).astype(np.float32)
n = np.array(Image.fromarray(n).resize((W, H), Image.BICUBIC)) - 0.5
liquid = np.clip(col * (1 + 0.10 * n[..., None]), 0, 255)
# ободок сверху у стенок светлее (мениск не нужен — уровень режет Filled), лёгкое затемнение к стенкам
edge = np.clip((d - rad * 0.75) / (rad * 0.25), 0, 1)
liquid = liquid * (1 - 0.25 * edge[..., None])
out_liq = np.dstack([liquid, inside * 255])

# 3) Блики
out_glass = np.dstack([np.full_like(rgb, 255) * 0 + rgb, hi * 255])

os.makedirs(a.out, exist_ok=True)
for name, arr in (("UI_ManaFlask_Empty", out_empty), ("UI_ManaLiquid", out_liq), ("UI_ManaGlass", out_glass)):
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    img = img.resize((round(W * a.scale), round(H * a.scale)), Image.LANCZOS)
    img.save(os.path.join(a.out, name + ".png"))
print(f"centre ({cx:.0f},{cy:.0f}) r {rad:.0f}; size {W}x{H}")
