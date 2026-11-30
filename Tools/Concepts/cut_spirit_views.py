"""Нарезка видов персонажа с листа концептов для генератора 3D: общий масштаб, одна линия земли, 1024², прозрачный и белый фон.

    python -I Tools/Concepts/cut_spirit_views.py <лист.jpg> <папка> <набор>

Наборы (координаты рамок в листе 2000×1116):
  sheet_b — лист B, нижний ряд: спереди, сбоку (смотрит вправо — правая сторона), сзади; левый бок — зеркало правого.
  sheet_d — лист D (дух не выкручивает голову): спереди, три четверти, сзади. Три четверти — не профиль: для слотов
            «лево/право» генератора не годится, это отдельный вход (одиночный режим «картинка → 3D»).
Фон — заливка от краёв по малой разнице соседей; цвет фона внутри силуэта (промежутки рука–тело, ореол у обводки)
убирается, если пятно касается внешнего фона или крупное и почти точно цвета фона; мелкие светлые пятна (глаза) остаются.
"""
import sys

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

SETS = {
    "sheet_b": {"boxes": {"front": (785, 548, 1000, 1052), "side": (1010, 548, 1180, 1052), "back": (1185, 548, 1395, 1052)},
                "files": {"front": "1_front", "side": "2_right", "back": "3_back", "mirror:side": "4_left"}},
    "sheet_d": {"boxes": {"front": (1100, 50, 1310, 610), "tq": (1325, 50, 1515, 610), "back": (1530, 50, 1750, 610)},
                "files": {"front": "1_front", "back": "3_back", "tq": "5_three_quarter"}},
}


def cut(img):
    h, w, _ = img.shape
    border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]])
    bg_rgb = np.median(border, axis=0)
    dx = np.abs(np.diff(img, axis=1)).sum(2); dy = np.abs(np.diff(img, axis=0)).sum(2)
    edge = np.zeros((h, w), bool)
    edge[:, 1:] |= dx > 24; edge[:, :-1] |= dx > 24; edge[1:, :] |= dy > 24; edge[:-1, :] |= dy > 24
    lab, _ = ndimage.label(~edge)
    brd = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = ndimage.binary_closing(~np.isin(lab, list(brd)), iterations=2)
    fg = ndimage.binary_fill_holes(fg)
    lab2, n2 = ndimage.label(fg)
    keep = lab2 == (1 + int(np.argmax(ndimage.sum(fg, lab2, range(1, n2 + 1)))))
    dist = np.sqrt(((img - bg_rgb) ** 2).sum(2))
    bgcol = dist < 22
    blab, bn = ndimage.label(bgcol & keep)
    if bn:
        bsz = ndimage.sum(np.ones_like(blab), blab, range(1, bn + 1))
        bmean = ndimage.mean(dist, blab, range(1, bn + 1))
        touch = ndimage.maximum(ndimage.binary_dilation(~keep, iterations=2), blab, range(1, bn + 1))
        drop = [i + 1 for i in range(bn) if touch[i] or (bsz[i] > 60 and bmean[i] < 12)]
        keep &= ~np.isin(blab, drop)
    # Кайма тумана у контура (светлее фона, близко к нему по цвету) — в полосе 4 px от края силуэта
    band = keep & ndimage.binary_dilation(~keep, iterations=4)
    lum = img @ np.array([0.2126, 0.7152, 0.0722]); bg_lum = float(bg_rgb @ np.array([0.2126, 0.7152, 0.0722]))
    keep &= ~(band & (dist < 60) & (lum > bg_lum - 5))
    keep = ndimage.binary_opening(keep, iterations=1)
    lab3, n3 = ndimage.label(keep)
    keep = lab3 == (1 + int(np.argmax(ndimage.sum(keep, lab3, range(1, n3 + 1)))))
    alpha = ndimage.gaussian_filter(keep.astype(float), 0.6)
    ys, xs = np.where(keep)
    return alpha, ys.min(), ys.max(), xs.min(), xs.max()


def main():
    src, out, set_name = sys.argv[1], sys.argv[2], sys.argv[3]
    cfg = SETS[set_name]
    A = np.asarray(Image.open(src).convert("RGB")).astype(np.int32)
    res = {}
    for name, (x0, y0, x1, y1) in cfg["boxes"].items():
        img = A[y0:y1, x0:x1]
        alpha, a0, a1, b0, b1 = cut(img)
        res[name] = (img, alpha, a0, a1, b0, b1)
    H = max(r[3] - r[2] for r in res.values())
    S = 1024; scale = 0.9 * S / H; ground = int(S * 0.95)
    pieces = {}
    for name, (img, alpha, y0, y1, x0, x1) in res.items():
        rgba = np.dstack([img, alpha * 255]).astype(np.uint8)
        piece = Image.fromarray(rgba[y0:y1 + 1, x0:x1 + 1], "RGBA")
        pieces[name] = piece.resize((max(1, int(piece.width * scale)), max(1, int(piece.height * scale))), Image.LANCZOS)
    for key, fname in cfg["files"].items():
        piece = ImageOps.mirror(pieces[key.split(":")[1]]) if key.startswith("mirror:") else pieces[key]
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        canvas.paste(piece, ((S - piece.width) // 2, ground - piece.height), piece)
        canvas.save(f"{out}/{fname}.png")
        white = Image.new("RGB", (S, S), (255, 255, 255)); white.paste(canvas, (0, 0), canvas)
        white.save(f"{out}/{fname}_white.png")
        print(fname, piece.size)


if __name__ == "__main__":
    main()
