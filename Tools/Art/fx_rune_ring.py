"""Текстура кольца рун для печати ниши камина (FX_NicheWard). Белые знаки на чёрном -> RGBA (альфа = яркость),
цвет задаёт частица. Знаки — «резы»: стойка + ветви, чуть неровные (рука, не шрифт). Запуск: python -I fx_rune_ring.py <out.png>"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 1024; R_OUT, R_IN = 0.46, 0.33; N = 14; SEED = 7
rnd = random.Random(SEED)
img = Image.new("L", (S, S), 0); d = ImageDraw.Draw(img)
c = S / 2
def wob(r, a):  # неровная линия круга
    return r * S * (1 + 0.006 * math.sin(a * 7 + 1.3))
for rr, w in ((R_OUT, 7), (R_IN, 6), (R_OUT - 0.018, 2)):
    pts = [(c + wob(rr, a) * math.cos(a), c + wob(rr, a) * math.sin(a)) for a in [i / 360 * 2 * math.pi for i in range(361)]]
    d.line(pts, fill=255, width=w, joint="curve")
# знаки между кругами
mid = (R_OUT + R_IN) / 2 * S; h = (R_OUT - R_IN) * S * 0.62
STROKES = [((0, -1), (0, 1))]
for k in range(N):
    a = k / N * 2 * math.pi
    ca, sa = math.cos(a), math.sin(a)
    tx, ty = -sa, ca          # касательная
    nx, ny = ca, sa           # нормаль (вдоль знака)
    ox, oy = c + mid * ca, c + mid * sa
    def P(u, v):  # u вдоль касательной, v вдоль нормали, в долях h/2
        return (ox + (u * tx + v * nx) * h / 2 + rnd.uniform(-2, 2), oy + (u * ty + v * ny) * h / 2 + rnd.uniform(-2, 2))
    strokes = [((0, -1), (0, 1))]
    kind = rnd.randrange(6)
    if kind == 0: strokes += [((0, -0.4), (0.6, -1)), ((0, -0.4), (-0.6, -1))]
    elif kind == 1: strokes += [((0, 0), (0.6, -0.6)), ((0.6, -0.6), (0, -1))]
    elif kind == 2: strokes += [((-0.6, 0.3), (0.6, -0.3))]
    elif kind == 3: strokes += [((0, 0.2), (0.55, 0.8)), ((0, -0.2), (0.55, -0.8))]
    elif kind == 4: strokes = [((-0.5, -1), (-0.5, 1)), ((0.5, -1), (0.5, 1)), ((-0.5, -0.6), (0.5, 0.6))]
    else: strokes += [((0, -1), (0.55, -0.5)), ((0.55, -0.5), (0, 0)), ((0, 0), (0.55, 0.5))]
    for (u0, v0), (u1, v1) in strokes:
        d.line([P(u0, v0), P(u1, v1)], fill=255, width=9)
    # точка-засечка у внутреннего круга
    px, py = P(0, -1.45); d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=255)
glow = img.filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, int(v * 1.6)))
core = img.filter(ImageFilter.GaussianBlur(1.2))
lum = ImageChops.add(core, glow.point(lambda v: int(v * 0.55)))
out = Image.merge("RGBA", (Image.new("L", (S, S), 255),) * 3 + (lum,))
out.save(sys.argv[1])
print("ok", sys.argv[1])
