"""План дома рода и участка (L9) — схема этажей и двора для левел-дизайна и концепт-арта.

python -I Tools/LevelDesign/home_plan.py Concepts/LevelDesign/Home_plan.svg

Метрики — LEVEL_DESIGN_RULES.md, раздел «Дом и участок (L9)» → «Метрики комнат» (по тестовой сцене Isometric3D_RoomGym).
Дом 23 × 16 м: x — восток 0..23, z — север 0..16, дверь на юге (x 13). Участок 44 × 32 м, центр (0, 0).
"""
import sys
from xml.sax.saxutils import escape

W, D = 23, 16
ROOM_COL = {"ghost": "#f3e3c3", "hub": "#e8d2a6", "stair": "#d6ccbb", "story": "#e6dcef", "cellar": "#c9c4bd", "attic": "#efe6d2"}

# (x, z, ширина, глубина, вид, название, кто/что)
FLOORS = [
    ("1-й этаж — «жизнь и дело» (частое — здесь)", [
        (0, 0, 10, 7, "ghost", "Мастерская 10×7", "5 Чемерица · верстак у северной стены"),
        (0, 7, 10, 9, "ghost", "Горница 10×9", "1 Рябина · камин; лавка-постель; стена рода"),
        (10, 0, 6, 9.5, "hub", "Сени 6×9,5", "свободно 4 м от двери; 11 Подорожница · карта на западной стене; дневник — у восточной"),
        (10, 9.5, 6, 6.5, "stair", "Лестничный зал", "П-образная лестница"),
        (16, 0, 7, 7, "ghost", "Кухня 7×7", "7 Душица · котёл; 3 Купава · рукомойник"),
        (16, 7, 7, 9, "hub", "Кладовая 7×9", "сундук; спуск в погреб у восточной стены, верх — в глубине"),
    ], [((14.5, 9.5), (14.5, 12.9), "1-й марш"), ((11.5, 12.9), (11.5, 9.5), "2-й марш")], [(21.7, 12.3, "спуск в погреб")],
        [(0, 3.5, "W"), (0, 11.5, "W"), (5, 0, "S"), (19.5, 0, "S")], (13, 0)),
    ("2-й этаж — «ум и забота»", [
        (0, 0, 10, 7, "ghost", "Библиотека 10×7", "8 Фиалка · кресло у окна"),
        (0, 7, 10, 9, "ghost", "Кабинет 10×9", "12 Омела · стол обряда"),
        (10, 0, 6, 9.5, "hub", "Галерея 6×9,5", "выход с лестницы в середину этажа"),
        (10, 9.5, 6, 6.5, "stair", "Лестничный зал", "те же марши — на чердак"),
        (16, 0, 7, 7, "ghost", "Светлица 7×7", "10 Медуница · лечебница"),
        (16, 7, 7, 9, "story", "Детская 7×9", "комната героини: потом её спальня"),
    ], [((14.5, 9.5), (14.5, 12.9), "на чердак"), ((11.5, 12.9), (11.5, 9.5), "")], [],
        [(0, 3.5, "W"), (0, 11.5, "W"), (5, 0, "S"), (19.5, 0, "S")], None),
    ("Чердак-мансарда — «дыхание»", [
        (0, 3, 10, 10, "attic", "Сушильня 10×10", "4 Ветреница · травы на верёвках"),
        (10, 3, 6, 6.5, "attic", "Выход с лестницы", ""),
        (16, 3, 7, 10, "attic", "Старьё 7×10", "6 Белена · зеркало; прялка (пролог)"),
    ], [], [], [(0, 8, "W"), (5, 3, "S"), (19.5, 3, "S"), (23, 8, "E")], None),
    ("Погреб — «память и корни»", [
        (16, 0, 7, 16, "cellar", "Погреб 7×16", "9 Калина · алтарь у северной стены (юг закрывает земля двора); под кухней и кладовой"),
    ], [((21.7, 12.5), (21.7, 5.7), "из кладовой")], [], [(19.5, 0, "S")], None),
]

S = 14            # px на метр (этажи)
P = 9.5           # px на метр (участок)
PW, PD = 22, 16   # половины участка 44 × 32


def floor_svg(ox, oy, title, rooms, stairs, notes, windows, door):
    X = lambda x: ox + x * S
    Y = lambda z: oy + (D - z) * S
    body = [f'<text x="{ox}" y="{oy - 10}" font-size="15" font-weight="600">{escape(title)}</text>']
    labels = []
    if "Чердак" in title:  # скаты: проходимо там, где высота ≥ 2 м
        body.append(f'<rect x="{X(0)}" y="{Y(D)}" width="{W*S}" height="{D*S}" fill="#d9d1c2"/>')
        body.append(f'<text x="{X(0.3)}" y="{Y(15)}" font-size="10" fill="#666">скат (ниже 2 м)</text>')
        body.append(f'<text x="{X(0.3)}" y="{Y(0.9)}" font-size="10" fill="#666">скат (ниже 2 м)</text>')
    for x, z, w, d, kind, name, who in rooms:
        body.append(f'<rect x="{X(x)}" y="{Y(z + d)}" width="{w*S}" height="{d*S}" fill="{ROOM_COL[kind]}" stroke="#3b2f2f" stroke-width="2"/>')
        labels.append(f'<text x="{X(x + 0.25)}" y="{Y(z + d) + 15}" font-size="12" font-weight="700">{escape(name)}</text>')
        line, ly = "", Y(z + d) + 29
        for wd in who.split(" "):
            if line and len(line) + len(wd) > max(8, int(w * 2.4)):
                labels.append(f'<text x="{X(x + 0.25)}" y="{ly}" font-size="10.5" fill="#5a3d1e">{escape(line)}</text>'); ly += 12; line = ""
            line += ("" if not line else " ") + wd
        if line:
            labels.append(f'<text x="{X(x + 0.25)}" y="{ly}" font-size="10.5" fill="#5a3d1e">{escape(line)}</text>')
    if any(r[4] == "stair" for r in rooms) and stairs:  # Площадка П-образной лестницы (1,8 м)
        body.append(f'<rect x="{X(10.2)}" y="{Y(15.4)}" width="{5.6*S}" height="{2.5*S}" fill="#cbbfa8" stroke="#3b2f2f" stroke-dasharray="4 3"/>')
        labels.append(f'<text x="{X(10.4)}" y="{Y(15.4) + 12}" font-size="9.5" fill="#5a3d1e">площадка 1,8 м</text>')
    for (a, b, label) in stairs:
        z0, z1 = min(a[1], b[1]), max(a[1], b[1])
        body.append(f'<rect x="{X(a[0] - 1.25)}" y="{Y(z1)}" width="{2.5*S}" height="{(z1-z0)*S}" fill="url(#steps)" stroke="#3b2f2f"/>')
        body.append(f'<line x1="{X(a[0])}" y1="{Y(a[1])}" x2="{X(b[0])}" y2="{Y(b[1])}" stroke="#a03020" stroke-width="2.5" marker-end="url(#arr)"/>')
        labels.append(f'<text x="{X(a[0] + 1.4)}" y="{Y((z0+z1)/2)}" font-size="10" fill="#a03020">{escape(label)}</text>')
    for (x, z, label) in notes:
        body.append(f'<rect x="{X(x)-6}" y="{Y(z)-6}" width="12" height="12" fill="#3b2f2f"/>')
        labels.append(f'<text x="{X(x)+9}" y="{Y(z)+4}" font-size="10">{escape(label)}</text>')
    for (x, z, side) in windows:  # окна на видимых камерой фасадах: ночью горят, когда сестра дома (Д14)
        if side in "SN":
            body.append(f'<rect x="{X(x)-12}" y="{Y(z)-3}" width="24" height="6" fill="#f2c14e" stroke="#7a5a10"/>')
        else:
            body.append(f'<rect x="{X(x)-3}" y="{Y(z)-12}" width="6" height="24" fill="#f2c14e" stroke="#7a5a10"/>')
    if door:
        body.append(f'<rect x="{X(door[0])-14}" y="{Y(door[1])-4}" width="28" height="8" fill="#7a4a20"/>')
        labels.append(f'<text x="{X(door[0])-12}" y="{Y(door[1])+18}" font-size="10">дверь 2 м</text>')
    return body + labels


def plot_svg(ox, oy):
    X = lambda x: ox + (x + PW) * P
    Y = lambda z: oy + (PD - z) * P
    o = [f'<text x="{ox}" y="{oy - 10}" font-size="15" font-weight="600">Участок 44 × 32 м — поляна, отвоёванная у тумана</text>']
    o.append(f'<rect x="{X(-PW-3)}" y="{Y(PD+3)}" width="{(PW*2+6)*P}" height="{(PD*2+6)*P}" fill="#dfe3ea"/>')
    o.append(f'<rect x="{X(-PW)}" y="{Y(PD)}" width="{PW*2*P}" height="{PD*2*P}" fill="#cfe3b0" stroke="#7a5a30" stroke-width="2" stroke-dasharray="6 4"/>')
    o.append(f'<text x="{X(-PW-2.6)}" y="{Y(PD+1.6)}" font-size="11" fill="#6b7080">край тумана: огонь дома держит его за забором (Д1)</text>')
    def rect(x, z, w, d, fill, label, sub="", fs=12):
        o.append(f'<rect x="{X(x)}" y="{Y(z + d)}" width="{w*P}" height="{d*P}" fill="{fill}" stroke="#3b2f2f" stroke-width="1.5"/>')
        o.append(f'<text x="{X(x) + 4}" y="{Y(z + d) + 14}" font-size="{fs}" font-weight="700">{escape(label)}</text>')
        if sub:
            o.append(f'<text x="{X(x) + 4}" y="{Y(z + d) + 27}" font-size="10" fill="#5a3d1e">{escape(sub)}</text>')
    def dot(x, z, fill, label, r=8):
        o.append(f'<circle cx="{X(x)}" cy="{Y(z)}" r="{r}" fill="{fill}" stroke="#3b2f2f"/><text x="{X(x) + r + 3}" y="{Y(z) + 4}" font-size="11">{escape(label)}</text>')
    hx, hz = -21, -1  # дом 23 × 16: юго-западный угол
    rect(hx, hz, 23, 16, "#e8c98a", "Дом рода 23 × 16", "2 этажа + мансарда + погреб")
    door = (hx + 13, hz)
    o.append(f'<path d="M{X(door[0])},{Y(door[1]-0.3)} L{X(door[0])},{Y(-7)} L{X(2)},{Y(-13)} L{X(2)},{Y(-PD)}" fill="none" stroke="#e9dcc0" stroke-width="{3*P}" stroke-linecap="round" opacity="0.9"/>')
    o.append(f'<rect x="{X(door[0])-12}" y="{Y(door[1])-4}" width="24" height="8" fill="#7a4a20"/>')
    rect(5, -4, 8, 6, "#b8925a", "Огород", "2 Земляника")
    dot(15.5, -1, "#4f86c6", "Родник — 3 Купава")
    dot(7, 5, "#d9a441", "Разбитый улей (пролог)", 6)
    o.append(f'<circle cx="{X(13)}" cy="{Y(9)}" r="{3.5*P}" fill="none" stroke="#6d6d6d" stroke-width="3" stroke-dasharray="5 4"/>')
    o.append(f'<text x="{X(10.2)}" y="{Y(9)+4}" font-size="11" font-weight="700">Круг обряда</text>')
    dot(18.5, 13, "#2b2b2b", "Могила Рябины", 6)
    o.append(f'<circle cx="{X(-5)}" cy="{Y(-11)}" r="{2*P}" fill="none" stroke="#3a6fb0" stroke-width="3"/>')
    o.append(f'<text x="{X(-17)}" y="{Y(-14.6)}" font-size="11">Камни путей — 11 Подорожница</text>')
    rect(15, -14, 4, 3, "#a07a50", "Сарай", "", 11)
    o.append(f'<rect x="{X(2)-20}" y="{Y(-PD)-4}" width="40" height="8" fill="#3b2f2f"/><text x="{X(2)-18}" y="{Y(-PD)+20}" font-size="11">калитка → лес</text>')
    dot(-18, -10, "#c9a46a", "сено, бочки (низкое — К1)", 6)
    o.append(f'<line x1="{X(16)}" y1="{Y(-6)}" x2="{X(19)}" y2="{Y(-3)}" stroke="#c0392b" stroke-width="3" marker-end="url(#arr)"/>')
    o.append(f'<text x="{X(12.5)}" y="{Y(-7)}" font-size="10" fill="#c0392b">вверх по экрану</text>')
    return o


def notes_text(ox, oy):
    lines = ["v3: у двери свободно ≥ 4 м (Д21), проходы ≥ 1,5 м, главный путь ≥ 2 м (Д22); лестница П-образная в глубине сеней (Д23):",
             "2 марша по 1,8 м (28°, 3,4 м) и площадка; выход на этаж — в середину. Погреб — из кладовой, под кухней (пара Душица–Калина).",
             "Маршрут пролога: калитка → дневник в сенях → улей у огорода → прялка на чердаке (через оба этажа) →",
             "свеча у камина → круг обряда и могила Рябины → медальон → гримуар в нише камина → дом просыпается.",
             "Пары по вертикали: мастерская Чемерицы под библиотекой Фиалки, погреб Калины под кухней Душицы (люк из кухни).",
             "Ночью горят окна комнат вернувшихся сестёр (Д14). Героиня спит на лавке у камина, пока детская не преобразится."]
    return [f'<text x="{ox}" y="{oy + i * 17}" font-size="12">{escape(s)}</text>' for i, s in enumerate(lines)]


def main(out):
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1000" viewBox="0 0 1280 1000" font-family="Segoe UI, Arial, sans-serif">',
         '<defs><pattern id="steps" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#d8cbb4"/><line x1="0" y1="0" x2="6" y2="0" stroke="#8a7a60" stroke-width="2"/></pattern>'
         '<marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#a03020"/></marker></defs>',
         '<rect width="100%" height="100%" fill="#f7f3ea"/>',
         '<text x="20" y="32" font-size="21" font-weight="600">Дом рода и участок — схема v3 (L9: проходимость, лестница в глубине). Север вверху; камера смотрит на северо-восток</text>']
    o += plot_svg(30, 90)
    for (ox, oy), f in zip([(520, 90), (880, 90), (520, 430), (880, 430)], FLOORS):
        o += floor_svg(ox, oy, *f)
    o += notes_text(30, 820)
    leg = [("#f3e3c3", "место сестры"), ("#e8d2a6", "хаб: часто нужное"), ("#e6dcef", "комната-история"), ("#f2c14e", "окно на видимом фасаде")]
    for i, (c, t) in enumerate(leg):
        o.append(f'<rect x="{520 + i*185}" y="770" width="16" height="12" fill="{c}" stroke="#3b2f2f"/><text x="{542 + i*185}" y="781" font-size="12">{escape(t)}</text>')
    o.append('</svg>')
    open(out, "w", encoding="utf-8").write("\n".join(o))
    print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1])
