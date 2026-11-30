# Дом v4 (L9.2): ведьмина изба с башней — меньше и уютнее, весь этаж в одном кадре.
# Запуск: python -I Tools/LevelDesign/home_plan_v4.py  →  Concepts/LevelDesign/Home_plan_v4.svg
# Координаты в метрах: x — восток, z — север, (0, 0) — юго-западный угол дома. Числа — в таблицах ниже.
import io, math, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Concepts", "LevelDesign", "Home_plan_v4.svg")
S = 22          # px на метр
HOUSE = (12, 9)                 # корпус, м
TOWER = ((12, 9), 3.5)          # центр и радиус башни (снаружи), северо-восточный угол
DOOR = (4, 6)                   # дверь на юг, x от–до
FRAME = (19, 21)                # кадр у героини: ширина × глубина (15,4 + 5,7), м

# Этажи: (название, [(тип, x0, z0, x1, z1, подпись, цвет)], [(круг: x, z, r, подпись, цвет)])
GROUND = [
    ("rect", 0, 0, 12, 9, "", "#f3e6cf"),
    ("rect", 3.5, 0, 6.5, 4, "чистая зона у входа", "#fff8e8"),
    ("rect", 4, 7.8, 8, 9, "очаг · гримуар в нише", "#d9784a"),
    ("rect", 10, 1, 12, 7.4, "лестница 28° ↑", "#c8b08a"),
    ("rect", 9.5, 7.4, 12, 9, "площадка ↑", "#d8c4a0"),
    ("rect", 0, 4.5, 1, 8.2, "лечебница", "#9cc49a"),
    ("rect", 0.4, 7.2, 3, 8.8, "лавка героини", "#b98c5a"),
    ("rect", 6.8, 0, 9.6, 0.8, "рассада на окне", "#8fbf6a"),
    ("rect", 0, 0.6, 1, 3.4, "сундук · карта леса", "#a88a64"),
]
GROUND_C = [(6, 4.6, 1.6, "котёл · круг года", "#5a4a6a"), (8.8, 7.6, 0.6, "Рябина", "#e0a040")]
UPPER = [
    ("rect", 0, 0, 6, 9, "светёлка-детская (мансарда)", "#efe0c4"),
    ("rect", 0.3, 0.3, 2.6, 2.6, "прялка", "#c9a87a"),
    ("rect", 3.6, 6.4, 5.8, 8.7, "зеркало обличий (Земляника)", "#8fbf6a"),
    ("rect", 6, 7, 9.5, 9, "галерея", "#e8d6b4"),
    ("rect", 9.5, 7.4, 12, 9, "площадка", "#d8c4a0"),
    ("void", 6, 0, 12, 7, "проём в два света над котлом", "#ffffff"),
]
UPPER_C = [(7.6, 8.2, 0.5, "травы Ветреницы над залом", "#9cc4b8")]
CELLAR = [
    ("rect", 0, 0, 6, 9, "погреб Калины", "#c9ccd6"),
    ("rect", 0, 7.6, 3, 9, "алтарь памяти", "#7a8aa8"),
    ("rect", 3.6, 0.3, 5.8, 3, "мастерская", "#9aa0b0"),
    ("rect", 6, 6, 9, 9, "спуск со двора", "#b0a890"),
]

def svg_rect(o, ox, oz, x0, z0, x1, z1, label, col, dash=False, fs=10):
    X = lambda x: ox + x * S
    Z = lambda z: oz - z * S
    st = ' stroke-dasharray="5 3"' if dash else ""
    o.append(f'<rect x="{X(x0):.0f}" y="{Z(z1):.0f}" width="{(x1-x0)*S:.0f}" height="{(z1-z0)*S:.0f}" fill="{col}" stroke="#4a3b2a" stroke-width="1"{st}/>')
    if label:
        o.append(f'<text x="{X((x0+x1)/2):.0f}" y="{Z((z0+z1)/2)+4:.0f}" font-size="{fs}" text-anchor="middle">{label}</text>')

def floor(o, ox, oz, title, items, circles, tower_label, door=True, tower=True):
    o.append(f'<text x="{ox}" y="{oz - (HOUSE[1] + TOWER[1])*S - 14}" font-size="14" font-weight="600">{title}</text>')
    (tx, tz), tr = TOWER
    if tower: o.append(f'<circle cx="{ox+tx*S}" cy="{oz-tz*S}" r="{tr*S}" fill="#e3d3ec" stroke="#4a3b2a" stroke-width="2"/>')
    for kind, x0, z0, x1, z1, label, col in items:
        svg_rect(o, ox, oz, x0, z0, x1, z1, label, col, dash=(kind == "void"), fs=9 if (x1 - x0) < 3 else 10)
    if tower: o.append(f'<text x="{ox+tx*S+10}" y="{oz-tz*S-tr*S+16}" font-size="10" text-anchor="middle">{tower_label}</text>')
    for x, z, r, label, col in circles:
        o.append(f'<circle cx="{ox+x*S}" cy="{oz-z*S}" r="{r*S}" fill="{col}" fill-opacity="0.55" stroke="#333"/>')
        o.append(f'<text x="{ox+x*S}" y="{oz-z*S+r*S+12}" font-size="9" text-anchor="middle">{label}</text>')
    o.append(f'<rect x="{ox}" y="{oz-HOUSE[1]*S}" width="{HOUSE[0]*S}" height="{HOUSE[1]*S}" fill="none" stroke="#2b2118" stroke-width="3"/>')
    if door:
        o.append(f'<line x1="{ox+DOOR[0]*S}" y1="{oz}" x2="{ox+DOOR[1]*S}" y2="{oz}" stroke="#f3e6cf" stroke-width="5"/>')
        o.append(f'<text x="{ox+(DOOR[0]+DOOR[1])/2*S}" y="{oz+14}" font-size="10" text-anchor="middle">дверь 2 м ↓ юг</text>')

def main():
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 1180" width="1100" height="1180" font-family="Segoe UI, Arial, sans-serif">',
         '<rect width="1100" height="1180" fill="#faf6ee"/>',
         '<text x="20" y="30" font-size="18" font-weight="600">Дом v4 — ведьмина изба с башней (предложение)</text>',
         f'<text x="20" y="50" font-size="11" fill="#555">Корпус {HOUSE[0]} × {HOUSE[1]} м + башня Ø {TOWER[1]*2:.0f} м. 1 клетка = 1 м. Север вверху; камера смотрит на северо-восток — видны южный и западный фасады</text>']
    # Сетка-подложка
    floor(o, 40, 560, "1-й этаж: зал-очаг (весь этаж — один кадр)", GROUND, GROUND_C, "кладовая")
    floor(o, 400, 560, "Мансарда (+3,4 м): светёлка, галерея", UPPER, UPPER_C, "кабинет Омелы, круглое окно", door=False)
    floor(o, 760, 560, "Погреб (−2,8 м): Калина", CELLAR, [], "", door=False, tower=False)
    # Кадр камеры для масштаба
    fx, fz = 40 + 6 * S, 560 - 4.6 * S
    o.append(f'<rect x="{fx - FRAME[0]/2*S}" y="{fz - 15.4*S}" width="{FRAME[0]*S}" height="{FRAME[1]*S}" fill="none" stroke="#b03030" stroke-dasharray="6 4" opacity="0.5"/>')
    o.append(f'<text x="{fx - FRAME[0]/2*S + 4}" y="{fz + 5.7*S - 6}" font-size="10" fill="#b03030">кадр 19 × 21 м от героини у котла</text>')
    # Участок
    ox, oz = 40, 1120
    PW, PD = 26, 20
    o.append(f'<text x="{ox}" y="{oz - PD*S/2 - 30}" font-size="14" font-weight="600">Участок {PW} × {PD} м (масштаб 1:2)</text>')
    s2 = S / 2
    def R(x0, z0, x1, z1, label, col, fs=9):
        o.append(f'<rect x="{ox+x0*s2:.0f}" y="{oz-z1*s2:.0f}" width="{(x1-x0)*s2:.0f}" height="{(z1-z0)*s2:.0f}" fill="{col}" stroke="#4a3b2a"/>')
        if label: o.append(f'<text x="{ox+(x0+x1)/2*s2:.0f}" y="{oz-(z0+z1)/2*s2+3:.0f}" font-size="{fs}" text-anchor="middle">{label}</text>')
    def C(x, z, r, label, col):
        o.append(f'<circle cx="{ox+x*s2}" cy="{oz-z*s2}" r="{r*s2}" fill="{col}" stroke="#4a3b2a"/>')
        if label: o.append(f'<text x="{ox+x*s2}" y="{oz-z*s2-r*s2-3}" font-size="9" text-anchor="middle">{label}</text>')
    R(0, 0, PW, PD, "", "#cfe0b4")
    hx, hz = 5, 7
    R(hx, hz, hx + 12, hz + 9, "дом", "#e7cfa4", 11)
    C(hx + 12, hz + 9, 3.5, "башня", "#d6c3e2")
    R(hx + 3.5, hz - 2, hx + 6.5, hz, "крыльцо", "#bfa98a")
    R(hx + 4.2, 0, hx + 5.8, hz - 2, "", "#d8c9a8")
    o.append(f'<text x="{ox+(hx+5)*s2}" y="{oz+12}" font-size="9" text-anchor="middle">калитка ↓ (кольцевая тропа опушки)</text>')
    R(19, 2, 25, 9, "огород Земляники", "#a6c97a")
    C(22, 11.5, 1.4, "родник Ветреницы", "#8cc0dc")
    C(18.5, 1.6, 0.8, "улей", "#e0b860")
    C(22.5, 16.5, 2.4, "круг обряда · могила Рябины", "#d9c8e8")
    R(hx + 6, hz + 9, hx + 9, hz + 11, "погреб ↓", "#a9a9b8")
    R(0.5, 9, 3.5, 15, "дровник", "#b99a70")
    R(0.5, 2, 3.5, 6, "сушка трав", "#d6c48a")
    o.append(f'<rect x="{ox}" y="{oz-PD*s2}" width="{PW*s2}" height="{PD*s2}" fill="none" stroke="#7a5a32" stroke-width="2" stroke-dasharray="3 2"/>')
    # Легенда справа от участка
    notes = [
        "Почему так:",
        "• Весь 1-й этаж (12 × 9) помещается в кадр 19 × 21 м — дом виден целиком, без коридоров и стен-перегородок.",
        "• Сердце — котёл в «круге года» посреди зала, очаг с гримуаром у северной стены (вверху экрана, всегда виден).",
        "• Лестница — вдоль восточной стены, в глубину; площадка на северо-востоке ведёт в башню и на галерею.",
        "• Зал в два света: с мансарды видно котёл и огонь внизу; над залом — пучки трав Ветреницы.",
        "• Башня (СВ, вверху экрана) — силуэт ведьминого дома, не закрывает двор (К1): внизу кладовая, наверху кабинет Омелы.",
        "• Погреб Калины — со двора: каменная арка у задней стены, холодный свет из щели.",
        "• Фасады к камере — юг и запад: дверь, крыльцо, фонарь, корни, окна сестёр (Д14).",
    ]
    for i, t in enumerate(notes):
        o.append(f'<text x="400" y="{860 + i*20}" font-size="11"{" font-weight=" + chr(34) + "600" + chr(34) if i == 0 else ""}>{t}</text>')
    o.append('</svg>')
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o))
    print("ok:", os.path.normpath(OUT))

main()
