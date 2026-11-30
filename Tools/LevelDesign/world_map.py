# Карта мира v2 (L4.2): дом в центре опушки, выходы по сторонам света, финал на северо-востоке.
# Запуск: python -I Tools/LevelDesign/world_map.py  →  ZONES_WORLD_MAP.svg (1 px = 1 м, север вверху)
# Все числа раскладки — в таблицах ниже. Логика даров — ZONES_MAP.md, проверка — Tools/zones_check.py
import io, math, os, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ZONES_WORLD_MAP.svg")
WALK = 2.5      # м/с, шаг
WIND = 1.15     # извилистость тропы

# Зоны: id, название, прямоугольник x0, y0, x1, y1 (м), цвет (живое у дома → пепельное к источнику)
ZONES = [
    ("Z1", "Опушка + дом",        125, 115, 235, 225, "#a9c98a"),
    ("Z2", "Бор (юг)",            125,   0, 235, 115, "#7fa36b"),
    ("Z3", "Пойма (запад)",         0, 115, 125, 225, "#9cc4b8"),
    ("Z4", "Низина (север)", 125, 225, 235, 340, "#9aa7b4"),
    ("Z5", "Руины (восток)",      235, 115, 360, 225, "#b3a98f"),
    ("Z6", "Мёртвая роща",        235, 225, 370, 350, "#a39d94"),
    ("Z7", "Сердце тумана",       320, 350, 430, 430, "#8d8a92"),
]
# Углы — не зоны: чаща с одной тропой-срезкой между соседями кольца
CORNERS = [
    ("SW",   0,   0, 125, 115, "срезка Z3 → Z2"),
    ("NW",   0, 225, 125, 340, "срезка Z4 → Z3"),
    ("SE", 235,   0, 360, 115, "срезка Z5 → Z2"),
]
HOME = (180, 170, 24, 20)  # центр участка и размер (резерв под новый план дома)
# Ворота опушки: точка, дар, вид, порядок открытия, подпись (сдвиг x, y в м, выравнивание)
GATES = [
    ((180, 115), "Земля",       "овраг, мост из корней", "1 — юг",        (8, 6, "start")),
    ((125, 170), "Вода",        "брод на реке",          "2 — запад",     (-8, -14, "end")),
    ((180, 225), "Воздух",      "стена тумана",          "3 — север",     (-8, 8, "end")),
    ((235, 178), "Психокинез",  "валун",                 "4 — восток",    (8, 0, "start")),
    ((235, 158), "Превращение", "лаз под корнями",       "4 — восток",    (8, -4, "start")),
    ((235, 225), "Исцеление",   "засохшая стена",        "5 — СВ, финал", (8, 8, "start")),
]
SHORTCUTS = [((62, 115), "Z3→Z2"), ((125, 282), "Z4→Z3"), ((235, 58), "Z5→Z2")]
SHORTCUT_PATHS = [[(180, 60), (90, 60), (62, 115), (62, 170)], [(62, 170), (62, 282), (125, 282), (180, 282)],
                  [(300, 170), (300, 58), (235, 58), (180, 60)]]
RIVER = [(150, 320), (95, 300), (70, 250), (110, 205), (122, 170), (100, 120), (60, 70), (0, 40)]
RAVINE = [(125, 112), (180, 110), (235, 113)]
H = 440

def Y(y): return H - y

def poly(pts): return " ".join(f"{x},{Y(y)}" for x, y in pts)

def secs(a, b):
    return math.dist(a, b) * WIND / WALK

def main():
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-20 -60 480 640" width="720" height="960" font-family="Segoe UI, Arial, sans-serif">')
    o.append('<!-- Карта мира v2 (L4.2). 1 px = 1 м; север вверху. Генерирует Tools/LevelDesign/world_map.py -->')
    o.append('<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
             '<rect width="8" height="8" fill="#5f6b5a"/><line x1="0" y1="0" x2="0" y2="8" stroke="#4a5446" stroke-width="3"/></pattern>'
             '<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#b03030"/></marker></defs>')
    o.append(f'<rect x="-20" y="-60" width="480" height="640" fill="#f4f1ea"/>')
    o.append(f'<text x="0" y="-38" font-size="15" font-weight="600">Карта мира v2 — дом в центре, выходы по сторонам света</text>')
    o.append(f'<text x="0" y="-20" font-size="10" fill="#555">1 клетка сетки = 20 м ≈ 1 экран. Цифры у ворот — порядок открытия; время — шагом от калитки</text>')
    o.append(f'<rect x="-10" y="{Y(440)}" width="460" height="450" fill="url(#hatch)"/>')
    for _, x0, y0, x1, y1, label in CORNERS:
        o.append(f'<rect x="{x0}" y="{Y(y1)}" width="{x1-x0}" height="{y1-y0}" fill="#6e7a68"/>')
    for zid, name, x0, y0, x1, y1, col in ZONES:
        o.append(f'<rect x="{x0}" y="{Y(y1)}" width="{x1-x0}" height="{y1-y0}" fill="{col}" stroke="#333" stroke-width="1.2"/>')
        o.append(f'<text x="{(x0+x1)/2}" y="{Y(y1)+16}" font-size="12" font-weight="600" text-anchor="middle">{zid} {name}</text>')
        o.append(f'<text x="{(x0+x1)/2}" y="{Y(y1)+29}" font-size="9" text-anchor="middle" fill="#333">{x1-x0} × {y1-y0} м</text>')
    for g in range(0, 441, 20):
        o.append(f'<line x1="{g}" y1="{Y(0)}" x2="{g}" y2="{Y(430)}" stroke="#000" stroke-opacity="0.05"/>')
        o.append(f'<line x1="0" y1="{Y(g)}" x2="430" y2="{Y(g)}" stroke="#000" stroke-opacity="0.05"/>')
    o.append(f'<polyline points="{poly(RIVER)}" fill="none" stroke="#4f8fbf" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>')
    o.append(f'<text x="160" y="{Y(300)}" font-size="9" fill="#245">исток реки</text>')
    o.append(f'<text x="4" y="{Y(30)}" font-size="9" fill="#cde">река — «вниз по реке к дому»</text>')
    o.append(f'<polyline points="{poly(RAVINE)}" fill="none" stroke="#6b4a2e" stroke-width="5" stroke-dasharray="2 2"/>')
    for pts in SHORTCUT_PATHS:
        o.append(f'<polyline points="{poly(pts)}" fill="none" stroke="#c8a24a" stroke-width="2" stroke-dasharray="5 3"/>')
    for (x, y), label in SHORTCUTS:
        o.append(f'<circle cx="{x}" cy="{Y(y)}" r="4" fill="#c8a24a" stroke="#333"/>')
        o.append(f'<text x="{x+6}" y="{Y(y)-6}" font-size="9">{label}</text>')
    for _, x0, y0, x1, y1, label in CORNERS:
        o.append(f'<text x="{(x0+x1)/2}" y="{Y((y0+y1)/2)+20}" font-size="9" text-anchor="middle" fill="#eee">чаща · {label}</text>')
    # Ринг-тропа опушки и дом
    hx, hy, hw, hh = HOME
    o.append(f'<circle cx="{hx}" cy="{Y(hy)}" r="35" fill="none" stroke="#8a6a3a" stroke-width="2" stroke-dasharray="6 3"/>')
    o.append(f'<rect x="{hx-hw/2}" y="{Y(hy+hh/2)}" width="{hw}" height="{hh}" fill="#d9a45a" stroke="#333"/>')
    o.append(f'<text x="{hx}" y="{Y(hy)+4}" font-size="10" text-anchor="middle" font-weight="600">дом</text>')
    o.append(f'<text x="{hx}" y="{Y(hy+35)-4}" font-size="8" text-anchor="middle" fill="#5a4320">кольцевая тропа r 35 м</text>')
    for (x, y), gift, kind, order, (lx, ly, anchor) in GATES:
        t = secs((hx, hy), (x, y))
        o.append(f'<circle cx="{x}" cy="{Y(y)}" r="6" fill="#fff" stroke="#b03030" stroke-width="2"/>')
        o.append(f'<text x="{x}" y="{Y(y)+3}" font-size="8" text-anchor="middle" font-weight="700">{order[0]}</text>')
        o.append(f'<text x="{x+lx}" y="{Y(y+ly)}" font-size="8.5" text-anchor="{anchor}">{gift}: {kind}, {t:.0f} с</text>')
    # Вверх по экрану
    o.append(f'<line x1="{hx}" y1="{Y(hy)}" x2="{hx+75}" y2="{Y(hy+75)}" stroke="#b03030" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#a)"/>')
    o.append(f'<text x="262" y="{Y(262)}" font-size="9" fill="#b03030">↗ вверх по экрану</text><text x="262" y="{Y(252)}" font-size="8" fill="#b03030">(камера смотрит на СВ)</text>')
    # Компас и легенда
    o.append(f'<g transform="translate(410,{Y(60)})"><line x1="0" y1="18" x2="0" y2="-18" stroke="#333" stroke-width="2"/><text x="0" y="-22" font-size="11" text-anchor="middle">С</text></g>')
    leg = ["Порядок открытия — по часовой: юг → запад → север → восток, финал — северо-восток",
           "Ранние зоны — вниз по экрану (видно 5,7 м), поздние — вверх (15,4 м)",
           "Срезки (жёлтые) открываются изнутри более поздней зоны",
           "Засохшая стена (5) видна с крыльца: цель всей игры — прямо вверх по экрану"]
    for i, s in enumerate(leg):
        o.append(f'<text x="0" y="{Y(0)+24+i*14}" font-size="10">{"•"} {s}</text>')
    o.append('</svg>')
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o))
    sys.stdout.reconfigure(encoding="utf-8")
    print("Ворота от калитки (шагом):")
    for (x, y), gift, kind, order, _ in GATES:
        print(f"  {order:14} {gift:12} {secs((hx, hy), (x, y)):5.0f} с")
    via = {"Z1": None, "Z2": 0, "Z3": 1, "Z4": 2, "Z5": 3, "Z6": 5, "Z7": 5}  # через какие ворота опушки
    far = {}
    for z, _, x0, y0, x1, y1, _ in ZONES:
        g = via[z]
        start, t0 = ((hx, hy), 0.0) if g is None else (GATES[g][0], secs((hx, hy), GATES[g][0]))
        far[z] = t0 + max(secs(start, (x, y)) for x in (x0, x1) for y in (y0, y1))
    print("Дальний угол зоны от калитки, с:", ", ".join(f"{z} {s:.0f}" for z, s in far.items()))

main()
