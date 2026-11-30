# Мороки на опушке v2 (Isometric3D_Z1_v2test): где гнёзда анчуток. Схема поверх раскладки.
# Запуск: python -I Tools/LevelDesign/moroki_plan.py  →  Concepts/LevelDesign/Z1_v2test_moroki.svg
# Радиусы — из MorokiProfile3D (раздел «Анчутки»): замечают 10 м, бросают 22 м от гнезда.
import io, json, math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
LAYOUT = os.path.join(ROOT, "Tools", "LevelDesign", "zones", "z1_opushka_v2test.json")
OUT = os.path.join(ROOT, "Concepts", "LevelDesign", "Z1_v2test_moroki.svg")
NOTICE, LEASH = 10.0, 22.0
FRAME_FWD = 15.4

NOW = [("сейчас: юг", (55, 22)), ("сейчас: запад", (26, 59)), ("сейчас: север", (56, 97))]
# Калитка смотрит на юг, ближе всего к ней — луг Полевика (первое задание: Полевик → дар Земли).
# Значит, первый бой — там, а сильнее — дальше от дома и позже по сюжету
PROPOSED = [
    ("A · луг Полевика — первый бой (3)", (96, 35), "#d9534f"),
    ("B · поляна у северной тропы (4)", (64, 97), "#e08a2e"),
    ("C · у стены тумана (5)", (18, 98), "#7a5cb0"),
]
ROUTE = [(52, 41), (53, 31), (55, 22), (67, 24), (78, 32), (85, 43), (90, 32), (86, 28)]  # калитка → кольцо → звериная тропа → место Полевика
S, PAD = 7, 30


def main():
    z = json.load(io.open(LAYOUT, encoding="utf-8"))
    W, H = z["size"]
    X = lambda x: PAD + x * S
    Y = lambda y: PAD + 30 + (H - y) * S
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*S+2*PAD+330} {H*S+2*PAD+60}" font-family="Segoe UI, Arial, sans-serif">',
         f'<rect width="100%" height="100%" fill="#faf6ee"/>',
         f'<text x="{PAD}" y="{PAD+10}" font-size="16" font-weight="600">Анчутки на опушке v2 — где гнёзда</text>',
         f'<rect x="{X(0)}" y="{Y(H)}" width="{W*S}" height="{H*S}" fill="#cfe0b4" stroke="#555"/>']
    for f in z["forest"]:
        if f["kind"] in ("forest", "bushes"):
            pts = " ".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in f["poly"])
            o.append(f'<polygon points="{pts}" fill="#7fa36b" opacity="0.7"/>')
    for key, col in (("ravine", "#6b4a2e"), ("river", "#4f86c6")):
        pts = " ".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in z[key]["pts"])
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{z[key]["width"]*S*0.6:.0f}" opacity="0.8"/>')
    for p in z["paths"]:
        pts = " ".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in p["pts"])
        w = {"main": 6, "side": 4, "animal": 2}[p["kind"]]
        o.append(f'<polyline points="{pts}" fill="none" stroke="#d8b98a" stroke-width="{w}"/>')
    px, py, pw, ph = z["home"]["plot"]
    o.append(f'<rect x="{X(px)}" y="{Y(py+ph)}" width="{pw*S}" height="{ph*S}" fill="#e7cfa4" stroke="#7a5a32"/>')
    o.append(f'<text x="{X(px+pw/2)}" y="{Y(py+ph/2)+4}" font-size="11" text-anchor="middle">дом (мороки не трогают)</text>')
    h = z["hollows"][0]
    o.append(f'<circle cx="{X(h["center"][0])}" cy="{Y(h["center"][1])}" r="{h["r"]*S}" fill="#dfe3ea" stroke="#9aa"/>')
    for poi in z["pois"]:
        x, y = poi["pos"]
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="5" fill="#fff" stroke="#333"/><text x="{X(x)}" y="{Y(y)+3}" font-size="7" text-anchor="middle">{poi["id"]}</text>')
    for name, (x, y) in NOW:
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{NOTICE*S}" fill="none" stroke="#888" stroke-dasharray="4 3"/>')
        o.append(f'<text x="{X(x)}" y="{Y(y)-NOTICE*S-3}" font-size="9" text-anchor="middle" fill="#777">✕ {name}</text>')
        o.append(f'<line x1="{X(x)-6}" y1="{Y(y)-6}" x2="{X(x)+6}" y2="{Y(y)+6}" stroke="#888" stroke-width="2"/><line x1="{X(x)-6}" y1="{Y(y)+6}" x2="{X(x)+6}" y2="{Y(y)-6}" stroke="#888" stroke-width="2"/>')
    for name, (x, y), col in PROPOSED:
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{LEASH*S}" fill="{col}" fill-opacity="0.06" stroke="{col}" stroke-dasharray="2 4"/>')
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{NOTICE*S}" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-width="2"/>')
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="5" fill="{col}"/>')
        o.append(f'<text x="{X(x)}" y="{Y(y)+NOTICE*S+12}" font-size="10" text-anchor="middle" fill="{col}" font-weight="600">{name}</text>')
    # Первый маршрут от калитки
    pts = " ".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in ROUTE)
    o.append(f'<polyline points="{pts}" fill="none" stroke="#2a7a3a" stroke-width="3" stroke-dasharray="7 4"/>')
    o.append(f'<text x="{X(ROUTE[0][0])+6}" y="{Y(ROUTE[0][1])+14}" font-size="10" fill="#2a7a3a" font-weight="600">калитка → первое задание (Полевик)</text>')
    # Камера: вверх по экрану — северо-восток
    o.append(f'<line x1="{X(6)}" y1="{Y(6)}" x2="{X(16)}" y2="{Y(16)}" stroke="#b03030" stroke-width="2"/><text x="{X(17)}" y="{Y(17)}" font-size="9" fill="#b03030">↗ камера</text>')
    lx = W * S + 2 * PAD + 10
    leg = ["Сплошной круг — замечают (10 м)", "Пунктир — дальше не гонятся (22 м)", "Серые ✕ — гнёзда сейчас (убрать)",
           "", "Правила расстановки:", "• не на кольцевой тропе — иначе бой каждый круг", "• не у южных и западных ворот: туда идут",
           "  вниз по экрану, видно 5,7 м < 10 м чутья", "• гнездо видно раньше, чем заметит: подход", "  вверх по экрану, кадр 15,4 м > 10 м",
           "• до двора дальше 22 м — погоня не тянется", "  к калитке", "• круги «не гонятся» не пересекаются — нельзя",
           "  стянуть две стаи разом", "• первый бой — на пути первого задания, за местом", "  Полевика: к гнезду идут вверх-вправо по экрану"]
    for i, t in enumerate(leg):
        o.append(f'<text x="{lx}" y="{PAD+50+i*16}" font-size="11"{" font-weight=" + chr(34) + "600" + chr(34) if t.startswith("Правила") else ""}>{t}</text>')
    o.append('</svg>')
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(o))
    # Проверки расстояний
    plot = (px, py, px + pw, py + ph)
    def d_rect(p):
        dx = max(plot[0] - p[0], 0, p[0] - plot[2]); dy = max(plot[1] - p[1], 0, p[1] - plot[3]); return math.hypot(dx, dy)
    def d_path(p):
        best = 1e9
        for pa in z["paths"]:
            if pa["kind"] == "animal": continue
            pts = pa["pts"]
            for a, b in zip(pts, pts[1:]):
                ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
                t = max(0, min(1, ((p[0]-ax)*dx + (p[1]-ay)*dy) / (dx*dx + dy*dy)))
                best = min(best, math.hypot(p[0] - ax - t*dx, p[1] - ay - t*dy))
        return best
    for name, p, *_ in NOW + [(n, q) for n, q, c in PROPOSED]:
        print(f"{name:32} до двора {d_rect(p):5.1f} м · до троп {d_path(p):5.1f} м")
    nests = [q for n, q, c in PROPOSED]
    for i in range(len(nests)):
        for j in range(i + 1, len(nests)):
            print(f"  между {PROPOSED[i][0][0]} и {PROPOSED[j][0][0]}: {math.dist(nests[i], nests[j]):.0f} м (круги «не гонятся» не пересекаются, если > {2*LEASH:.0f})")
    print("ok:", os.path.normpath(OUT))


main()
