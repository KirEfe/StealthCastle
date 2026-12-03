"""План зоны сверху (SVG) из JSON-раскладки — визуальный реф для сборки и для концепт-арта.

python -I Tools/LevelDesign/zone_plan.py <zone.json> <out.svg>

Деревья расставляются по правилам docs/04_LEVEL_DESIGN.md (Л3 — группы по 3–7, поляны; К1 — ниже тропы по экрану,
то есть к юго-западу, вплотную к тропе только кусты). Те же данные позже читает сборщик серой заготовки (L10).
"""
import json, math, random, sys
from xml.sax.saxutils import escape

S = 3.0            # пикселей на метр
PAD = 30
COL = {"main": "#e9dcc0", "side": "#efe5cf", "animal": "#d8c9a6"}
PW = {"main": 3.0, "side": 1.8, "animal": 1.0}   # ширина троп, м (Н1)
POI = {"landmark": ("#8a5a2b", "◆"), "altar": ("#f0a030", "●"), "keeper": ("#5fa05a", "✿"), "task": ("#d4a017", "★"), "page": ("#7a3e9d", "❦"), "beacon": ("#e8701a", "✹"), "minor": ("#7d7468", "·"),
       "grave": ("#2b2b2b", "✝"), "gate": ("#6b8e3a", "▲"), "shortcut": ("#3b2f2f", "⇣"),
       "laz": ("#b06a2e", "◖"), "clearing": ("#c0392b", "⚔"), "view": ("#3a6fb0", "👁"),
       "ford": ("#3f7fb5", "≈"), "boulder": ("#6d6a64", "⬤"), "fogwall": ("#9aa7b4", "☁"), "deadwall": ("#8d8a92", "✕")}


def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy), (cx, cy)


def line_dist(p, pts):
    best = (1e9, None)
    for a, b in zip(pts, pts[1:]):
        d = seg_dist(p, a, b)
        if d[0] < best[0]:
            best = d
    return best


def inside(p, poly):
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def bbox(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def main(src, out):
    sys.stdout.reconfigure(encoding="utf-8")
    z = json.load(open(src, encoding="utf-8"))
    W, H = z["size"]
    allpts = [p for b in z.get("beyond", []) for p in b["poly"]]
    maxx = max([W] + [p[0] for p in allpts]); maxy = max([H] + [p[1] for p in allpts])
    miny = min([0] + [p[1] for p in allpts])  # «beyond» может лежать за южным краем (порог соседней зоны)
    X = lambda x: PAD + x * S
    Y = lambda y: PAD + 40 + (maxy - y) * S
    pts = lambda ps: " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in ps)
    rnd = random.Random(z.get("seed", 1))

    # --- запреты для деревьев
    paths = z["paths"]
    def blocked(p):
        for pa in paths:
            if line_dist(p, pa["pts"])[0] < PW[pa["kind"]] / 2 + 2.5:
                return True
        for key in ("ravine", "river"):
            if key in z and line_dist(p, z[key]["pts"])[0] < z[key]["width"] / 2 + 1.5:
                return True
        for poi in z["pois"]:
            r = 10 if poi["kind"] in ("landmark", "clearing") else 6
            if math.dist(p, poi["pos"]) < r:
                return True
        for h in z.get("hollows", []):
            if math.dist(p, h["center"]) < h["r"]:
                return True
        px, py, pw, ph = z["home"]["plot"]
        if px - 5 < p[0] < px + pw + 5 and py - 6 < p[1] < py + ph + 5:
            return True
        return not (0 <= p[0] <= W and 0 <= p[1] <= H)

    def below_path(p):
        """К1: ближе 6 м к тропе и ниже неё по экрану (к юго-западу) — только куст."""
        for pa in paths:
            if pa["kind"] == "animal":
                continue
            d, c = line_dist(p, pa["pts"])
            if d < 6 and ((p[0] - c[0]) + (p[1] - c[1])) < 0:
                return True
        return False

    trees, bushes = [], []
    for area in z["forest"]:
        x0, y0, x1, y1 = bbox(area["poly"])
        if area["kind"] == "bushes":
            for _ in range(int((x1 - x0) * (y1 - y0) / 6)):
                p = (rnd.uniform(x0, x1), rnd.uniform(y0, y1))
                if inside(p, area["poly"]) and not blocked(p):
                    bushes.append((p, rnd.uniform(0.8, 1.6)))
            continue
        # центры групп — с разносом; Л3: группы 3–7, между ними просветы
        n_centres = int((x1 - x0) * (y1 - y0) / 140 * area["density"])
        centres = []
        for _ in range(n_centres * 8):
            if len(centres) >= n_centres:
                break
            c = (rnd.uniform(x0, x1), rnd.uniform(y0, y1))
            if inside(c, area["poly"]) and all(math.dist(c, o) > 9 for o in centres):
                centres.append(c)
        for c in centres:
            for _ in range(rnd.randint(3, 7)):
                a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1.5, 5)
                p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
                if not inside(p, area["poly"]) or blocked(p) or any(math.dist(p, t[0]) < 2 for t in trees):
                    continue
                if below_path(p):
                    bushes.append((p, rnd.uniform(0.8, 1.4)))
                else:
                    kind = rnd.choices(["old", "young", "dead", "fallen"], [5, 4, 1, 0.6])[0]
                    trees.append((p, kind, rnd.uniform(0, 360)))
            # опушка: кусты на краю группы (Л4)
            for _ in range(rnd.randint(1, 3)):
                a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(5, 8)
                p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
                if inside(p, area["poly"]) and not blocked(p):
                    bushes.append((p, rnd.uniform(0.8, 1.5)))

    # --- SVG
    w_px = PAD * 2 + maxx * S; h_px = PAD * 2 + 40 + (maxy - miny) * S + 230
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px:.0f}" height="{h_px:.0f}" '
         f'viewBox="0 0 {w_px:.0f} {h_px:.0f}" font-family="Segoe UI, Arial, sans-serif">',
         f'<rect width="100%" height="100%" fill="#f7f3ea"/>',
         f'<text x="{PAD}" y="{PAD + 14}" font-size="20" font-weight="600" fill="#2b2b2b">'
         f'{escape(z["name"])} — план сверху (1 клетка = 10 м, север вверху)</text>']
    o.append(f'<rect x="{X(0)}" y="{Y(H)}" width="{W * S}" height="{H * S}" fill="#cfe3b0"/>')
    for b in z.get("beyond", []):
        o.append(f'<polygon points="{pts(b["poly"])}" fill="{b["fill"]}" opacity="0.9"/>')
        cx = sum(p[0] for p in b["poly"]) / len(b["poly"]); cy = sum(p[1] for p in b["poly"]) / len(b["poly"])
        o.append(f'<text x="{X(cx):.0f}" y="{Y(cy) + 4:.0f}" font-size="11" fill="#fff" text-anchor="middle">{escape(b["label"])}</text>')
    for area in z["forest"]:
        if area["kind"] == "forest":
            o.append(f'<polygon points="{pts(area["poly"])}" fill="#9cbf86"/>')
    # сетка 10 м
    for gx in range(0, int(W) + 1, 10):
        o.append(f'<line x1="{X(gx)}" y1="{Y(0)}" x2="{X(gx)}" y2="{Y(H)}" stroke="#000" stroke-opacity="0.06"/>')
    for gy in range(0, int(H) + 1, 10):
        o.append(f'<line x1="{X(0)}" y1="{Y(gy)}" x2="{X(W)}" y2="{Y(gy)}" stroke="#000" stroke-opacity="0.06"/>')
    # рельеф
    for r_ in z.get("rises", []):
        for k in (1.0, 0.65, 0.35):
            o.append(f'<circle cx="{X(r_["center"][0])}" cy="{Y(r_["center"][1])}" r="{r_["r"] * k * S}" fill="none" stroke="#8a7a50" stroke-dasharray="4 3"/>')
    for h in z.get("hollows", []):
        o.append(f'<circle cx="{X(h["center"][0])}" cy="{Y(h["center"][1])}" r="{h["r"] * S}" fill="#e3e6ee" stroke="#8a90a8" stroke-width="3" stroke-dasharray="2 4"/>')
        o.append(f'<circle cx="{X(h["center"][0])}" cy="{Y(h["center"][1])}" r="{h["r"] * 0.55 * S}" fill="none" stroke="#8a90a8" stroke-dasharray="4 3"/>')
    for key, col in (("ravine", "#5a3d26"), ("river", "#4f86c6")):
        if key in z:
            o.append(f'<polyline points="{pts(z[key]["pts"])}" fill="none" stroke="{col}" stroke-width="{z[key]["width"] * S}" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>')
    # тропы
    for kind in ("animal", "side", "main"):
        for pa in paths:
            if pa["kind"] == kind:
                dash = ' stroke-dasharray="3 4"' if kind == "animal" else ""
                o.append(f'<polyline points="{pts(pa["pts"])}" fill="none" stroke="{COL[kind]}" stroke-width="{PW[kind] * S}" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
    # дом
    px, py, pw, ph = z["home"]["plot"]
    o.append(f'<rect x="{X(px)}" y="{Y(py + ph)}" width="{pw * S}" height="{ph * S}" fill="#e8c98a" stroke="#3b2f2f" stroke-width="2"/>')
    o.append(f'<rect x="{X(px + 8)}" y="{Y(py + ph - 2)}" width="{16 * S}" height="{10 * S}" fill="#e8a64a" stroke="#3b2f2f"/>')
    o.append(f'<text x="{X(px + pw / 2)}" y="{Y(py + ph / 2) + 4}" font-size="12" font-weight="700" text-anchor="middle">Дом</text>')
    gx, gy = z["home"]["gate"]
    o.append(f'<rect x="{X(gx) - 6}" y="{Y(gy) - 3}" width="12" height="6" fill="#3b2f2f"/>')
    # растительность
    for p, r in bushes:
        o.append(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r * S:.1f}" fill="#7da35f" opacity="0.9"/>')
    for p, kind, yaw in trees:
        if kind == "fallen":
            a = math.radians(yaw)
            o.append(f'<line x1="{X(p[0] - 3 * math.cos(a)):.1f}" y1="{Y(p[1] - 3 * math.sin(a)):.1f}" x2="{X(p[0] + 3 * math.cos(a)):.1f}" y2="{Y(p[1] + 3 * math.sin(a)):.1f}" stroke="#6b4a2a" stroke-width="4" stroke-linecap="round"/>')
            continue
        r, col = {"old": (3.2, "#3f6b3a"), "young": (2.0, "#5d8b4c"), "dead": (2.2, "#8d8478")}[kind]
        o.append(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r * S:.1f}" fill="{col}" stroke="#2c4a28" stroke-width="1"/>')
    # духи ночью
    for sp in z.get("night_spirits", []):
        o.append(f'<polygon points="{pts(sp["loop"])}" fill="none" stroke="#6b3fa0" stroke-width="2.5" stroke-dasharray="6 4"/>')
        c = sp["loop"][0]
        o.append(f'<circle cx="{X(c[0])}" cy="{Y(c[1])}" r="5" fill="#6b3fa0"/>')
    # точки
    for poi in z["pois"]:
        col, sym = POI[poi["kind"]]
        x, y = poi["pos"]
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="11" fill="#fff" stroke="{col}" stroke-width="2.5"/>')
        o.append(f'<text x="{X(x)}" y="{Y(y) + 4}" font-size="11" font-weight="700" text-anchor="middle" fill="{col}">{poi["id"]}</text>')
    # точки сбора (02 §13): маленькие кружки с буквой вида
    RES = {"wax": ("#d9a520", "В"), "nettle": ("#3f7a3a", "К"), "wood": ("#8a6a4a", "Д"), "herb": ("#6fa04f", "Т"),
           "mushroom": ("#a0703a", "Г"), "resin": ("#c08a20", "С"), "berry": ("#b0304a", "Я"), "birch": ("#9a9a9a", "Б"),
           "clay": ("#a06a50", "Г̲")}
    for r in z.get("resources", []):
        col, ch = RES[r["kind"]]; x, y = r["pos"]
        o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="6" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
        o.append(f'<text x="{X(x)}" y="{Y(y) + 3.5}" font-size="8" font-weight="700" text-anchor="middle" fill="#fff">{ch}</text>')
    # кадр камеры (К5): вперёд — северо-восток
    if "camera_frame_at" in z:
        cx, cy = z["camera_frame_at"]; cam = z["camera"]
        u = (math.sqrt(.5), math.sqrt(.5)); v = (math.sqrt(.5), -math.sqrt(.5))
        f, b, s = cam["forward"], cam["back"], cam["side"]
        q = [(-b, -s * 0.8), (-b, s * 0.8), (f, s * 1.25), (f, -s * 1.25)]
        poly = [(cx + a * u[0] + c * v[0], cy + a * u[1] + c * v[1]) for a, c in q]
        o.append(f'<polygon points="{pts(poly)}" fill="#c0392b" fill-opacity="0.06" stroke="#c0392b" stroke-width="2" stroke-dasharray="8 5"/>')
    # легенда
    ly = Y(miny) + 26
    o.append(f'<text x="{PAD}" y="{ly}" font-size="13" font-weight="600">Точки</text>')
    for i, poi in enumerate(z["pois"]):
        col, _ = POI[poi["kind"]]
        xx = PAD + (i % 2) * (w_px / 2 - 10); yy = ly + 20 + (i // 2) * 18
        o.append(f'<text x="{xx}" y="{yy}" font-size="12"><tspan font-weight="700" fill="{col}">{poi["id"]}.</tspan> {escape(poi["label"])}</text>')
    yy = ly + 20 + ((len(z["pois"]) + 1) // 2) * 18 + 10
    legend = ["Тропы: светлая широкая — главная (3 м), уже — побочная, пунктир — звериная (обход)",
              "Деревья: тёмные — старые, светлые — молодняк, серые — сухие, бурые палки — упавшие; зелёные пятна — кусты",
              "К1: вплотную к тропе со стороны камеры (юго-запад) деревьев нет — только кусты",
              "Ресурсы: В воск, К крапива, Д ветки, Т травы, Г грибы, С смола, Я ягоды, Б береста, Г̲ глина",
              "Фиолетовый пунктир — ночные петли; красная трапеция — кадр камеры у дуба (вперёд — на северо-восток)",
              f"Деревьев {len(trees)}, кустов {len(bushes)} (seed {z.get('seed', 1)}) — расстановка-набросок по правилам, не финал"]
    for i, t in enumerate(legend):
        o.append(f'<text x="{PAD}" y="{yy + i * 17}" font-size="12" fill="#444">{escape(t)}</text>')
    o.append("</svg>")
    open(out, "w", encoding="utf-8").write("\n".join(o))
    # Расстановка для сборщика серой заготовки (L10): те же деревья и кусты, что на плане
    if z.get("scene_hand_edited"):  # сцена правится руками: старую расстановку не перезаписываем
        print(f"ok: {out}  trees={len(trees)} bushes={len(bushes)} (placed.json не тронут)")
        return
    placed = (src[:-5] if src.endswith(".json") else src) + ".placed.json"
    json.dump({"trees": [{"x": round(p[0], 2), "y": round(p[1], 2), "kind": k, "yaw": round(y, 1)} for p, k, y in trees],
               "bushes": [{"x": round(p[0], 2), "y": round(p[1], 2), "r": round(r, 2)} for p, r in bushes]},
              open(placed, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"ok: {out}  trees={len(trees)} bushes={len(bushes)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
