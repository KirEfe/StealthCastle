"""Чистка текстуры сгенерированной модели (Tripo / Meshy): снять запечённый свет и подтянуть цвета к концепту.

    python -I Tools/Textures/fix_generated_texture.py <basecolor> <концепт.png> <выход.png> [сила_снятия_света 0..1]

1. Снятие света: яркость делится на её размытую копию (крупные тени и блики уходят, мелкий рисунок остаётся).
   Размытие — только по занятым пикселям развёртки (нормированная свёртка), чтобы чёрный фон между кусками не темнил края.
2. Перенос цвета (Рейнхард, в Lab): среднее и разброс каждого канала текстуры приводятся к пикселям фигуры на концепте.
Концепт — с прозрачным или белым фоном (фон отбрасывается).
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage


def rgb_to_lab(rgb):
    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    lin = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ m.T / np.array([0.95047, 1.0, 1.08883])
    fx, fy, fz = f(xyz[..., 0]), f(xyz[..., 1]), f(xyz[..., 2])
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def lab_to_rgb(lab):
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200

    def finv(t):
        return np.where(t ** 3 > 0.008856, t ** 3, (t - 16 / 116) / 7.787)
    xyz = np.stack([finv(fx), finv(fy), finv(fz)], -1) * np.array([0.95047, 1.0, 1.08883])
    m = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    lin = np.clip(xyz @ m.T, 0, 1)
    return np.where(lin > 0.0031308, 1.055 * lin ** (1 / 2.4) - 0.055, 12.92 * lin)


def main():
    src, concept, out = sys.argv[1:4]
    strength = float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
    tex = np.asarray(Image.open(src).convert("RGB")).astype(float) / 255
    used = tex.max(-1) > 0.02  # Пиксели развёртки (фон — почти чёрный)

    # 1. Снятие крупного света
    lum = tex @ np.array([0.2126, 0.7152, 0.0722])
    sigma = tex.shape[0] / 48
    num = ndimage.gaussian_filter(lum * used, sigma)
    den = ndimage.gaussian_filter(used.astype(float), sigma)
    low = num / np.maximum(den, 1e-4)
    target = lum[used].mean()
    gain = np.where(used, (target / np.maximum(low, 0.02)) ** strength, 1.0)
    flat = np.clip(tex * np.clip(gain, 0.4, 2.5)[..., None], 0, 1)

    # 2. Цвета — к концепту
    c = Image.open(concept).convert("RGBA")
    ca = np.asarray(c).astype(float) / 255
    fg = (ca[..., 3] > 0.5) & (ca[..., :3].min(-1) < 0.93)
    ref = rgb_to_lab(ca[..., :3][fg])
    lab = rgb_to_lab(flat)
    m_src, s_src = lab[used].mean(0), lab[used].std(0) + 1e-6
    m_ref, s_ref = ref.mean(0), ref.std(0)
    lab_new = (lab - m_src) / s_src * s_ref + m_ref
    rgb = lab_to_rgb(lab_new)
    rgb[~used] = tex[~used]
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(out)
    print("lab src", np.round(m_src, 1), np.round(s_src, 1), "ref", np.round(m_ref, 1), np.round(s_ref, 1))


if __name__ == "__main__":
    main()
