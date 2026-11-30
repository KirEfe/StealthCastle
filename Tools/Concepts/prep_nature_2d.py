"""Подготовка 2D природы из генератора картинок.

cards <src_dir> <out_dir> <names...>  — карточки травы: белый фон → прозрачность, обрезка, основание пучка у нижнего края.
tiles <src_dir> <out_dir> <names...>  — текстуры земли: замер шва, при плохом шве — сшивка через сдвиг на полтайла.
rows_y / rows_x <src> <out> <names...> — ряды (обшивка, плиты, черепица / вертикальные доски): край режется по стыку.
slabs <src> <out> <names...>          — плиты: как rows_y, но на вертикальном разрезе рисуется стык.
organic <src> <out> <names...>        — материалы без чёткого узора (побелка, балка): широкая сшивка.
house <src_dir> <out_dir> <names...>  — запасной: обрезка по периоду узора, потом узкая сшивка у края.
Рядом с результатом кладётся превью (_preview_*.jpg), в Unity не нужно.
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage

CARD_SIZE = 1024        # сторона квадратной карточки (детали террейна — квадрат проще масштабировать)
BG_TOL = 28             # насколько пиксель может отличаться от белого и ещё считаться фоном
POCKET_TOL = 16        # белое внутри пучка считается фоном, только если ещё ближе к белому
POCKET_MIN_PX = 600    # ...и пятно не меньше этого (в пикселях исходника) — мелкие блики остаются
EDGE_SOFT = 2.0        # мягкость края альфы, пикс.
PAD = 0.03              # поля по бокам и сверху (доля стороны); снизу 0 — пучок стоит на земле
SEAM_BAD = 1.6          # шов хуже соседних столбцов во столько раз → сшиваем
BLEND = 0.5             # доля тайла, на которой идёт смешивание при сшивке


def cut_card(src, dst):
    im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
    dist = np.abs(255 - im).max(2)                       # отличие от белого
    near_white = dist < BG_TOL
    # фон — только белое, связанное с краем кадра (белые лепестки внутри пучка остаются)
    lab, _ = ndimage.label(near_white)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    # фон, запертый между травинками: крупные почти чисто-белые пятна внутри (блики и лепестки мельче или кремовые)
    lab_in, n_in = ndimage.label(near_white & ~bg & (dist < POCKET_TOL))
    if n_in:
        sizes = ndimage.sum(np.ones_like(dist), lab_in, range(1, n_in + 1))
        bg |= np.isin(lab_in, 1 + np.nonzero(sizes >= POCKET_MIN_PX)[0])
    fg = ~bg
    fg = ndimage.binary_opening(fg, iterations=1)        # убрать пыль и шум JPEG
    lab2, n = ndimage.label(fg)
    if n > 1:                                            # оставить крупные куски (≥0,2% самого крупного)
        sizes = ndimage.sum(fg, lab2, range(1, n + 1))
        keep = np.isin(lab2, 1 + np.nonzero(sizes >= sizes.max() * 0.002)[0])
        fg = keep
    # мягкий край: альфа по расстоянию до фона + по отличию от белого у самого края
    d_in = ndimage.distance_transform_edt(fg)
    a = np.clip(d_in / EDGE_SOFT, 0, 1)
    a = np.maximum(a, fg * np.clip(dist / 80.0, 0, 1))
    # убрать белую кайму: цвет = (c - (1-a)*255)/a
    rgb = im.copy()
    m = (a > 0.05) & (a < 0.999)
    rgb[m] = np.clip((im[m] - (1 - a[m, None]) * 255) / a[m, None], 0, 255)
    # обрезка по содержимому
    ys, xs = np.nonzero(a > 0.05)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb, a = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]
    h, w = a.shape
    side = int(max(w * (1 + 2 * PAD), h * (1 + PAD)))
    canvas = np.zeros((side, side, 3), np.float32)
    alpha = np.zeros((side, side), np.float32)
    ox, oy = (side - w) // 2, side - h
    canvas[oy:oy + h, ox:ox + w] = rgb
    alpha[oy:oy + h, ox:ox + w] = a
    # протечка цвета в прозрачное (иначе на дальних мипах вокруг травы светлый ореол)
    solid = alpha > 0.5
    idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    canvas = canvas[idx[0], idx[1]]
    out = np.dstack([canvas, alpha * 255]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').resize((CARD_SIZE, CARD_SIZE), Image.LANCZOS).save(dst)
    return f'{os.path.basename(dst)}: {w}x{h} → {CARD_SIZE}², покрытие {alpha.mean():.0%}'


def seam_ratio(im):
    """Скачок на шве (последний→первый столбец/строка) против среднего скачка между соседями."""
    f = im.astype(np.float32)
    inner_x = np.abs(np.diff(f, axis=1)).mean()
    inner_y = np.abs(np.diff(f, axis=0)).mean()
    sx = np.abs(f[:, -1] - f[:, 0]).mean() / inner_x
    sy = np.abs(f[-1] - f[0]).mean() / inner_y
    return sx, sy


def best_crop(im, search=0.12):
    """Узорные материалы (доски, черепица, кладка): обрезать так, чтобы край совпал с краем через период узора —
    ищем пару строк (сверху и снизу) и столбцов с наименьшей разницей; потом растянуть обратно в квадрат"""
    f = im.astype(np.float32)
    s = f.shape[0]
    k = int(s * search)

    def pick(a):  # a — (n, длина, 3), строки
        best, b0, b1 = 1e9, 0, s
        for i in range(0, k, 2):
            for j in range(s - k, s, 2):
                d = np.abs(a[i] - a[j]).mean()
                if d < best:
                    best, b0, b1 = d, i, j
        return b0, b1
    y0, y1 = pick(f[:, ::4])
    x0, x1 = pick(f.transpose(1, 0, 2)[:, ::4])
    crop = im[y0:y1, x0:x1]
    return np.asarray(Image.fromarray(crop).resize((s, s), Image.LANCZOS)), (x0, s - x1, y0, s - y1)


def joint_crop(im, rows_axis, search=0.25):
    """Ряды (доски, плиты, черепица): по оси поперёк рядов край кладётся на стык — тёмную щель; берём пару тёмных
    линий сверху и снизу, похожих друг на друга, → верхняя и нижняя половинки щели складываются в одну.
    По оси вдоль рядов — лучшее совпадение столбцов (разрез похож на ещё один торцевой стык)"""
    f = im.astype(np.float32)
    if rows_axis == 'x':  # доски вертикальные: щели — столбцы; приводим к случаю «ряды горизонтальные»
        f = f.transpose(1, 0, 2)
    s = f.shape[0]
    k = int(s * search)
    lum = f.mean(2)
    # «тёмность» строки — доля пикселей темнее 12-го процентиля: щель — строка, где тёмного больше всего
    # (средняя яркость промахивается, если ряды чуть наклонены)
    prof = 255 * (1 - (lum <= np.percentile(lum, 12)).mean(1))
    prof = np.convolve(prof, np.ones(5) / 5, mode='same')
    dark = [i for i in range(4, s - 4) if prof[i] <= prof[i - 4:i + 5].min()]
    top = [i for i in dark if i < k] or [0]
    bot = [i for i in dark if i > s - k] or [s - 1]
    best = min(((abs(prof[a] - prof[b]) + 0.5 * (prof[a] + prof[b]) / 255 * 40 + np.abs(lum[a] - lum[b]).mean() * 0.2, a, b)
                for a in top for b in bot))
    y0, y1 = best[1], best[2]
    # вдоль рядов
    cols = f[y0:y1].transpose(1, 0, 2)
    bx, x0, x1 = 1e9, 0, s
    for i in range(0, k, 2):
        for j in range(s - k, s, 2):
            d = np.abs(cols[i] - cols[j]).mean()
            if d < bx:
                bx, x0, x1 = d, i, j
    crop = f[y0:y1 + 1, x0:x1]
    if rows_axis == 'x':
        crop = crop.transpose(1, 0, 2)
    out = np.asarray(Image.fromarray(crop.clip(0, 255).astype(np.uint8)).resize((s, s), Image.LANCZOS))
    return out, (y0, s - y1, x0, s - x1)


def make_joint_tile(src, dst, rows_axis, blend=0.05, joint_line=0):
    im = np.asarray(Image.open(src).convert('RGB'))
    s = min(im.shape[:2]); im = im[:s, :s]
    sx, sy = seam_ratio(im)
    im, cut = joint_crop(im, rows_axis)
    a = seam_ratio(im)
    f = im.astype(np.float32)
    if joint_line:
        # Плиты: разрез вдоль рядов проходит через плиту — рисуем на нём стык цветом настоящих стыков (тёмные 4 %)
        lum = f.mean(2)
        jc = f[lum <= np.percentile(lum, 8)].mean(0)
        x = np.arange(s, dtype=np.float32)
        d = np.minimum(x, s - x)                              # расстояние до шва (край ↔ край)
        k = np.clip(1 - (d - joint_line * 0.5) / 3, 0, 1)    # полоса шириной joint_line, мягкий край 3 px
        if rows_axis == 'y':
            k = k[None, :]
        else:
            k = k[:, None]
        f = f * (1 - k[..., None]) + jc * k[..., None]
        blend = 0
    # узкое смешивание только вдоль рядов (там разрез — «торцевой стык»); поперёк — край уже на щели
    sh = np.roll(f, (s // 2, s // 2), (0, 1))
    t = np.abs(np.linspace(-1, 1, s))
    r = np.clip((t - (1 - blend)) / blend, 0, 1) if blend > 0 else np.zeros_like(t); r = r * r * (3 - 2 * r)
    w = (r[None, :] if rows_axis == 'y' else r[:, None])[..., None]
    im = (f * (1 - w) + sh * w).clip(0, 255).astype(np.uint8)
    Image.fromarray(im).save(dst, quality=95)
    b = seam_ratio(im)
    return f'{os.path.basename(dst)}: шов x{sx:.2f} y{sy:.2f} → по стыкам {cut}, x{a[0]:.2f} y{a[1]:.2f} → x{b[0]:.2f} y{b[1]:.2f}'


def make_tile_2pass(src, dst, blend=0.5):
    """Органика с вытянутым рисунком (кора): шов по X, потом по Y — отдельными проходами с плавным весом
    (общий вес max(rx, ry) даёт ступеньки на четвертях)"""
    im = np.asarray(Image.open(src).convert('RGB'))
    s = min(im.shape[:2]); im = im[:s, :s]
    sx, sy = seam_ratio(im)
    f = im.astype(np.float32)
    t = np.abs(np.linspace(-1, 1, s))
    r = np.clip((t - (1 - blend)) / blend, 0, 1); r = r * r * (3 - 2 * r)
    f = f * (1 - r[None, :, None]) + np.roll(f, s // 2, 1) * r[None, :, None]   # по X
    f = f * (1 - r[:, None, None]) + np.roll(f, s // 2, 0) * r[:, None, None]   # по Y
    im = f.clip(0, 255).astype(np.uint8)
    Image.fromarray(im).save(dst, quality=95)
    a = seam_ratio(im)
    return f'{os.path.basename(dst)}: шов x{sx:.2f} y{sy:.2f} → два прохода, x{a[0]:.2f} y{a[1]:.2f}'


def make_tile(src, dst, blend=None, crop=False):
    im = np.asarray(Image.open(src).convert('RGB'))
    s = min(im.shape[:2])
    im = im[:s, :s]
    sx, sy = seam_ratio(im)
    fixed = False
    note = ''
    if crop and max(sx, sy) > SEAM_BAD:
        im, cut = best_crop(im)
        note = f' → обрезка {cut}, x{seam_ratio(im)[0]:.2f} y{seam_ratio(im)[1]:.2f}'
    BLEND_ = blend or BLEND
    if max(seam_ratio(im)) > SEAM_BAD or (crop and max(seam_ratio(im)) > 1.15):
        f = im.astype(np.float32)
        sh = np.roll(f, (s // 2, s // 2), (0, 1))       # у сдвинутой копии шов — в центре, края — непрерывны
        t = np.abs(np.linspace(-1, 1, s))
        r = np.clip((t - (1 - BLEND_)) / BLEND_, 0, 1)  # 0 в середине тайла → 1 у края
        r = r * r * (3 - 2 * r)
        w = np.maximum(r[:, None], r[None, :])[..., None]
        # в центре — оригинал, у края — середина сдвинутой копии (она непрерывна через край); её шов не используется
        out = f * (1 - w) + sh * w
        im = out.clip(0, 255).astype(np.uint8)
        fixed = True
    Image.fromarray(im).save(dst, quality=95)
    sx2, sy2 = seam_ratio(im)
    return f'{os.path.basename(dst)}: шов x{sx:.2f} y{sy:.2f}' + note + (f' → сшит, x{sx2:.2f} y{sy2:.2f}' if fixed else ' — ок')


def preview(paths, dst, tile=False):
    cell = 320
    ims = []
    for p in paths:
        im = Image.open(p)
        if tile:  # 2×2 повтор — швы видно сразу
            im = im.convert('RGB').resize((cell // 2, cell // 2))
            t = Image.new('RGB', (cell, cell))
            for i in range(2):
                for j in range(2):
                    t.paste(im, (i * cell // 2, j * cell // 2))
            im = t
        else:     # карточка на тёмно-зелёной «земле» — видна кайма
            bg = Image.new('RGBA', (cell, cell), (52, 70, 45, 255))
            bg.alpha_composite(im.convert('RGBA').resize((cell, cell)))
            im = bg.convert('RGB')
        ims.append(im)
    sheet = Image.new('RGB', (cell * len(ims), cell), 'white')
    for k, im in enumerate(ims):
        sheet.paste(im, (k * cell, 0))
    sheet.save(dst, quality=90)


if __name__ == '__main__':
    mode, src, out, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    done = []
    for n in names:
        if mode == 'cards':
            d = os.path.join(out, f'Card_{n}.png'); print(cut_card(os.path.join(src, n + '.jpg'), d))
        elif mode == 'slabs':  # плиты: ряды горизонтальные, на вертикальном разрезе — нарисованный стык
            d = os.path.join(out, f'T_{n}.jpg'); print(make_joint_tile(os.path.join(src, n + '.jpg'), d, 'y', joint_line=30))
        elif mode in ('rows_y', 'rows_x'):  # ряды: горизонтальные (обшивка, плиты, черепица) / вертикальные (доски)
            d = os.path.join(out, f'T_{n}.jpg'); print(make_joint_tile(os.path.join(src, n + '.jpg'), d, mode[-1], blend=(0 if n in ('wall_boards_ext', 'roof_shingles', 'wall_board_batten', 'floor_planks_warm') else 0.05),
                joint_line=(14 if n == 'wall_logs_warm' else 0)))
        elif mode == 'organic2':  # кора: два прохода
            d = os.path.join(out, f'T_{n}.jpg'); print(make_tile_2pass(os.path.join(src, n + '.jpg'), d))
        elif mode == 'organic':  # без чёткого узора (побелка, дерево балки): обычная сшивка
            d = os.path.join(out, f'T_{n}.jpg'); print(make_tile(os.path.join(src, n + '.jpg'), d))
        elif mode == 'house':  # узорные материалы: обрезка по периоду + узкое смешивание у края (без «двойных досок»)
            d = os.path.join(out, f'T_{n}.jpg'); print(make_tile(os.path.join(src, n + '.jpg'), d, blend=0.12, crop=True))
        else:
            d = os.path.join(out, f'Ground_{n.replace("ground_", "")}.jpg'); print(make_tile(os.path.join(src, n + '.jpg'), d))
        done.append(d)
    preview(done, os.path.join(os.path.dirname(out.rstrip('/\\')) or '.', f'_preview_{mode}.jpg'), tile=(mode != 'cards'))
