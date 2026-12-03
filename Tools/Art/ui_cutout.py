# Вырезка UI-элементов из листа Gemini на ровном сером фоне (#808080) в PNG с прозрачностью.
# Фон определяется по углам листа; прозрачным становится только фон, связанный с краем листа
# (серые места внутри предмета не выгрызаются). Мягкий край и ореол — «размешиванием» с цветом фона.
# Использование:
#   python ui_cutout.py <лист> <выход_префикс> --split N --size S [--names a,b] [--square]
#   --split N   лист делится по ширине на N равных частей (по предмету в каждой)
#   --size S    итоговая длинная сторона, px; все части — одного размера холста (чтобы менять друг на друга)
import argparse, os
import numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--split", type=int, default=1)
ap.add_argument("--size", type=int, default=512)
ap.add_argument("--names", default="")
ap.add_argument("--square", action="store_true")
ap.add_argument("--at", default="", help="границы частей по ширине, доли через запятую (вместо равных)")
ap.add_argument("--own", action="store_true", help="у каждой части свой холст по своему размеру")
ap.add_argument("--t0", type=float, default=10.0, help="расстояние до фона, ниже — полностью прозрачно")
ap.add_argument("--t1", type=float, default=60.0, help="расстояние до фона, выше — полностью видно")
ap.add_argument("--pad", type=float, default=0.03)
a = ap.parse_args()

im = np.asarray(Image.open(a.src).convert("RGB")).astype(np.float32)
H, W, _ = im.shape
k = max(8, min(H, W) // 40)
corners = np.concatenate([im[:k, :k].reshape(-1, 3), im[:k, -k:].reshape(-1, 3), im[-k:, :k].reshape(-1, 3), im[-k:, -k:].reshape(-1, 3)])
bg = np.median(corners, axis=0)
dist = np.linalg.norm(im - bg, axis=2)

# фон, связанный с краем: «почти фон» + всё, что связано с краем листа
near = dist < a.t1
lab, _ = ndimage.label(near)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
outside = np.isin(lab, list(edge))
alpha = np.ones((H, W), np.float32)
soft = np.clip((dist - a.t0) / (a.t1 - a.t0), 0, 1)
alpha[outside] = soft[outside]
alpha = ndimage.gaussian_filter(alpha, 0.7)
# снять фон с полупрозрачных пикселей: c = a*f + (1-a)*bg  ->  f = (c - (1-a)*bg)/a
af = np.maximum(alpha, 1e-3)[..., None]
fg = np.clip((im - (1 - af) * bg) / af, 0, 255)
rgba = np.dstack([fg, alpha * 255]).astype(np.uint8)

parts, boxes = [], []
names = a.names.split(",") if a.names else [str(i) for i in range(a.split)]
for i in range(a.split):
    cuts = [0.0] + [float(v) for v in a.at.split(",")] + [1.0] if a.at else [j / a.split for j in range(a.split + 1)]
    x0, x1 = int(W * cuts[i]), int(W * cuts[i + 1])
    sub = rgba[:, x0:x1]
    ys, xs = np.where(sub[..., 3] > 24)
    boxes.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    parts.append(sub)
bw = max(b[2] - b[0] for b in boxes); bh = max(b[3] - b[1] for b in boxes)
if a.square: bw = bh = max(bw, bh)
pad = int(max(bw, bh) * a.pad)
cw, ch = bw + 2 * pad, bh + 2 * pad
for sub, b, n in zip(parts, boxes, names):
    if a.own:
        bw, bh = b[2] - b[0], b[3] - b[1]
        pad = int(max(bw, bh) * a.pad); cw, ch = bw + 2 * pad, bh + 2 * pad
    cx, cy = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    crop = Image.fromarray(sub).crop((cx - cw // 2, cy - ch // 2, cx - cw // 2 + cw, cy - ch // 2 + ch))
    canvas.paste(crop, (0, 0))
    s = a.size / max(cw, ch)
    canvas = canvas.resize((max(1, round(cw * s)), max(1, round(ch * s))), Image.LANCZOS)
    path = f"{a.out}{n}.png"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    canvas.save(path)
    print(path, canvas.size)
