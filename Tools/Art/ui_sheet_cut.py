# Нарезка листа UI-спрайтов Gemini (ровный серый фон) на отдельные PNG с прозрачностью — сами находит предметы.
# Отличие от ui_cutout.py: предметы ищутся как связные пятна (не по равным полосам), каждый — в своём холсте,
# масштаб общий для всего листа (--scale), поэтому соотношение размеров предметов сохраняется.
# Использование:
#   python -I ui_sheet_cut.py <лист> <папка> --names a,b,c [--scale 0.5] [--t0 10 --t1 60] [--minarea 0.002]
# Предметы упорядочены слева направо (при --rows — сверху вниз по строкам, потом слева направо).
import argparse, os
import numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--names", required=True)
ap.add_argument("--scale", type=float, default=0.5)
ap.add_argument("--t0", type=float, default=10.0)
ap.add_argument("--t1", type=float, default=60.0)
ap.add_argument("--minarea", type=float, default=0.0015, help="доля площади листа: пятна меньше — мусор")
ap.add_argument("--join", type=int, default=12, help="радиус слияния близких кусков одного предмета, px")
ap.add_argument("--rows", action="store_true")
ap.add_argument("--grid", default="", help="R,C: лист — сетка R×C, все куски в клетке = один предмет (порядок по строкам)")
ap.add_argument("--pad", type=int, default=6)
ap.add_argument("--bg", default="", help="цвет фона r,g,b (иначе — по углам листа)")
ap.add_argument("--crop", default="", help="взять только часть листа: y0,y1 (Gemini подмешивает внизу сцену из образца)")
ap.add_argument("--holet", type=float, default=14.0, help="замкнутое окно фона: расстояние до фона ниже этого")
ap.add_argument("--holearea", type=float, default=0.0003, help="замкнутое окно фона: доля площади листа больше этой")
a = ap.parse_args()

im = np.asarray(Image.open(a.src).convert("RGB")).astype(np.float32)
if a.crop:
    c0, c1 = (int(v) for v in a.crop.split(","))
    im = im[c0:c1]
H, W, _ = im.shape
k = max(8, min(H, W) // 40)
corners = np.concatenate([im[:k, :k].reshape(-1, 3), im[:k, -k:].reshape(-1, 3), im[-k:, :k].reshape(-1, 3), im[-k:, -k:].reshape(-1, 3)])
bg = np.array([float(v) for v in a.bg.split(",")]) if a.bg else np.median(corners, axis=0)
dist = np.linalg.norm(im - bg, axis=2)
near = dist < a.t1
lab, _ = ndimage.label(near)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
outside = np.isin(lab, list(edge))
alpha = np.ones((H, W), np.float32)
soft = np.clip((dist - a.t0) / (a.t1 - a.t0), 0, 1)
alpha[outside] = soft[outside]
# Замкнутые окна фона (дырка рамки, просвет ремня): почти чистый фон крупными пятнами — тоже прозрачный
hole = dist < a.holet
hlab, hn = ndimage.label(hole)
if hn:
    sizes = ndimage.sum(hole, hlab, range(1, hn + 1))
    big = np.isin(hlab, np.nonzero(sizes > a.holearea * H * W)[0] + 1)
    big = ndimage.binary_dilation(big, iterations=2) & (dist < a.t1)
    alpha[big] = np.minimum(alpha[big], soft[big])
alpha = ndimage.gaussian_filter(alpha, 0.7)
af = np.maximum(alpha, 1e-3)[..., None]
fg = np.clip((im - (1 - af) * bg) / af, 0, 255)
rgba = np.dstack([fg, alpha * 255]).astype(np.uint8)

solid = ndimage.binary_dilation(alpha > 0.25, iterations=a.join)
blab, n = ndimage.label(solid)
objs = ndimage.find_objects(blab)
items = []
for i, sl in enumerate(objs):
    area = (blab[sl] == i + 1).sum()
    if area < a.minarea * H * W: continue
    items.append((sl[0].start, sl[0].stop, sl[1].start, sl[1].stop, i + 1))
if a.grid:
    R, C = (int(v) for v in a.grid.split(","))
    cell = {}
    for (y0, y1, x0, x1, li) in items:
        key = (min(R - 1, int((y0 + y1) / 2 / H * R)), min(C - 1, int((x0 + x1) / 2 / W * C)))
        cell.setdefault(key, []).append(li)
    merged = np.zeros_like(blab)
    items = []
    for n_, key in enumerate(sorted(cell)):
        m = np.isin(blab, cell[key]); merged[m] = n_ + 1
        ys_, xs_ = np.where(m)
        items.append((ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1, n_ + 1))
    blab = merged
elif a.rows:
    items.sort(key=lambda t: (round(t[0] / (H / 6)), t[2]))
else:
    items.sort(key=lambda t: t[2])
names = a.names.split(",")
if len(items) != len(names):
    print(f"ВНИМАНИЕ: найдено {len(items)} предметов, имён {len(names)}: {[(t[2], t[0], t[3]-t[2], t[1]-t[0]) for t in items]}")
os.makedirs(a.out, exist_ok=True)
for (y0, y1, x0, x1, li), name in zip(items, names):
    mask = blab[y0:y1, x0:x1] == li
    sub = rgba[y0:y1, x0:x1].copy()
    sub[..., 3] = (sub[..., 3] * mask).astype(np.uint8)
    ys, xs = np.where(sub[..., 3] > 8)
    sub = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    p = a.pad
    canvas = np.zeros((sub.shape[0] + 2 * p, sub.shape[1] + 2 * p, 4), np.uint8)
    canvas[p:-p, p:-p] = sub
    img = Image.fromarray(canvas, "RGBA")
    img = img.resize((max(1, round(img.width * a.scale)), max(1, round(img.height * a.scale))), Image.LANCZOS)
    path = os.path.join(a.out, name + ".png")
    img.save(path)
    print(path, img.size)
