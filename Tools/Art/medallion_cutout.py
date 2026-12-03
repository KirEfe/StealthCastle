# Вырезка двух одинаковых медальонов (диск-эллипс + ушко сверху) из листа Gemini, где низ листа грязный
# (остатки HUD-сцены поверх обода). Эллипс подбирается по краю на ровном сером фоне (верх и бока),
# маска — эллипс + ушко. Грязные куски низа обода берутся из второй копии (форма у копий одна).
# Использование: python medallion_cutout.py <лист> <выход_префикс> --names Dormant,Rjabina --size 512
#   --patch "i:dy0:dxmin:dxmax"  у копии i заменить зону dy/b > dy0 и dxmin < dx/a < dxmax на ту же зону другой копии
import argparse, os
import numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--names", default="A,B")
ap.add_argument("--size", type=int, default=512)
ap.add_argument("--inset", type=float, default=3.0, help="на сколько px внутрь от найденного края резать диск")
ap.add_argument("--patch", action="append", default=[])
ap.add_argument("--bottom", type=float, default=1.0, help="низ медальона площе эллипса: полуось снизу = b * bottom")
a = ap.parse_args()

im = np.asarray(Image.open(a.src).convert("RGB")).astype(np.float32)
H, W, _ = im.shape
bg = np.median(im[: H // 20, :].reshape(-1, 3), axis=0)  # верх листа — чистый фон
dist = np.linalg.norm(im - bg, axis=2)
solid = ndimage.binary_opening(dist > 40, iterations=2)
names = a.names.split(",")
n = len(names)
fits = []
for i in range(n):
    x0, x1 = W * i // n, W * (i + 1) // n
    sub = solid[:, x0:x1]
    pts = []
    # бока: крайние точки в строках 22–55 % высоты
    for y in range(int(H * 0.22), int(H * 0.55), 3):
        xs = np.where(sub[y])[0]
        if len(xs) >= 10: pts += [(xs[0] + x0, y), (xs[-1] + x0, y)]
    side = np.array(pts, np.float64)
    cx0 = side[:, 0].mean()
    half_w = (side[:, 0].max() - side[:, 0].min()) / 2
    # верх: верхняя точка обода в столбцах 25–80 % полуширины от центра (мимо ушка)
    for x in range(int(cx0 - half_w * 0.8), int(cx0 + half_w * 0.8), 3):
        if abs(x - cx0) < half_w * 0.25: continue
        ys = np.where(sub[:, x - x0])[0]
        if len(ys): pts.append((x, ys[0]))
    P = np.array(pts, np.float64)
    # эллипс с осями по x/y: A x² + C y² + D x + E y = 1
    M = np.c_[P[:, 0] ** 2, P[:, 1] ** 2, P[:, 0], P[:, 1]]
    A_, C_, D_, E_ = np.linalg.lstsq(M, np.ones(len(P)), rcond=None)[0]
    cx, cy = -D_ / (2 * A_), -E_ / (2 * C_)
    G = 1 + A_ * cx * cx + C_ * cy * cy
    ra, rb = np.sqrt(G / A_), np.sqrt(G / C_)
    fits.append((cx, cy, ra, rb))
    print(names[i], "ellipse c=(%.0f,%.0f) a=%.0f b=%.0f" % (cx, cy, ra, rb))

# одинаковый размер у обеих: средние полуоси
ra = np.mean([f[2] for f in fits]); rb = np.mean([f[3] for f in fits])
yy, xx = np.mgrid[0:H, 0:W]
crops = []
for i, (cx, cy, _, _) in enumerate(fits):
    crops.append(np.asarray(Image.fromarray(im.astype(np.uint8)).crop((int(round(cx - ra * 1.3)), int(round(cy - rb * 1.3)), int(round(cx - ra * 1.3)) + int(ra * 2.6), int(round(cy - rb * 1.3)) + int(rb * 2.6)))).astype(np.float32))
h2, w2 = crops[0].shape[:2]
ly, lx = np.mgrid[0:h2, 0:w2]
ccx, ccy = ra * 1.3, rb * 1.3
dxn = (lx - ccx) / ra
dyn = (ly - ccy) / np.where(ly > ccy, rb * a.bottom, rb)
for spec in a.patch:
    i, dy0, dxmin, dxmax = spec.split(":"); i = int(i)
    zone = ((dyn > float(dy0)) & (dxn > float(dxmin)) & (dxn < float(dxmax))).astype(np.float32)
    zone = ndimage.gaussian_filter(zone, 6)[..., None]
    other = crops[1 - i]
    crops[i] = crops[i] * (1 - zone) + other * zone

# маска: эллипс (мягкий край) + ушко (по фону, только узкая полоса над эллипсом, связная с ним)
rr = np.sqrt(dxn ** 2 + dyn ** 2)
edge_px = (1 - rr) * min(ra, rb)
disc = np.clip((edge_px - a.inset) / 1.5 + 0.5, 0, 1)
for i, name in enumerate(names):
    c = crops[i]
    d = np.linalg.norm(c - bg, axis=2)
    s = ndimage.binary_opening(d > 40, iterations=2)
    band = (np.abs(dxn) < 0.17) & (dyn > -1.27) & (dyn < -0.95)
    lab, _ = ndimage.label(s & band)
    loop = np.zeros_like(s)
    for l in np.unique(lab[band & (dyn > -1.02)]):
        if l: loop |= lab == l
    loop = ndimage.binary_closing(loop, iterations=2)
    alpha = np.maximum(disc, ndimage.gaussian_filter(loop.astype(np.float32), 1.0))
    rgba = np.dstack([c, alpha * 255]).astype(np.uint8)
    # квадрат: по высоте от верха ушка (−1.27b) до низа (+1.0b)
    top, bot = ccy - rb * 1.27, ccy + rb * a.bottom + 4
    sidelen = max(bot - top, 2 * ra + 8)
    box = (int(round(ccx - sidelen / 2)), int(round(bot - sidelen)), int(round(ccx + sidelen / 2)), int(round(bot)))
    out = Image.fromarray(rgba).crop(box).resize((a.size, a.size), Image.LANCZOS)
    path = f"{a.out}{name}.png"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    out.save(path)
    print(path)
