# Дом v5 (L9.3): дом в пне — круглая комната Ø 10 м, полати, пристройка, погреб в корнях. Ковен — вариант B (WITCHES.md).
# Запуск: python -I Tools/LevelDesign/home_plan_v5.py  →  Concepts/LevelDesign/Home_plan_v5.svg
# Координаты в метрах от центра пня: x — восток, z — север. Углы — от востока против часовой (90° — север).
# Камера смотрит на северо-восток: «вверху экрана» = северо-восток (45°), ближняя к камере дуга — 135°…315°.
import io, math, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Concepts", "LevelDesign", "Home_plan_v5.svg")
S = 30                      # px на метр (комната)
R_IN, R_OUT = 5.0, 6.0      # комната Ø 10, пень Ø 12 (кора ~1 м)
FLOOR_Y = 0.45              # пол над землёй (корни), 3 ступени по 0,15
DOOR = (270, 1.8)           # угол, ширина проёма, м
ANNEX = (0, 5.0, 4.5, 1.8)  # пристройка: угол, ширина × глубина снаружи, дверь, м
POLATI = (10, 85, 3.0, 2.6) # дуга от–до (°), глубина, высота пола, м (глубина 3: с отступом агента 0,5 остаётся 2 м)
FRAME = (19, 21)            # кадр у героини (15,4 вперёд + 5,7 назад) × 19

# Места: (угол, r, подпись, цвет, размер-круг)
INSIDE = [
    (95, 4.3, "камин · котёл · гримуар в нише", "#d9784a", 1.3),
    (100, 2.9, "Рябина", "#e0a040", 1.1),
    (157, 4.4, "полки, лечебница", "#9cc49a", 0.9),
    (200, 4.4, "окно: рассада (Земляника)", "#8fbf6a", 0.9),
    (232, 4.2, "стол: дневник (пролог)", "#b98c5a", 0.8),
    (312, 4.3, "сундук · карта леса", "#a88a64", 0.8),
    (40, 4.0, "под полатями: кровать героини", "#c9a0a0", 0.9),
    (77, 4.5, "", "#c8b08a", 0.5),
    (130, 3.4, "люк ↓ погреб", "#7a8aa8", 0.6),
]
CENTER = (0, 0, "круглый ковёр — «круг года», середина свободна", "#e9d9a8", 1.8)

def P(a, r):
    t = math.radians(a)
    return r * math.cos(t), r * math.sin(t)

def main():
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 860" width="1180" height="860" font-family="Segoe UI, Arial, sans-serif">',
         '<rect width="1180" height="860" fill="#faf6ee"/>',
         '<text x="20" y="30" font-size="18" font-weight="600">Дом v5 — дом в пне (L9.3)</text>',
         '<text x="20" y="50" font-size="11" fill="#555">Пень Ø 12 м, комната Ø 10 м, пол +0,45 м. Север вверху; камера смотрит на северо-восток (↗). 1 клетка = 1 м</text>']
    cx, cz = 330, 430
    X = lambda x: cx + x * S
    Z = lambda z: cz - z * S
    for g in range(-9, 10):
        o.append(f'<line x1="{X(g)}" y1="{Z(-9)}" x2="{X(g)}" y2="{Z(9)}" stroke="#000" stroke-opacity="0.05"/>')
        o.append(f'<line x1="{X(-9)}" y1="{Z(g)}" x2="{X(11)}" y2="{Z(g)}" stroke="#000" stroke-opacity="0.05"/>')
    # Кадр у героини в центре комнаты
    fw, fd = FRAME
    o.append(f'<g transform="rotate(-45 {X(0)} {Z(0)})"><rect x="{X(-fw/2)}" y="{Z(15.4)}" width="{fw*S}" height="{fd*S}" fill="none" stroke="#b03030" stroke-dasharray="6 4" opacity="0.45"/></g>')
    o.append(f'<text x="{X(5.5)}" y="{Z(-8.6)}" font-size="10" fill="#b03030">кадр 19 × 21 м от героини в центре (повёрнут к ↗)</text>')
    # Пристройка
    a, w, d, dw = ANNEX
    ax0, ax1 = R_OUT - 0.6, R_OUT - 0.6 + d
    o.append(f'<rect x="{X(ax0)}" y="{Z(w/2)}" width="{d*S}" height="{w*S}" fill="#e3d3ec" stroke="#4a3b2a" stroke-width="2"/>')
    o.append(f'<text x="{X((ax0+ax1)/2 + 0.3)}" y="{Z(0.4)}" font-size="11" text-anchor="middle">пристройка</text>')
    o.append(f'<text x="{X((ax0+ax1)/2 + 0.3)}" y="{Z(-0.3)}" font-size="10" text-anchor="middle">кабинет Омелы</text>')
    o.append(f'<text x="{X((ax0+ax1)/2 + 0.3)}" y="{Z(-0.9)}" font-size="9" text-anchor="middle" fill="#555">стол обряда</text>')
    # Пень (кора) и комната
    o.append(f'<circle cx="{X(0)}" cy="{Z(0)}" r="{R_OUT*S}" fill="#8a6a4a" stroke="#4a3b2a" stroke-width="2"/>')
    o.append(f'<circle cx="{X(0)}" cy="{Z(0)}" r="{R_IN*S}" fill="#f3e6cf" stroke="#4a3b2a"/>')
    # Ближняя к камере дуга (опускается до цоколя, Д19)
    def arc(a0, a1, r, **kw):
        x0, z0 = P(a0, r); x1, z1 = P(a1, r)
        large = 1 if (a1 - a0) % 360 > 180 else 0
        attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        return f'<path d="M {X(x0)} {Z(z0)} A {r*S} {r*S} 0 {large} 0 {X(x1)} {Z(z1)}" {attrs}/>'
    o.append(arc(135, 315, R_IN + 0.5, fill="none", stroke="#f0c060", stroke_width="8", opacity="0.7"))
    lx, lz = P(225, R_OUT + 0.9)
    o.append(f'<text x="{X(lx)}" y="{Z(lz)}" font-size="10" text-anchor="end" fill="#8a6a10">ближняя дуга 135–315°: цоколь 0,64 м (Д19)</text>')
    # Полати
    p0, p1, pd, ph = POLATI
    pts = [P(a_, R_IN) for a_ in range(p0, p1 + 1, 5)] + [P(a_, R_IN - pd) for a_ in range(p1, p0 - 1, -5)]
    o.append('<polygon points="' + " ".join(f"{X(x):.0f},{Z(z):.0f}" for x, z in pts) + '" fill="#c8b08a" fill-opacity="0.55" stroke="#6a4a2a" stroke-dasharray="5 3"/>')
    for i, t in enumerate(["полати +2,6 м (стремянка у камина)", "наверху: травы Ветреницы, прялка, зеркало Земляники"]):
        o.append(f'<text x="{X(R_OUT + 0.4)}" y="{Z(6.6) + i*14}" font-size="10">{t}</text>')
    lx_, lz_ = P(45, R_IN); o.append(f'<line x1="{X(lx_)}" y1="{Z(lz_)}" x2="{X(R_OUT + 0.3)}" y2="{Z(6.6)}" stroke="#6a4a2a" stroke-width="1"/>')
    # Дверь и крыльцо
    da, dw_ = DOOR
    half = math.degrees(dw_ / 2 / R_IN)
    o.append(arc(da - half, da + half, R_IN + 0.5, fill="none", stroke="#f3e6cf", stroke_width="34"))
    o.append(f'<rect x="{X(-1.5)}" y="{Z(-R_OUT)}" width="{3*S}" height="{2.2*S}" fill="#bfa98a" stroke="#4a3b2a"/>')
    o.append(f'<text x="{X(0)}" y="{Z(-R_OUT-1.2)}" font-size="10" text-anchor="middle">крыльцо на корнях, 3 ступени · дверь 1,8 м ↓ юг</text>')
    o.append(f'<rect x="{X(-0.9)}" y="{Z(-R_IN+3)}" width="{1.8*S}" height="{3*S}" fill="#fff8e8" fill-opacity="0.7" stroke="#b0a070" stroke-dasharray="3 2"/>')
    o.append(f'<text x="{X(0)}" y="{Z(-R_IN+1.6)}" font-size="9" text-anchor="middle">свободно 3 м</text>')
    # Котёл в корнях снаружи у двери
    kx, kz = 2.2, -R_OUT - 0.4
    o.append(f'<circle cx="{X(kx)}" cy="{Z(kz)}" r="{0.6*S}" fill="#5a4a6a"/>')
    o.append(f'<text x="{X(kx)+22}" y="{Z(kz)+4}" font-size="9">ниша в корнях: котёл-примета (декор)</text>')
    # Центр и места
    x_, z_, lab, col, r_ = CENTER
    o.append(f'<circle cx="{X(x_)}" cy="{Z(z_)}" r="{r_*S}" fill="{col}" stroke="#a08850"/>')
    o.append(f'<text x="{X(0)}" y="{Z(0)+4}" font-size="10" text-anchor="middle">{lab.split(" — ")[0]}</text>')
    o.append(f'<text x="{X(0)}" y="{Z(0)+17}" font-size="9" text-anchor="middle" fill="#555">середина свободна</text>')
    for a_, r, lab, col, rr in INSIDE:
        x, z = P(a_, r)
        o.append(f'<circle cx="{X(x)}" cy="{Z(z)}" r="{rr*S/2}" fill="{col}" stroke="#333"/>')
        left = x < 0 or a_ in (95, 100)                                   # Подписи у камина — влево, чтобы не налезали на полати
        if lab: o.append(f'<text x="{X(x) + (-14 if left else 14)}" y="{Z(z)+4}" font-size="10" text-anchor="{"end" if left else "start"}">{lab}</text>')
    # Погреб под северо-западом
    o.append(arc(105, 175, 3.8, fill="none", stroke="#7a8aa8", stroke_width="3", stroke_dasharray="4 3"))
    gx, gz = P(140, 2.4)
    o.append(f'<text x="{X(gx)}" y="{Z(gz)}" font-size="9" fill="#4a5a78" text-anchor="middle">погреб в корнях −2,6 м: алтарь Калины</text>')
    # Стрелка камеры
    o.append(f'<line x1="{X(-8)}" y1="{Z(-8)}" x2="{X(-6)}" y2="{Z(-6)}" stroke="#b03030" stroke-width="2"/>')
    o.append(f'<text x="{X(-8.4)}" y="{Z(-8.3)}" font-size="10" fill="#b03030">камера ↗</text>')
    # Участок (справа, 1:2)
    ox, oz, s2 = 760, 470, S / 3
    PW, PD = 30, 24
    o.append(f'<text x="{ox}" y="{oz - PD*s2/2 - 18}" font-size="14" font-weight="600">Участок {PW} × {PD} м (масштаб 1:3)</text>')
    def R(x0, z0, x1, z1, lab, col):
        o.append(f'<rect x="{ox+(x0+PW/2)*s2:.0f}" y="{oz-(z1)*s2:.0f}" width="{(x1-x0)*s2:.0f}" height="{(z1-z0)*s2:.0f}" fill="{col}" stroke="#4a3b2a"/>')
        if lab: o.append(f'<text x="{ox+((x0+x1)/2+PW/2)*s2:.0f}" y="{oz-(z0+z1)/2*s2+3:.0f}" font-size="9" text-anchor="middle">{lab}</text>')
    def C(x, z, r, lab, col):
        o.append(f'<circle cx="{ox+(x+PW/2)*s2:.0f}" cy="{oz-z*s2:.0f}" r="{r*s2:.0f}" fill="{col}" stroke="#4a3b2a"/>')
        if lab: o.append(f'<text x="{ox+(x+PW/2)*s2:.0f}" y="{oz-z*s2-r*s2-3:.0f}" font-size="9" text-anchor="middle">{lab}</text>')
    R(-PW/2, -PD/2, PW/2, PD/2, "", "#cfe0b4")
    hx, hz = 2, 1
    R(hx + 5.4, hz - 2.5, hx + 9.9, hz + 2.5, "", "#e3d3ec")
    C(hx, hz, 6, "", "#8a6a4a"); C(hx, hz, 5, "пень", "#e7cfa4")
    R(hx - 1.5, hz - 8.2, hx + 1.5, hz - 6, "", "#bfa98a")
    R(-13.5, -4, -7.5, 3, "огород", "#a6c97a")
    C(-9.5, 7.5, 1.2, "колодец", "#8cc0dc")
    for i in range(7):
        a_ = math.radians(120 + i * 20); C(-6 + 4.2 * math.cos(a_), 6 + 4.2 * math.sin(a_), 0.45, "", "#9a9aa8")
    C(-6, 6, 0.6, "круг камней · могила Рябины", "#d9c8e8")
    C(-11, -8, 0.7, "улей", "#e0b860")
    R(-4.6, -PD/2 - 0.3, -1.6, -PD/2 + 0.3, "калитка", "#7a5a32")
    o.append(f'<polyline points="{ox+(-3.1+PW/2)*s2:.0f},{oz+PD/2*s2:.0f} {ox+(hx+PW/2)*s2:.0f},{oz-(hz-8.2)*s2:.0f}" stroke="#d8c9a8" stroke-width="6" fill="none"/>')
    o.append(f'<text x="{ox}" y="{oz + PD*s2/2 + 18}" font-size="10" fill="#555">Высокое (обломанный край пня 6–7 м, конус 8 м) — к северо-востоку; двор — к западу и югу (К1, Д13)</text>')
    o.append('</svg>')
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o))
    print("ok:", os.path.normpath(OUT))

main()
