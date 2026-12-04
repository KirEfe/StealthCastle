"""Нарезка листа персонажа (виды в ряд на сером фоне) на отдельные картинки для генератора 3D.

Что делает: находит фигуры по столбцам (цветные или тёмные пиксели; серые линии роста не считаются),
вырезает каждую, заливает фон белым от краёв кадра (контур «тушью» останавливает заливку,
поэтому светлое внутри фигуры — седая прядь, белки глаз — не трогается), кладёт по центру квадрата.

Запуск:
  python -I Tools/Art/sheet_slice.py <лист.jpg> <папка_вывода> <имя1,имя2,...> [--mirror имя_источника:имя_копии]
Пример (Рябина v2):
  python -I Tools/Art/sheet_slice.py Concepts/Characters/rjabina_v2/B_model_sheet_tpose.jpg \
      Concepts/Characters/rjabina_v2/gen_input 01_front,02_side_right,03_back --mirror 02_side_right:04_side_left_mirror
"""
import sys
from collections import deque

import numpy as np
from PIL import Image

# Настройки (правятся здесь, это инструмент, не игра)
OUT_SIZE = 1024        # сторона квадрата, как в heroine_v2/gen_input
MARGIN = 0.05          # поле вокруг фигуры, доля стороны
SAT_MIN = 0.12         # «цветной» пиксель — фигура
VAL_DARK = 0.35        # тёмный пиксель (контур, туфли) — фигура
BG_VAL_MIN = 0.45      # светлый серый — фон или линия роста (заливается белым)
MIN_GAP = 25           # пустых столбцов подряд, чтобы считать разрывом между видами
MIN_WIDTH = 150        # уже этого — мусор, не вид


def hsv_arrays(rgb):
    f = rgb.astype(np.float32) / 255.0
    mx = f.max(axis=2)
    mn = f.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return sat, mx


def find_segments(mask):
    cols = mask.sum(axis=0) > 3
    segs, start, gap = [], None, 0
    for x, on in enumerate(cols):
        if on:
            if start is None:
                start = x
            gap = 0
            last = x
        elif start is not None:
            gap += 1
            if gap >= MIN_GAP:
                segs.append((start, last))
                start, gap = None, 0
    if start is not None:
        segs.append((start, last))
    return [s for s in segs if s[1] - s[0] >= MIN_WIDTH]


def flood_background(bg_like):
    h, w = bg_like.shape
    seen = np.zeros_like(bg_like)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bg_like[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bg_like[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and bg_like[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def main():
    args = sys.argv[1:]
    mirror = None
    if "--mirror" in args:
        i = args.index("--mirror")
        mirror = args[i + 1].split(":")
        args = args[:i] + args[i + 2:]
    src, out_dir, names = args[0], args[1], args[2].split(",")

    import os
    os.makedirs(out_dir, exist_ok=True)
    rgb = np.array(Image.open(src).convert("RGB"))
    sat, val = hsv_arrays(rgb)
    figure = (sat > SAT_MIN) | (val < VAL_DARK)
    segs = find_segments(figure)
    if len(segs) != len(names):
        sys.exit(f"views found: {len(segs)} {segs}, names: {len(names)}")

    # Общий масштаб и общая линия земли для всех видов: многовидовому генератору
    # виды нужны в одном размере, иначе он строит разные фигуры спереди и сбоку.
    pad = 12
    boxes = []
    for x0, x1 in segs:
        rows = np.where(figure[:, x0:x1 + 1].sum(axis=1) > 0)[0]
        boxes.append((max(0, x0 - pad), min(rgb.shape[1] - 1, x1 + pad),
                      max(0, rows.min() - pad), min(rgb.shape[0] - 1, rows.max() + pad)))
    top = min(b[2] for b in boxes)
    ground = max(b[3] for b in boxes)
    inner = int(OUT_SIZE * (1 - 2 * MARGIN))
    k = inner / max(max(b[1] - b[0] + 1 for b in boxes), ground - top + 1)

    saved = {}
    for (x0p, x1p, y0p, y1p), name in zip(boxes, names):
        crop = rgb[y0p:y1p + 1, x0p:x1p + 1].copy()
        s, v = hsv_arrays(crop)
        bg = flood_background((s <= SAT_MIN) & (v >= BG_VAL_MIN))
        crop[bg] = 255
        im = Image.fromarray(crop)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        canvas = Image.new("RGB", (OUT_SIZE, OUT_SIZE), (255, 255, 255))
        y_ground = (OUT_SIZE + round((ground - top + 1) * k)) // 2  # общая линия земли
        canvas.paste(im, ((OUT_SIZE - im.width) // 2, y_ground - round((ground - y1p) * k) - im.height))
        x0, x1, y0, y1 = x0p, x1p, y0p, y1p
        path = os.path.join(out_dir, name + ".png")
        canvas.save(path)
        saved[name] = canvas
        print(name, (x0, x1, y0, y1), "->", path)

    if mirror:
        a, b = mirror
        saved[a].transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(out_dir, b + ".png"))
        print(b, "<- mirror of", a)


if __name__ == "__main__":
    main()
