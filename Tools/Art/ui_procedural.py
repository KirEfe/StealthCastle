# Процедурные спрайты HUD (блок 3, 06 §7.1): то, что генератор картинок рисует плохо или что должно тянуться.
#   UI_LowManaFog.png  — туман по краям экрана (02 §16 п. 2): бирюзово-серые клубы, центр прозрачный. Растягивается на весь экран.
#   UI_SpeechBack.png  — тёмная полупрозрачная подложка реплик (п. 7), мягкие края; 9-срез (бордюр 48 px).
#   UI_Dot.png         — точка цены дара (п. 4), мягкий край; цвет задаёт Image.
# Запуск: python -I Tools/Art/ui_procedural.py <папка Assets/Art/UI/Hud>
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(7)


def fbm(h, w, octaves=5, base=6):
    acc = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((n + 1, int(n * w / h) + 2)).astype(np.float32)
        g = np.array(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        acc += g * amp; tot += amp; amp *= 0.5
    return acc / tot


# 1) Туман по краям: расстояние до края (эллипс) + шум → клубы. Цвет — как у FX_FogPuffs (бирюзово-серый)
W, H = 1024, 576
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
nx, ny = (x / W - 0.5) * 2, (y / H - 0.5) * 2
r = np.sqrt((nx * 0.92) ** 2 + (ny * 1.0) ** 2)           # 0 центр, ~1.3 углы
n = fbm(H, W)
edge = np.clip((r - 0.55 + (n - 0.5) * 0.55) / 0.55, 0, 1)
edge = edge ** 1.4
a = ndimage.gaussian_filter(edge, 3)
lum = 0.55 + 0.45 * fbm(H, W, 4, 4)                        # светлые и тёмные клубы
col = np.stack([0.42 + 0.20 * lum, 0.56 + 0.22 * lum, 0.58 + 0.20 * lum], -1)
img = np.dstack([col * 255, np.clip(a * 0.92, 0, 1) * 255]).astype(np.uint8)
Image.fromarray(img, "RGBA").save(os.path.join(out, "UI_LowManaFog.png"))

# 2) Подложка реплик: скруглённый прямоугольник с мягким краем, тёплый тёмный (чернила), альфа 0,86: проект в линейном цвете — полупрозрачное тёмное выглядит слабее
S, B = 256, 48
y, x = np.mgrid[0:S, 0:S].astype(np.float32)
d = np.maximum(np.abs(x - S / 2 + 0.5) - (S / 2 - B), 0) ** 2 + np.maximum(np.abs(y - S / 2 + 0.5) - (S / 2 - B), 0) ** 2
d = np.sqrt(d)
a = np.clip(1 - (d - 8) / (B - 10), 0, 1) ** 1.6
img = np.zeros((S, S, 4), np.uint8)
img[..., 0], img[..., 1], img[..., 2] = 26, 20, 16
img[..., 3] = (a * 0.86 * 255).astype(np.uint8)
Image.fromarray(img, "RGBA").save(os.path.join(out, "UI_SpeechBack.png"))

# 3) Точка: белый круг с мягким краем и тёмной обводкой-чернилами
S = 64
y, x = np.mgrid[0:S, 0:S].astype(np.float32)
r = np.hypot(x - S / 2 + 0.5, y - S / 2 + 0.5)
fill = np.clip((22 - r) / 2.0, 0, 1)
ring = np.clip((27 - r) / 2.0, 0, 1)
rgb = np.ones((S, S, 3), np.float32) * fill[..., None] + np.array([0.16, 0.11, 0.07]) * (1 - fill[..., None])
img = np.dstack([rgb * 255, ring * 255]).astype(np.uint8)
Image.fromarray(img, "RGBA").save(os.path.join(out, "UI_Dot.png"))
print("ok", out)
